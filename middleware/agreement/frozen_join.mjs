// A11-838: the browser half of frozen_join.py. Each served copy is loaded in a Chromium of its own, scrolled, walked with Tab, typed in and reloaded, and what the fleet loses a capture on is written down: the JavaScript dialogs,
// the largest renderer, and the addresses the page tried to leave for. It judges nothing: frozen_join.py does.
//
//   node frozen_join.mjs <pages.json> <readings.json> --memory-limit <MB>      <pages.json> is `{ pages: [{ address, url }] }`, as serve.json is
//
// Pages run side by side, at most $ATOMAUT_BUDGET_JOBS where it is set. @playwright/test is the one of the directory this runs IN, as for frozen_record.mjs. Linux only: the memory is read from /proc.
/* global window, document */      // inside page.evaluate
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";
import { pathToFileURL } from "node:url";
import { VIEWPORT, holdToServer, pooled, poolSize } from "./frozen_record.mjs";

export const TIMES = { watchMs: 45_000, afterReloadMs: 5_000, settleMs: 2_500, tabMs: 100, sampleMs: 500 };
const TAB_STOPS = 150;               // the fleet's walk takes as many
const SCROLL_STEPS = 60;             // a page that grows as it is scrolled has no bottom
const TYPED = "hello";
const KB_PER_MB = 1024;

/** The resident memory of a process in MB, which is what the worker's own limit reads (its working set), or null where the process has gone. */
export function residentMb(pid) {
  try { return Math.round(Number(/^VmRSS:\s+(\d+) kB/m.exec(readFileSync(`/proc/${pid}/status`, "utf8"))[1]) / KB_PER_MB); } catch { return null; }
}

/** The largest renderer of `browser` in MB, or null where none could be read. */
async function largestRendererMb(session) {
  const { processInfo } = await session.send("SystemInfo.getProcessInfo");
  const sizes = processInfo.filter((p) => p.type === "renderer").map((p) => residentMb(p.id)).filter((mb) => mb !== null);
  return sizes.length ? Math.max(...sizes) : null;
}

/** Whether two addresses are one page: the same origin and path. What follows the path is left out, as a page may write its own state there. */
export function samePage(one, other) {
  const [a, b] = [one, other].map((address) => { const url = new URL(address); return url.origin + url.pathname.replace(/\/+$/, ""); });
  return a === b;
}

/** Write down every dialog and every address `page` moves to, from now on. A dialog is answered, since the page waits on it. */
function listen(page, url, found, startedAt) {
  page.on("dialog", (dialog) => {
    found.dialogs.push({ kind: dialog.type(), text: dialog.message(), atMs: Date.now() - startedAt, during: found.during, tabStop: found.tabStop, focus: found.focus });
    const answered = dialog.type() === "beforeunload" ? dialog.accept() : dialog.dismiss();
    answered.catch(() => {});      // the page may have gone by the time it is answered
  });
  page.on("framenavigated", (frame) => {
    if (frame === page.mainFrame() && /^https?:/.test(frame.url()) && !samePage(frame.url(), url)) found.left.push(frame.url());
  });
  page.on("crash", () => { found.error ??= "the page's renderer crashed"; });
}

async function scrollThrough(page, times) {
  for (let step = 0; step < SCROLL_STEPS; step += 1) {
    const more = await page.evaluate(() => { window.scrollBy(0, window.innerHeight); return window.scrollY + window.innerHeight < document.documentElement.scrollHeight; });
    await sleep(times.tabMs);
    if (!more) break;
  }
  await page.evaluate(() => window.scrollTo(0, 0));
}

/** What has the focus: a short name for it, and whether it takes text. */
const focused = () => {
  const el = document.activeElement;
  if (!el || el === document.body) return { name: null, takesText: false };
  const textInput = el.matches("textarea, input:not([type]), input[type=text], input[type=search], input[type=email], input[type=url], input[type=tel]");
  return { name: el.tagName.toLowerCase() + (el.id ? `#${el.id}` : ""), takesText: el.isContentEditable || (textInput && !el.readOnly && !el.disabled) };
};

/** Tab through the page, and type once in each field that takes text: some pages ask before a reload only once text was typed (18149). */
async function walk(page, found, times) {
  const typedIn = new Set();
  for (found.tabStop = 1; found.tabStop <= TAB_STOPS; found.tabStop += 1) {
    await page.keyboard.press("Tab");
    await sleep(times.tabMs);
    const { name, takesText } = await page.evaluate(focused);
    found.focus = name;
    if (takesText && !typedIn.has(name)) { typedIn.add(name); await page.keyboard.type(TYPED); }
  }
  found.tabStop = TAB_STOPS;
}

/** Load the copy and use it as a capture does. It ends when it is done: the caller bounds it, as a page that keeps its thread busy answers nothing. */
async function use(page, url, found, times) {
  const response = await page.goto(url, { waitUntil: "load", timeout: times.watchMs });
  if (response && response.status() >= 400) { found.error = `the page answered ${response.status()}`; return; }
  await sleep(times.settleMs);
  found.during = "scroll"; await scrollThrough(page, times);
  found.during = "walk"; await walk(page, found, times);
}

/** The first line of what went wrong with a step. */
const reasonOf = (error) => String(error.message ?? error).split("\n")[0];

/** Read one served copy: `{ dialogs, left, peakMb, error? }`. It stops as soon as the page has left its address or a renderer has passed `memoryLimitMb`, as nothing after that changes the answer. */
export async function readCopy(browser, url, memoryLimitMb, times = TIMES) {
  const found = { dialogs: [], left: [], peakMb: null, during: "load", tabStop: 0, focus: null };
  const context = await browser.newContext({ viewport: VIEWPORT, serviceWorkers: "block" });
  const session = await browser.newBrowserCDPSession();
  const decided = () => found.error || found.left.length > 0 || found.peakMb > memoryLimitMb;
  const watchFor = async (ms) => {
    for (const end = Date.now() + ms; Date.now() < end && !decided();) {
      const mb = await largestRendererMb(session);
      if (mb !== null) found.peakMb = Math.max(found.peakMb ?? 0, mb);
      await sleep(times.sampleMs);
    }
  };
  try {
    const page = await context.newPage();
    listen(page, url, found, Date.now());
    await holdToServer(context, page, url, found.left);
    // a step fails when the page navigates under it: only a load that failed is an answer
    use(page, url, found, times).catch((error) => { if (found.during === "load") found.error ??= reasonOf(error); });
    await watchFor(times.watchMs);
    if (!decided()) {
      if (found.during === "load") found.error = `the load had not finished after ${times.watchMs / 1000} s`;
      found.during = "reload";
      page.reload({ timeout: times.watchMs }).catch(() => {});
      await watchFor(times.afterReloadMs);
    }
  } catch (error) {
    found.error ??= reasonOf(error);
  } finally {
    await context.close();
  }
  const { dialogs, left, peakMb, error } = found;
  return { dialogs, left, peakMb, ...(error ? { error } : {}) };
}

/** How many pages run at once: the board's lease where there is one. */
export function jobsAtOnce(lease = process.env.ATOMAUT_BUDGET_JOBS) { return Number(lease) >= 1 ? Math.floor(Number(lease)) : poolSize(); }

async function main([input, out, flag, limit]) {
  if (flag !== "--memory-limit" || !(Number(limit) > 0)) throw new Error("usage: frozen_join.mjs <pages.json> <readings.json> --memory-limit <MB>");
  const { chromium } = createRequire(path.join(process.cwd(), "/"))("@playwright/test");
  const pages = await pooled(JSON.parse(readFileSync(input, "utf8")).pages, jobsAtOnce(), async ({ address, url }) => {
    const browser = await chromium.launch();      // one for each page, so that a memory reading belongs to it
    try { return { address, ...await readCopy(browser, url, Number(limit)) }; } finally { await browser.close(); }
  });
  writeFileSync(out, `${JSON.stringify({ pages }, null, 1)}\n`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.argv.slice(2));
