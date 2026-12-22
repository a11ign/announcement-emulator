// A11-630: record each page once as a Playwright HAR, and read a page's title, heading and link counts (the census the fidelity gate compares).
//
//   node frozen_record.mjs record <pages.json> <har dir>    one HAR for each page of `sample`, and <har dir>/census.json of the live loads
//   node frozen_record.mjs census <serve.json> <out.json>   the census of each served snapshot
//
// Both take `--concurrency <n>` (default 8, or 4 when less than 18 GB is free, as dev_loop.sh picks its workers).
// @playwright/test is the one of the directory this runs IN, so it runs inside a dev-loop project and uses that project's Playwright Chromium: no browser is bundled.
/* global window, document */      // inside page.evaluate
import { createRequire } from "node:module";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { freemem } from "node:os";
import path from "node:path";
import process from "node:process";
import { pathToFileURL } from "node:url";

export const VIEWPORT = { width: 1008, height: 729 };      // the corpus project's, which is the fleet's window
const LOAD_TIMEOUT_MS = 60_000;
const QUIET_TIMEOUT_MS = 30_000;
const SETTLE_MS = 5_000;
const SCROLL_STEPS = 60;                             // a page that grows as it is scrolled has no bottom
const DIALOGS_COUNTED = ["alert", "confirm", "prompt"];      // a `beforeunload` is the browser's, not a page's JavaScript dialog on load

export function poolSize(freeBytes = freemem()) { return freeBytes < 18 * 1024 ** 3 ? 4 : 8; }

/** `work(item, index)` over `items`, `size` at a time; the results in the items' order. */
export async function pooled(items, size, work) {
  const results = new Array(items.length);
  let next = 0;
  const worker = async () => {
    for (let i = next++; i < items.length; i = next++) results[i] = await work(items[i], i);
  };
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, worker));
  return results;
}

async function settle(page) {
  await page.waitForLoadState("networkidle", { timeout: QUIET_TIMEOUT_MS }).catch(() => {});      // a page that never goes quiet is read as it is
  for (let step = 0; step < SCROLL_STEPS; step += 1) {      // so that what is fetched on scrolling is fetched
    const more = await page.evaluate(() => { window.scrollBy(0, window.innerHeight); return window.scrollY + window.innerHeight < document.documentElement.scrollHeight; });
    await page.waitForTimeout(100);
    if (!more) break;
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(SETTLE_MS);
}

const census = () => ({
  title: document.title,
  headings: document.querySelectorAll("h1, h2, h3, h4, h5, h6, [role=heading]").length,
  links: document.querySelectorAll("a[href], area[href], [role=link]").length,
});

/** Whether `request` sends the page's own window somewhere. The first request of a window the page opens has no frame yet, and Playwright throws where it is asked for one. */
function movesWindow(request, page) {
  if (!request.isNavigationRequest()) return false;
  try { return request.frame() === page.mainFrame(); } catch { return false; }
}

/** Refuse every http request of `page` to a host other than `url`'s; the list returned fills with the addresses it tried to navigate itself to. The served policy stops what a page fetches, not where its script sends the window. */
export async function holdToServer(context, page, url) {
  const left = [];
  const served = new URL(url).origin;
  await context.route(/^https?:/, (route) => {
    const request = route.request();
    if (new URL(request.url()).origin === served) return route.continue();
    if (movesWindow(request, page)) left.push(request.url());
    return route.abort();
  });
  return left;
}

/** Listen for the JavaScript dialogs `page` opens, from now on: each is dismissed (a page waits on it, and the load would stall) and its type kept in the list returned (A11-739: a page that opens one on load is no exam page; the frozen server blocking ad scripts made 18143 and 18321 open an anti-adblock `confirm()`). */
function recordDialogs(page) {
  const opened = [];
  page.on("dialog", (dialog) => {
    if (DIALOGS_COUNTED.includes(dialog.type())) opened.push(dialog.type());
    const answered = dialog.type() === "beforeunload" ? dialog.accept() : dialog.dismiss();      // as Playwright answers them with no listener: a page may leave
    answered.catch(() => {});      // the page may have gone by the time it is answered
  });
  return opened;
}

/** Load `url` in a context of its own and count it. With `har`, the context records it. With `held`, the load is kept to the url's own server and `left` says where it tried to go. An answer of 400 or more is no page: a bot wall or an error is not a copy of the page asked for. `dialogs` lists the types of the JavaScript dialogs opened from before the load until the page had settled. */
export async function readPage(browser, url, { har, held = false } = {}) {
  const context = await browser.newContext({
    viewport: VIEWPORT, serviceWorkers: "block",      // a service worker would answer requests the HAR then lacks
    ...(har ? { recordHar: { path: har, content: "embed", mode: "full" } } : {}),
  });
  let left = [];
  try {
    const page = await context.newPage();
    const dialogs = recordDialogs(page);
    if (held) left = await holdToServer(context, page, url);
    const response = await page.goto(url, { waitUntil: "load", timeout: LOAD_TIMEOUT_MS });
    if (response && response.status() >= 400) return { error: `the page answered ${response.status()}` };
    await settle(page);
    return { finalUrl: page.url(), ...await page.evaluate(census), dialogs, ...(held ? { left } : {}) };
  } catch (error) {
    return { error: String(error.message ?? error).split("\n")[0], ...(left.length ? { left } : {}) };
  } finally {
    await context.close();      // writes the HAR
  }
}

const readJson = (file) => JSON.parse(readFileSync(file, "utf8"));
const writeJson = (file, value) => writeFileSync(file, `${JSON.stringify(value, null, 1)}\n`);

function concurrencyOf(args) {
  const at = args.indexOf("--concurrency");
  if (at === -1) return { size: poolSize(), rest: args };
  return { size: Number(args[at + 1]), rest: [...args.slice(0, at), ...args.slice(at + 2)] };
}

/** The jobs of a command: what to load, under which address, and the HAR to record it to (record only). */
function jobsOf(command, input, out) {
  if (command === "record") {
    mkdirSync(out, { recursive: true });
    return readJson(input).sample.map((p, i) => ({ address: p.address, url: p.address, har: `page-${String(i).padStart(3, "0")}.har` }));
  }
  if (command === "census") return readJson(input).pages.map((p) => ({ address: p.address, url: p.url }));
  throw new Error("usage: frozen_record.mjs record <pages.json> <har dir> | census <serve.json> <out.json>  [--concurrency <n>]");
}

async function main(argv) {
  const { size, rest: [command, input, out] } = concurrencyOf(argv);
  const jobs = jobsOf(command, input, out);
  const { chromium } = createRequire(path.join(process.cwd(), "/"))("@playwright/test");
  const browser = await chromium.launch();
  try {
    const pages = await pooled(jobs, size, async (job) => {
      const found = await readPage(browser, job.url, { har: job.har && path.join(out, job.har), held: command === "census" });
      console.log(`${found.error ? "failed" : "read"} ${job.address}${found.error ? `: ${found.error}` : ""}`);
      return { address: job.address, ...(job.har ? { har: job.har } : {}), ...found };
    });
    writeJson(command === "record" ? path.join(out, "census.json") : out, { pages });
  } finally {
    await browser.close();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.argv.slice(2));
