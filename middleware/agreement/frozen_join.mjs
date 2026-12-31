// A11-838: the browser half of frozen_join.py. Each served copy is loaded in a Chromium of its own, scrolled, walked with Tab, typed in and reloaded, and what the fleet loses a capture on is written down: the JavaScript dialogs,
// the largest renderer, and the addresses the page tried to leave for. It judges nothing: frozen_join.py does.
//
//   node frozen_join.mjs <pages.json> <readings.json> --memory-limit <MB>      <pages.json> is `{ pages: [{ address, url }] }`, as serve.json is
//
// <readings.json> is written again as each page ends. A page it already holds is not read again, unless <pages.json> is the newer of the two: a stopped run goes on where it was.
//
// Pages run side by side, 8 where memory allows (page_answers.mjs). A page whose walk had not ended is read once more, alone: that can be the host's load and not the page. @playwright/test is the one of the directory this runs IN, as for frozen_record.mjs. Linux only: the memory is read from /proc.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";
import { pathToFileURL } from "node:url";

import { residentMb } from "../sample-suite/tests/corpus/resident_mb.mjs";
import { holdToServer, pooled, VIEWPORT } from "./frozen_record.mjs";
import { pagesAtOnce, saveAnswers, savedAnswers } from "./page_answers.mjs";

export const TIMES = { watchMs: 45_000, longestMs: 120_000, afterReloadMs: 5000, settleMs: 2500, tabMs: 100, sampleMs: 500 };
const TAB_STOPS = 150;               // the fleet's walk takes as many
const SCROLL_STEPS = 60;             // a page that grows as it is scrolled has no bottom
const TYPED = "hello";

/** What is said of a page before anything of it is seen. */
const unread = () => ({ dialogs: [], left: [], peakMb: null });

/** What has the focus: a short name for it, and whether it is a field that takes text and has not been the answer before. */
const focused = () => {
  const element = document.activeElement;
  if (!element || element === document.body) return { name: null, newField: false };
  const textInput = element.matches("textarea, input:not([type]), input[type=text], input[type=search], input[type=email], input[type=url], input[type=tel]");
  const seen = globalThis.frozenJoinFields ??= new WeakSet();
  const newField = (element.isContentEditable || (textInput && !element.readOnly && !element.disabled)) && !seen.has(element);
  if (newField) seen.add(element);
  return { name: element.tagName.toLowerCase() + (element.id ? `#${element.id}` : ""), newField };
};

/** The first line of what went wrong with a step. */
const reasonOf = (error) => String(error.message ?? error).split("\n", 1)[0];

const sawSomething = ({ dialogs, left }) => Boolean(dialogs?.length || left?.length);
// a dialog seen refuses the page whatever else happened, so a second reading could only lose it
const walkDidNotEnd = (reading) => /^the walk had not ended/.test(reading.error ?? "") && !sawSomething(reading);
// an error with nothing seen may be the stop itself, which fails the pages then in flight: such a page is read again
const isAnswer = (reading) => !reading.error || sawSomething(reading);

async function main([input, out, flag, limit]) {
  if (flag !== "--memory-limit" || !(Number(limit) > 0)) throw new Error("usage: frozen_join.mjs <pages.json> <readings.json> --memory-limit <MB>");
  const { chromium } = createRequire(path.join(process.cwd(), "/"))("@playwright/test");
  const saved = Object.fromEntries((savedAnswers(out, input).pages ?? []).map((reading) => [reading.address, reading]));
  const keep = (answers) => saveAnswers(out, { pages: Object.values(answers) });
  const pages = await readPages(JSON.parse(readFileSync(input, "utf8")).pages, saved, { read: (url) => readAlone(chromium, url, Number(limit)), keep });
  saveAnswers(out, { pages });
}

/** A reading of each of `pages`, in their order. `saved` holds those an earlier run ended with, by address; `read(url)` reads one page, and `keep(saved)` is called as each ends. */
export async function readPages(pages, saved, { read, keep }, atOnce = pagesAtOnce()) {
  const take = async ({ address, url }, again = {}) => {
    saved[address] = { address, url, ...again, ...(await read(url)) };
    keep(saved);
  };
  const isRead = ({ address, url }) => saved[address]?.url === url && isAnswer(saved[address]);
  await pooled(pages.filter((page) => !isRead(page)), atOnce, (page) => take(page));
  for (const page of pages.filter(({ address }) => walkDidNotEnd(saved[address]) && !saved[address].alone)) await take(page, { alone: true });
  return pages.map(({ address }) => saved[address]);
}

/** `readCopy` in a browser of the page's own, so that a memory reading belongs to it. A browser that fails is this page's error and no other's. */
async function readAlone(chromium, url, memoryLimitMb) {
  let browser;
  try {
    browser = await chromium.launch();
    return await readCopy(browser, url, memoryLimitMb);
  } catch (error) {
    return { ...unread(), error: reasonOf(error) };
  } finally {
    await browser?.close().catch(() => {});
  }
}

/** Read one served copy: `{ dialogs, left, peakMb, error? }`. It stops as soon as the page has left its address or a renderer has passed `memoryLimitMb`, as nothing after that changes the answer. A page whose walk did not end is an
 * error: nothing is known of the stops it did not reach. */
export async function readCopy(browser, url, memoryLimitMb, times = TIMES) {
  const found = { ...unread(), during: "load", tabStop: 0, focus: null };
  const context = await browser.newContext({ viewport: VIEWPORT, serviceWorkers: "block" });
  const memory = await browser.newBrowserCDPSession();
  const decided = () => found.error || found.left.length > 0 || found.peakMb > memoryLimitMb;
  const watchUntil = async (over) => {
    while (!over() && !decided()) {
      const mb = await largestRendererMb(memory);
      if (mb !== null) found.peakMb = Math.max(found.peakMb ?? 0, mb);
      await sleep(times.sampleMs);
    }
  };
  const after = (ms) => { const end = Date.now() + ms; return () => Date.now() >= end; };
  try {
    const page = await context.newPage();
    found.left = await holdToServer(context, page, url);
    await listen(page, url, found);
    const watched = after(times.watchMs), tooLong = after(times.longestMs);
    use(page, url, found, times).catch((error) => { found.error ??= `the ${found.during} failed: ${reasonOf(error)}`; });
    await watchUntil(() => (watched() && found.during === "wait") || tooLong());
    if (!decided() && found.during !== "wait") found.error = `the ${found.during} had not ended after ${times.longestMs / 1000} s (${found.tabStop} of ${TAB_STOPS} Tab stops)`;
    if (!decided()) {
      found.during = "reload";
      page.reload({ timeout: times.watchMs }).catch(() => {});      // a reload that fails is no loss: the page was read
      await watchUntil(after(times.afterReloadMs));
    }
  } catch (error) {
    found.error ??= reasonOf(error);
  } finally {
    await context.close();
  }
  const { dialogs, left, peakMb, error } = found;
  return { dialogs, left, peakMb, ...(error && { error }) };
}

/** Load the copy and use it as a capture does. It ends when it is done: the caller bounds it, as a page that keeps its thread busy answers nothing. */
async function use(page, url, found, times) {
  const response = await page.goto(url, { waitUntil: "load", timeout: times.watchMs });
  if (response && response.status() >= 400) throw new Error(`the page answered ${response.status()}`);
  await sleep(times.settleMs);
  found.during = "scroll"; await scrollThrough(page, times);
  found.during = "walk"; await walk(page, found, times);
  found.during = "wait";
}

async function scrollThrough(page, times) {
  for (let step = 0; step < SCROLL_STEPS; step += 1) {
    const more = await page.evaluate(() => { window.scrollBy(0, window.innerHeight); return window.scrollY + window.innerHeight < document.documentElement.scrollHeight; });
    await sleep(times.tabMs);
    if (!more) break;
  }
  await page.evaluate(() => window.scrollTo(0, 0));
}

/** Tab through the page, and type once in each field that takes text: some pages ask before a reload only once text was typed (18149). */
async function walk(page, found, times) {
  while (found.tabStop < TAB_STOPS) {
    found.tabStop += 1;
    await page.keyboard.press("Tab");
    await sleep(times.tabMs);
    const { name, newField } = await page.evaluate(focused);
    found.focus = name;
    if (newField) await page.keyboard.type(TYPED);
  }
}

/** Write down every dialog `page` opens and every other document its window goes to, from now on. A dialog is answered, since the page waits on it. */
async function listen(page, url, found) {
  const startedAt = Date.now();
  page.on("dialog", (dialog) => {
    found.dialogs.push({ kind: dialog.type(), text: dialog.message(), atMs: Date.now() - startedAt, during: found.during, tabStop: found.tabStop, focus: found.focus });
    const answered = dialog.type() === "beforeunload" ? dialog.accept() : dialog.dismiss();
    answered.catch(() => {});      // the page may have gone by the time it is answered
  });
  // CDP's event and not Playwright's, which also fires where a page only rewrites its own address (history.replaceState) and stays the document it was
  const session = await page.context().newCDPSession(page);
  session.on("Page.frameNavigated", ({ frame }) => {
    if (!frame.parentId && !frame.unreachableUrl && !samePage(frame.url, url)) found.left.push(frame.url);
  });
  await session.send("Page.enable");
  page.on("crash", () => { found.error ??= "the page's renderer crashed"; });
}

/** Whether two addresses are one page: the same origin and path. What follows the path is left out, as a page may write its own state there. */
export function samePage(one, other) {
  const [a, b] = [one, other].map((address) => { const url = new URL(address); return url.origin + url.pathname.replace(/\/+$/, ""); });
  return a === b;
}

/** The largest renderer of `browser` in MB, or null where none could be read. */
async function largestRendererMb(session) {
  const { processInfo } = await session.send("SystemInfo.getProcessInfo");
  const sizes = processInfo.filter((p) => p.type === "renderer").map((p) => residentMb(p.id)).filter((mb) => mb !== null);
  return sizes.length > 0 ? Math.max(...sizes) : null;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.argv.slice(2));
