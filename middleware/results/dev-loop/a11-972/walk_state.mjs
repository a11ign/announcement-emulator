// A11-972: what the two rules tried change on the saved pages, with no Foresay: which strips the strip rule leaves alone, and where the end rule (dropped) left a page beside where the boxes swept it.
//
//     node walk_state.mjs <pages.json (dev_loop.sh's dev-pages.json)> <out.json> <host>=<port offset> <records dir>...
//
// `capture-host` in a page's address is replaced by <host>, and ports from 18400 up are moved by <port offset> (a server of one's own). <records dir> holds the unpacked fleet records. The output holds ports and numbers only.
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";
import { chromium } from "@playwright/test";
import { openPage } from "../../../sample-suite/tests/corpus/open.ts";
import { asCaptured } from "../../../sample-suite/tests/corpus/as-captured.ts";
import { scrollThrough } from "../../../sample-suite/tests/corpus/settle.ts";
import { readThrough } from "../../../sample-suite/tests/corpus/read-through.ts";
import { hasRepeatingTimer, waitForTurning, watchTimers } from "../../../sample-suite/tests/corpus/turning.ts";
import { config } from "../../../sample-suite/base.config.ts";

const [pagesFile, out, served, ...recordDirs] = process.argv.slice(2);
const [host, offset] = served.split("=");
const listed = JSON.parse(readFileSync(pagesFile, "utf8"));
const pages = Array.isArray(listed) ? listed : listed.sample;
const boxes = new Map();      // port -> [{ scrollY, documentHeight }] of each pass
for (const dir of recordDirs) {
  for (const name of readdirSync(dir)) {
    const port = Number(/^capture-host-(\d+)-.*\.json$/.exec(name)?.[1]);
    const extent = JSON.parse(readFileSync(join(dir, name), "utf8")).capture?.diagnostics?.find((d) => d.event === "sweepPageExtent")?.before;
    if (port && extent) boxes.set(port, [...(boxes.get(port) ?? []), { scrollY: extent.scrollY, documentHeight: extent.documentHeight }]);
  }
}

const corpus = config.projects.find((project) => project.name === "corpus").use;
const browser = await chromium.launch(corpus.launchOptions);

/** A context as the corpus project's is, at the page's size. */
const boxContext = (viewport) => browser.newContext({ userAgent: corpus.userAgent, viewport: viewport ?? corpus.viewport, reducedMotion: "reduce" });

/** How many strips the walk of before moved on a page at rest: the page is opened again, told to have a repeating timer. A timer set in the page would not do: a saved page's timers are frozen. */
async function movedBefore(url, viewport) {
  const context = await boxContext(viewport);
  await context.addInitScript(() => Object.defineProperty(window, Symbol.for("a11yRepeatingTimers"), { value: () => [4000] }));
  try {
    const { page } = await openPage(await context.newPage(), url);
    await asCaptured(page);
    await scrollThrough(page);
    return await readThrough(page);
  } finally {
    await context.close();
  }
}

const results = [];
for (const { address, viewport } of pages.filter((p) => p.address.startsWith("http://capture-host:"))) {      // the saved pages: a live page is not opened
  const port = Number(new URL(address.replace("//capture-host:", "//h:")).port);
  const context = await boxContext(viewport);
  await watchTimers(context);
  try {
    const url = address.replace(`//capture-host:${port}`, `//${host}:${port >= 18400 ? port + Number(offset) : port}`);
    const { page } = await openPage(await context.newPage(), url);
    await asCaptured(page);
    await scrollThrough(page);
    const turns = await hasRepeatingTimer(page);
    // the walk of before moved strips on every page, so on a page at rest what it moved is counted on a page opened for that
    const moved = turns ? await readThrough(page) : await movedBefore(url, viewport);
    if (turns) await waitForTurning(page);
    // the end rule that was tried and dropped (closing.md): the page is left at its end
    await page.evaluate(() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: "instant" }));
    await page.waitForTimeout(2500);
    const walk = await page.evaluate(() => ({ scrollY: Math.round(window.scrollY), documentHeight: document.documentElement.scrollHeight, innerHeight: window.innerHeight }));
    results.push({ port, turns, moved, walk, boxes: boxes.get(port) ?? [] });
  } catch (error) {
    results.push({ port, error: String(error).split("\n")[0].replaceAll(host, "capture-host") });
  }
  await context.close();
  writeFileSync(out, JSON.stringify(results, null, 1));
}
await browser.close();

// where a sweep found the page: at its top, at its end, or between
const where = ({ scrollY, documentHeight }, innerHeight) => (documentHeight <= innerHeight + 2 ? "fits" : scrollY >= documentHeight - innerHeight - 2 ? "end" : scrollY <= 2 ? "top" : "between");
const counts = {};
for (const { walk, boxes: passes, error } of results) {
  if (error) continue;
  for (const pass of passes) {
    const at = where(pass, walk.innerHeight);
    counts[at] = (counts[at] ?? 0) + 1;
  }
}
console.log("captures by where their sweeps found the page:", counts);
console.log("moved by the walk of before and left alone now:", results.filter((r) => r.moved > 0 && !r.turns).map((r) => r.port).join(","));
console.log("moved now as before:", results.filter((r) => r.moved > 0 && r.turns).map((r) => r.port).join(","));
console.log("swept at the top or between by a box, on a page taller than the window:", results.filter((r) => !r.error && r.boxes.some((b) => ["top", "between"].includes(where(b, r.walk.innerHeight)))).map((r) => r.port).join(","));
console.log("errors:", results.filter((r) => r.error).map((r) => `${r.port}: ${r.error}`));
