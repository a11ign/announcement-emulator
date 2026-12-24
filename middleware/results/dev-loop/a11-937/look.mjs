// A11-937: opens served pages with the corpus project's identity and a box's window, so the report script posts what this browser has, for 16 s. No screen reader.
//   node look.mjs <url> ...      (run from sample-suite, whose node_modules hold Playwright)
import { createRequire } from "node:module";
const { chromium } = createRequire(`${process.cwd()}/package.json`)("@playwright/test");
const agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0";
const browser = await chromium.launch({ args: ["--disable-blink-features=AutomationControlled"] });
for (const url of process.argv.slice(2)) {
  const context = await browser.newContext({ viewport: { width: 1896, height: 941 }, userAgent: agent });
  const page = await context.newPage();
  await page.goto(url, { waitUntil: "load", timeout: 60_000 }).catch((error) => console.log(url, String(error).split("\n")[0]));
  await page.waitForTimeout(16_000);
  console.log(url, "seen");
  await context.close();
}
await browser.close();
