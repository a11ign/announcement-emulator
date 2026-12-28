// A11-1084: where a keyboard's Tab goes on a loaded page, and where it goes after the worker's walk-start reset. Chromium alone: no screen reader.
// It prints the pages' own words, so its output stays on the host (ADR 0047).
//
//     sh ../../../agreement/copy_limit.sh 1 node keyboard_tab.mjs <a folder that has @playwright/test> <a file holding FOCUS_RESET_EXPRESSION> <url>...
//
// FOCUS_RESET_EXPRESSION is screenreader-worker's, src/browser-session.ts.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

const [project, resetFile, ...urls] = process.argv.slice(2);
const { chromium } = createRequire(`${project}/x.js`)("@playwright/test");
const reset = readFileSync(resetFile, "utf8");
const TABS = 12;
// what a page needs after its load to have put up a consent banner and focused it
const SETTLE_MS = 4000;

const describeFocus = () => {
  const element = document.activeElement;
  if (!element || element === document.body) return "body";
  const name = (element.getAttribute("aria-label") || element.textContent || "").trim().replace(/\s+/g, " ").slice(0, 30);
  return `${element.tagName.toLowerCase()} ${name}`;
};

const browser = await chromium.launch({ channel: "chromium" });
for (const url of urls) {
  for (const mode of ["loaded", "worker-reset"]) {
    const page = await browser.newPage({ viewport: { width: 1896, height: 988 } });
    await page.goto(url, { waitUntil: "load" });
    await page.waitForTimeout(SETTLE_MS);
    const held = await page.evaluate(describeFocus);
    if (mode === "worker-reset") await page.evaluate(reset);
    const stops = [];
    for (let i = 0; i < TABS; i += 1) {
      await page.keyboard.press("Tab");
      stops.push(await page.evaluate(describeFocus));
    }
    console.log(`${url} ${mode} | held: ${held} | ${stops.join(" ; ")}`);
    await page.close();
  }
}
await browser.close();
