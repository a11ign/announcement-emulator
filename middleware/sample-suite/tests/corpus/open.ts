import type { Frame, Page, Request, Response } from "@playwright/test";
import { sentElements } from "./settle.ts";
import { watchForLeaving } from "./left.ts";

// Chromium stops itself on a failed check of its own while it loads one saved page (18527), in about one open of five to one of two, with no Foresay attached (A11-868: results/dev-loop/a11-868/page-18527.md).
// So the corpus walk opens a crashed page again. Only the first open, before any key is pressed, and only for that crash: every other failure is the test's.
export const MAX_OPENS = 3;
const CRASHED = /page\.goto: Page crashed/;

// A page may go to another address just after its load (18505, about 5 ms after): what the walk does next would meet the page as it leaves, or a document with no root yet (A11-902). So the walk goes on once
// the main frame has no navigation under way, has made none for REST_MS and holds a loaded document with a root. A page that never rests is returned at REST_CAP_MS, and that is said in the run's output.
export const REST_MS = 500;
export const REST_CAP_MS = 10_000;
const REST_POLL_MS = 50;
type Bounds = { restMs?: number; restCapMs?: number };

/** Opens `address` in `page`, and where the browser crashed, in a new page of the same context, `MAX_OPENS` times at most. Gives the page that holds it, at rest, and how many opens that took. */
export async function openPage(page: Page, address: string, { restMs = REST_MS, restCapMs = REST_CAP_MS }: Bounds = {}): Promise<{ page: Page; opens: number }> {
  const context = page.context();
  const viewport = page.viewportSize();      // of the test (a page of its own size, corpus.spec.ts): a new page has the project's
  let current = page;
  for (let opens = 1; ; opens++) {
    const navigations = watchNavigations(current);
    try {
      const response = await current.goto(address, { waitUntil: "load" });
      await waitForRest(current, navigations.restedMs, { restMs, restCapMs });
      await countSent(current, navigations.lastResponse() ?? response);
      watchForLeaving(current);      // from here a page that goes away is noted (left.ts, A11-1153)
      return { page: current, opens };
    } catch (error) {
      if (opens === MAX_OPENS || !CRASHED.test(String(error))) throw error;
    } finally {
      navigations.stop();
    }
    await current.close();
    current = await context.newPage();
    if (viewport) await current.setViewportSize(viewport);
  }
}

/** Watches the main frame's navigations: how long it has had none, with none under way, and the response of the last document it was given. Started before the `goto`, which a page may leave before it returns. */
function watchNavigations(page: Page): { restedMs: () => number; lastResponse: () => Response | undefined; stop: () => void } {
  let at = Date.now();
  let lastDocument: Response | undefined;
  const underWay = new Set<Request>();      // asked for, and not yet answered in full: a slow server leaves the old page standing
  const isMains = (request: Request) => request.isNavigationRequest() && request.frame() === page.mainFrame();
  const moved = (frame: Frame) => { if (frame === page.mainFrame()) at = Date.now(); };
  const asked = (request: Request) => { if (isMains(request)) { underWay.add(request); at = Date.now(); } };
  const ended = (request: Request) => { if (underWay.delete(request)) at = Date.now(); };
  const answered = (response: Response) => { if (isMains(response.request()) && becomesDocument(response)) lastDocument = response; };
  page.on("framenavigated", moved).on("request", asked).on("requestfinished", ended).on("requestfailed", ended).on("response", answered);
  return {
    restedMs: () => (underWay.size ? 0 : Date.now() - at),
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

async function waitForRest(page: Page, restedMs: () => number, { restMs, restCapMs }: Required<Bounds>): Promise<void> {
  const deadline = Date.now() + restCapMs;
  // a document that is being left cannot be asked
  const isLoaded = () => page.evaluate(() => document.documentElement !== null && document.readyState === "complete").catch(() => false);
  while (Date.now() < deadline) {
    if (restedMs() >= restMs && (await isLoaded())) return;
    await new Promise((done) => setTimeout(done, REST_POLL_MS));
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
