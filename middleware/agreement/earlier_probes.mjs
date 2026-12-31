// A11-1173: where a box's Tab walk really started. The box's sweeps leave a page scrolled, and two of its probes then pressed Tab before the walk (`walkStart.earlierTabs`, capture_viewport.py). Each went to the document's
// start and tabbed through the first stops (screenreader-worker 0.30.7 `capture-probes.ts`: `probeFocusContext`, `probeFocusReveal`), which moves the page. Those steps are pressed here, on the served page, with no
// Foresay attached, so that they are not heard as stops of the walk; only the scroll position they leave is carried over.
//
//   node earlier_probes.mjs <pages.json> <cache dir> [--serve <serve.json>]... [--concurrency <n>]
//
// Run IN a project of a reading (earlier_probes.sh): its @playwright/test and Chromium, its `base.config.ts` and its `tests/corpus` functions are the walk's own. The pages file is written again: `walkStart.scrollY` is
// the measured place and `walkStart.sweptTo` the sweeps'. A page that cannot be measured starts where its sweeps ended and says `earlierProbes: "failed"`. An answer is kept in the cache dir, and used again for the same
// snapshot, viewport, sweeps' place, Tabs, Chromium build and code.
/* global window */      // inside page.evaluate
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import process from "node:process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { poolSize, pooled } from "./frozen_record.mjs";

export const PAGE_CAP_MS = 180_000;      // the last guard: a page whose script never gives the browser back is recorded as not measured
const SUITE_FILES = ["start.ts", "walk-start.ts", "settle.ts", "as-captured.ts", "open.ts", "walk.ts"];

/** The scroll position of `page` once the box's earlier probes have run on it: from where the sweeps left it (`sweptTo`), for each probe to the document's start and its Tabs, and to the start once more, as the walk goes. */
export async function placeAfterProbes(page, { sweptTo, earlierTabs }, suite) {
  await suite.scrollToWalkStart(page, { scrollY: sweptTo });
  for (const tabs of earlierTabs) {
    await suite.startAtDocumentStart(page);
    for (let tab = 0; tab < tabs; tab += 1) {
      await page.keyboard.press("Tab");
      await page.waitForTimeout(suite.TAB_PACE_MS);
    }
  }
  await suite.startAtDocumentStart(page);
  return page.evaluate(() => window.scrollY);
}

/** One page opened and prepared as the corpus walk prepares it, and measured. */
async function measureOne(job, { browser, suite, use }) {
  const context = await browser.newContext({ ...use, ...(job.viewport ? { viewport: job.viewport } : {}) });
  let timer;
  const measured = async () => {
    await suite.holdKeysFromThePage(context);
    const { page } = await suite.openPage(await context.newPage(), job.address, { waitForListener: false });
    await suite.asCaptured(page);
    await suite.scrollThrough(page);
    await page.waitForTimeout(suite.SETTLE_MS);
    return placeAfterProbes(page, job, suite);
  };
  try {
    const capped = new Promise((_, refuse) => { timer = setTimeout(() => refuse(new Error(`not measured in ${PAGE_CAP_MS / 1000} s`)), PAGE_CAP_MS); });
    return await Promise.race([measured(), capped]);
  } finally {
    clearTimeout(timer);
    await context.close();
  }
}

/** The processes the kernel has ended at the copy's memory limit so far (copy_limit.py, `COPY_LIMIT_EVENTS`), or none where no limit holds. */
const killsSoFar = () => Number(/^oom_kill (\d+)/m.exec(process.env.COPY_LIMIT_EVENTS ? readFileSync(process.env.COPY_LIMIT_EVENTS, "utf8") : "")?.[1] ?? 0);

/** Says to copy_limit.py that this page's own tab was what it ended, as the walk's test does (memory.ts): else it reads the whole measurement again with less memory, and then refuses the reading. */
function noteKill(address, from) {
  const to = killsSoFar();
  if (!process.env.COPY_LIMIT_NOTES || to === from) return;
  writeFileSync(path.join(process.env.COPY_LIMIT_NOTES, `${createHash("sha256").update(address).digest("hex")}.json`), JSON.stringify({ address, from, to, over: true }));
}

/** The cache file of one job, or nothing where no snapshot says which bytes the page is: it is then measured each time. */
function cacheFile(job, { cacheDir, snapshotOf, code, browser }) {
  const snapshot = snapshotOf(job.address);
  if (!snapshot) return undefined;
  const key = JSON.stringify([snapshot, job.viewport ?? null, job.sweptTo, job.earlierTabs, browser.version(), code]);
  return path.join(cacheDir, `${createHash("sha256").update(key).digest("hex")}.json`);
}

async function walkStartOf(page, found, tally) {
  const { earlierProbes, ...walkStart } = page.walkStart;      // eslint-disable-line no-unused-vars -- an earlier run's failure is not this run's
  const job = { address: page.address, viewport: page.viewport, sweptTo: walkStart.sweptTo ?? walkStart.scrollY, earlierTabs: walkStart.earlierTabs };
  const file = cacheFile(job, found);
  const kills = killsSoFar();
  try {
    let scrollY;
    if (file && existsSync(file)) { scrollY = JSON.parse(readFileSync(file, "utf8")).scrollY; tally.cached += 1; }
    else {
      scrollY = await measureOne(job, found);
      if (file) writeFileSync(file, JSON.stringify({ scrollY }));
    }
    if (scrollY !== job.sweptTo) tally.moved += 1;
    return { ...walkStart, scrollY, sweptTo: job.sweptTo };
  } catch (error) {
    tally.failed += 1;
    noteKill(page.address, kills);
    console.warn(`earlier_probes.mjs: ${page.address} was not measured, and starts where its sweeps ended: ${String(error.message ?? error).split("\n")[0]}`);
    return { ...walkStart, scrollY: job.sweptTo, earlierProbes: "failed" };      // never a place an earlier build measured
  }
}

/** `pages` with the walk start of each page that has `earlierTabs` measured (`found`: browser, suite, use, cacheDir, snapshotOf, code), and every other page as it was; and how many were measured, moved, cached and failed. */
export async function measure(pages, found, size = poolSize()) {
  const tally = { pages: pages.filter((p) => p.walkStart?.earlierTabs).length, moved: 0, cached: 0, failed: 0 };
  mkdirSync(found.cacheDir, { recursive: true });
  const sample = await pooled(pages, size, async (page) => (page.walkStart?.earlierTabs ? { ...page, walkStart: await walkStartOf(page, found, tally) } : page));
  return { sample, tally };
}

/** `snapshotOf(address)` from the `serve.json` of each server of saved pages: what is served on the address's port (frozen_pages.py `served`). */
export function snapshotsOf(serveFiles) {
  const served = new Map();
  for (const file of serveFiles.filter((f) => existsSync(f))) {
    for (const page of JSON.parse(readFileSync(file, "utf8")).pages ?? []) if (page.served) served.set(`${page.port}`, page.served);
  }
  return (address) => served.get(new URL(address).port);
}

/** The corpus walk's own functions and configuration, from the project this runs in: one @playwright/test, the walk's. */
async function projectAt(directory) {
  const corpus = (file) => path.join(directory, "tests", "corpus", file);
  const load = (file) => import(pathToFileURL(file).href);
  const suite = Object.assign({}, ...await Promise.all(SUITE_FILES.map((file) => load(corpus(file)))));
  const { config } = await load(path.join(directory, "base.config.ts"));
  const { launchOptions, ...use } = { ...config.use, ...config.projects.find((p) => p.name === "corpus").use };
  const code = createHash("sha256");
  for (const file of [fileURLToPath(import.meta.url), ...SUITE_FILES.map(corpus)]) code.update(readFileSync(file));
  code.update(JSON.stringify([use, launchOptions.args]));      // the user agent, the language, the switches
  const { chromium } = createRequire(path.join(directory, "/"))("@playwright/test");
  return { suite, use, launchOptions, chromium, code: code.digest("hex") };
}

function argumentsOf(argv) {
  const [pagesFile, cacheDir, ...rest] = argv;
  const serve = [];
  let size = poolSize();
  for (let i = 0; i < rest.length; i += 2) {
    if (rest[i] === "--serve") serve.push(rest[i + 1]);
    else if (rest[i] === "--concurrency") size = Math.min(size, Number(rest[i + 1]));
    else throw new Error("usage: earlier_probes.mjs <pages.json> <cache dir> [--serve <serve.json>]... [--concurrency <n>]");
  }
  return { pagesFile: path.resolve(pagesFile), cacheDir: path.resolve(cacheDir), serve, size };
}

async function main(argv) {
  const { pagesFile, cacheDir, serve, size } = argumentsOf(argv);
  const listed = JSON.parse(readFileSync(pagesFile, "utf8"));
  if (!listed.sample.some((p) => p.walkStart?.earlierTabs)) return;
  process.env.CORPUS_PAGES = pagesFile;      // base.config.ts then launches the browser with the boxes' fonts, as for the walk
  const { suite, use, launchOptions, chromium, code } = await projectAt(process.cwd());
  const browser = await chromium.launch(launchOptions);
  try {
    const { sample, tally } = await measure(listed.sample, { browser, suite, use, code, cacheDir, snapshotOf: snapshotsOf(serve) }, size);
    writeFileSync(pagesFile, `${JSON.stringify({ ...listed, sample }, null, 1)}\n`);
    console.log(`earlier_probes.mjs: ${tally.pages} pages the box pressed Tab on before its walk: ${tally.moved} start elsewhere than their sweeps ended, ${tally.cached} from the cache, ${tally.failed} not measured`);
  } finally {
    await browser.close();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.argv.slice(2));
