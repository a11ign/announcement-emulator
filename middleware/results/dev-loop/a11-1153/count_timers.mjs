// A11-1153, run once: how many saved pages act on a timer after a time without input. Each page is opened twice on Playwright's fake clock, which is then moved on 10 minutes: once with no input, and once with a scroll and a mouse
// move every 30 s. A page acts on the timer where only the run with no input gets another document, a new dialog, or a body mostly redrawn.
//
//     middleware/agreement/copy_limit.sh <workers> node count_timers.mjs <dev-pages.json> <the page server's address> <workers> <out.json>      (from middleware, or with NODE_PATH to its packages)
//
// Ports, kinds and seconds only: no page text (ADR 0047).
import { readFileSync, writeFileSync } from "node:fs";
import process from "node:process";
import { chromium } from "@playwright/test";

const [listed, bind, workers, out] = process.argv.slice(2);
const TOTAL_S = 600, STEP_S = 10, INPUT_EVERY_S = 30, SETTLE_MS = 150, LOAD_MS = 30_000;
const parsed = JSON.parse(readFileSync(listed, "utf8"));
const ports = (Array.isArray(parsed) ? parsed : parsed.sample).map((p) => new URL(p.address).port);

/** The open dialogs of the page, and the share of the elements marked after the load that are still in it. */
const look = () => ({
  dialogs: [...document.querySelectorAll('dialog[open], [role="dialog"], [role="alertdialog"], [aria-modal="true"]')].filter((e) => e.checkVisibility({ visibilityProperty: true })).length,
  kept: window.__marked ? window.__marked.filter((e) => e.isConnected).length / window.__marked.length : 0,
});

async function watched(browser, port, withInput) {
  const context = await browser.newContext({ viewport: { width: 1904, height: 1041 }, reducedMotion: "reduce" });
  const happened = {};
  let atS = 0, watching = false;
  const note = (kind) => { if (watching) happened[kind] ??= atS; };
  try {
    const page = await context.newPage();
    await page.clock.install();
    await page.goto(`http://${bind}:${port}/`, { waitUntil: "load", timeout: LOAD_MS }).catch(() => undefined);      // a page whose load never ends is watched as it is
    await page.waitForTimeout(1500);
    await page.evaluate(() => { window.__marked = [...document.body.getElementsByTagName("*")]; });
    const before = await page.evaluate(look);
    watching = true;
    page.on("domcontentloaded", () => note("another document")).on("dialog", (dialog) => { note("native dialog"); dialog.dismiss().catch(() => undefined); }).on("close", () => note("closed")).on("crash", () => note("crashed"));
    for (atS = STEP_S; atS <= TOTAL_S && !happened["another document"]; atS += STEP_S) {
      if (withInput && atS % INPUT_EVERY_S === 0) {
        await page.mouse.move(100 + (atS % 200), 300);
        await page.mouse.wheel(0, atS % (2 * INPUT_EVERY_S) === 0 ? -200 : 200);
      }
      await page.clock.fastForward(STEP_S * 1000).catch(() => undefined);
      await page.waitForTimeout(SETTLE_MS);
      const now = await page.evaluate(look).catch(() => null);      // a document being left cannot be asked
      if (now && !happened["another document"]) {
        if (now.dialogs > before.dialogs) note("new dialog");
        if (now.kept < 0.5) note("body redrawn");
      }
    }
    return happened;
  } finally {
    watching = false;      // the context closing is no doing of the page's
    await context.close().catch(() => undefined);
  }
}

const browser = await chromium.launch();
const results = [], waiting = [...ports];
const within = (work, ms) => Promise.race([work, new Promise((_, reject) => setTimeout(() => reject(new Error(`not ended in ${ms} ms`)), ms).unref())]);
await Promise.all(Array.from({ length: Number(workers) }, async () => {
  for (let port = waiting.shift(); port; port = waiting.shift()) {
    try {
      const alone = await within(watched(browser, port, false), 120_000);
      const fed = Object.keys(alone).length ? await within(watched(browser, port, true), 120_000) : {};      // nothing happened with no input: there is nothing to tell apart
      results.push({ port, alone, fed, acts: Object.fromEntries(Object.entries(alone).filter(([kind]) => !(kind in fed))) });
    } catch (error) {
      results.push({ port, notJudged: String(error).split("\n")[0].slice(0, 80) });
    }
    writeFileSync(out, JSON.stringify(results, null, 1));
    console.log(`${results.length} of ${ports.length}`);
  }
}));
await browser.close();
const acting = results.filter((r) => r.acts && Object.keys(r.acts).length);
console.log(`pages ${ports.length}, judged ${results.filter((r) => r.acts).length}, act on the timer ${acting.length}`);
for (const r of acting) console.log(`${r.port} ${JSON.stringify(r.acts)}`);
