import process from "node:process";

import type { Frame, Page, Request, Response } from "@playwright/test";

import { openingAgain } from "./browser-end.ts";
import { gotoHeld, isPageClockHeld,newPage, now } from "./clock/page-clock.ts";
import { watchForLeaving } from "./left.ts";
import { kernelEnd } from "./memory.ts";
import { noteLoad } from "./moments.ts";
import type { Bounds, OpenPageResult, PageWithListener,WaitForRestRestedMs, WatchNavigationsResult } from "./open.types.ts";
import { sentElements } from "./settle.ts";

/**
 * Chromium stops itself on a failed check of its own while it loads one saved page (18527), in about one open of five to one of two, with no Foresay attached (A11-868: results/dev-loop/a11-868/page-18527.md).
 * So the corpus walk opens a crashed page again, on the first load and on a second one (walk-start.ts). Only while it is opened, and only for that crash: every other failure is the test's,
 * a tab the kernel ended at the copy's limit among them (memory.ts).
 */
export const MAX_OPENS = 3;
const CRASHED = /page\.goto: Page crashed/;

/**
 * A page may go to another address just after its load (18505, about 5 ms after): what the walk does next would meet the page as it leaves, or a document with no root yet (A11-902). So the walk goes on once
 * the main frame has no navigation under way, has made none for REST_MS and holds a loaded document with a root. A page that never rests is returned at REST_CAP_MS, and that is said in the run's output.
 */
export const REST_MS = 500;
export const REST_CAP_MS = 10_000;
const REST_POLL_MS = 50;

/**
 * Foresay's runtime reaches the browser over a connection of its own, after a worker's first test has begun. A document made before it did has the listener only after its own scripts, behind every listener they added to
 * the window: the walk's key guard among them (start.ts), which then stops `Control+Home` and the Tab after it before Foresay hears either (A11-1162). So a run with Foresay opens no address until the document it is about
 * to leave has the listener. The runtime asks the browser to run it in each new document before it runs it in the one there (frame_listening.py `_install`), so the next document has it ahead of its own scripts.
 */
export const LISTENER_CAP_MS = 10_000;
/** Whether this is an agreement run that has Foresay: its reporter tells each worker of itself in `ANNOUNCEMENT_EMULATOR_RUN` (src/run.ts). Any other run has no listener to wait for. */
export const foresayListens = (environment: Record<string, string | undefined> = process.env) => !!environment.ANNOUNCEMENT_EMULATOR_REPORT_FOCUS && !!environment.ANNOUNCEMENT_EMULATOR_RUN;
/** Opens `address` in `page`, and where the browser crashed, in a new page of the same context, `MAX_OPENS` times at most. Gives the page that holds it, at rest, and how many opens that took. `watch` starts the watch of the page at rest.
 * `hasBeenRead`: the page was read before this open (walk-start.ts), so a crash here stays noted, and the page is read again (A11-1191). */
export async function openPage(page: Page, address: string, { restMs = REST_MS, restCapMs = REST_CAP_MS, waitForListener = foresayListens(), listenerCapMs = LISTENER_CAP_MS, watch = watchForLeaving, hasBeenRead }: Bounds = {}): Promise<OpenPageResult> {
  const viewport = page.viewportSize();      // of the test (a page of its own size, corpus.spec.ts): a new page has the project's
  let current = page;
  for (let opens = 1; ; opens++) {
    if (waitForListener) await listenerIn(current, address, listenerCapMs);
    const navigations = watchNavigations(current);
    try {
      const response = await load(current, address);
      noteLoad(current);
      await waitForRest(current, navigations.restedMs, { restMs, restCapMs });
      await countSent(current, navigations.lastResponse() ?? response);
      watch(current);      // from here a page that goes away is noted (left.ts, A11-1153)
      return { page: current, opens };
    } catch (error) {
      if (opens === MAX_OPENS || kernelEnd.ended || !CRASHED.test(String(error))) throw error;
    } finally {
      navigations.stop();
    }
    if (!hasBeenRead) openingAgain(current);
    current = await inNewTab(current, viewport);
  }
}

/** Opens `address` in `page` until it has loaded, with its clock held where the walk holds it. */
const load = (page: Page, address: string) => (isPageClockHeld ? gotoHeld(page, address) : page.goto(address, { waitUntil: "load" }));

/** Closes the crashed `page` and gives a new one of its context, of the size `viewport` where there is one. */
async function inNewTab(page: Page, viewport: ReturnType<Page["viewportSize"]>): Promise<Page> {
  const context = page.context();
  await page.close();
  const next = await newPage(context);
  if (viewport) await next.setViewportSize(viewport);
  return next;
}

/** Waits until the document `page` is on has Foresay's listener (page_script.py `LISTENER` sets `__aeKeys`). Where it has none after `capMs` the address is opened all the same, and that is said in the run's output: what was
 * then not heard is counted as lost (`unheard`, src/silence.ts). */
async function listenerIn(page: Page, address: string, capMs: number): Promise<void> {
  try {
    await page.waitForFunction(() => (globalThis as PageWithListener).__aeKeys === true, undefined, { polling: REST_POLL_MS, timeout: capMs });
  } catch (error) {
    console.warn(`openPage: Foresay's listener was not there before ${address} was opened (${capMs} ms at most), and keys of its walk may not be heard: ${String(error).split("\n", 1)[0]}`);
  }
}

/** Watches the main frame's navigations: how long it has had none, with none under way, and the response of the last document it was given. Started before the `goto`, which a page may leave before it returns. */
function watchNavigations(page: Page): WatchNavigationsResult {
  let at = now(page);
  let lastDocument: Response | undefined;
  const underWay = new Set<Request>();      // asked for, and not yet answered in full: a slow server leaves the old page standing
  const isMains = (request: Request) => request.isNavigationRequest() && request.frame() === page.mainFrame();
  const moved = (frame: Frame) => { if (frame === page.mainFrame()) at = now(page); };
  const asked = (request: Request) => {
    if (!isMains(request)) return;
    underWay.add(request);
    at = now(page);
  };
  const ended = (request: Request) => { if (underWay.delete(request)) at = now(page); };
  const answered = (response: Response) => { if (isMains(response.request()) && becomesDocument(response)) lastDocument = response; };
  page.on("framenavigated", moved).on("request", asked).on("requestfinished", ended).on("requestfailed", ended).on("response", answered);
  return {
    restedMs: () => (underWay.size > 0 ? 0 : now(page) - at),
    lastResponse: () => lastDocument,
    stop: () => { page.off("framenavigated", moved).off("request", asked).off("requestfinished", ended).off("requestfailed", ended).off("response", answered); },
  };
}

/** Whether the page shows what was answered: not a redirect, an answer with no content, or a download. */
function becomesDocument(response: Response): boolean {
  const status = response.status();
  if ((status >= 300 && status < 400) || status === 204 || status === 205) return false;
  return !/^\s*attachment/i.test(response.headers()["content-disposition"] ?? "");
}

async function waitForRest(page: Page, restedMs: WaitForRestRestedMs, { restMs, restCapMs }: Required<Pick<Bounds, "restMs" | "restCapMs">>): Promise<void> {
  const deadline = now(page) + restCapMs;
  // a document that is being left cannot be asked
  const isLoaded = () => page.evaluate(() => document.documentElement !== null && document.readyState === "complete").catch(() => false);
  while (now(page) < deadline) {
    if (page.isClosed()) throw new Error(`openPage: ${page.url()} was closed before it came to rest`);      // memory.ts closes a page over its limit
    if (restedMs() >= restMs && (await isLoaded())) return;
    await (isPageClockHeld ? page.waitForTimeout(REST_POLL_MS) : new Promise((done) => setTimeout(done, REST_POLL_MS)));
  }
  console.warn(`openPage: ${page.url()} did not come to rest in ${restCapMs} ms, and is read as it is`);
}

/** Leaves for `scrollThrough` how many elements the page's own HTML was sent with, read by a parser that runs no script. Where that cannot be told (no response, a body that cannot be read, a page that
 * refuses the parser), there is no number and nothing is waited for, and that is said in the run's output: a walk that misses a late redraw is then not silent about why. */
async function countSent(page: Page, response: Response | null | undefined): Promise<void> {
  sentElements.delete(page);
  if (!response) return notCounted(page, "there is no response");
  try {
    const sent = await page.evaluate((html) => {
      const parsed = new DOMParser().parseFromString(html, "text/html");
      // with no script, what a `noscript` holds is elements; in the page it is text
      return parsed.getElementsByTagName("*").length - parsed.querySelectorAll("noscript *").length;
    }, await response.text());
    sentElements.set(page, sent);
  } catch (error) {
    notCounted(page, String(error));
  }
}

function notCounted(page: Page, why: string): void {
  console.warn(`openPage: the elements ${page.url()} was sent with could not be counted, so a redraw of it is not waited for: ${why}`);
}
