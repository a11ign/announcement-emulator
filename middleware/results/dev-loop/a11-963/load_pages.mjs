// A11-963: loads each address once in a plain Chromium, scrolling to the end, so that the server logs what the page and its frames ask for. No name but 127.0.0.1 resolves: nothing reaches the live web.
//   node load_pages.mjs <urls.json> <jobs>      prints {"failed": [the addresses that did not load]}
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

const { chromium } = createRequire(new URL("../../../package.json", import.meta.url))("@playwright/test");
const SETTLE_MS = 4_000;
const urls = JSON.parse(readFileSync(process.argv[2], "utf8"));
const browser = await chromium.launch({ args: ["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"] });
const failed = [];

async function load(url) {
  const context = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  try {
    const page = await context.newPage();
    page.on("dialog", (dialog) => dialog.dismiss().catch(() => {}));
    await page.goto(url, { waitUntil: "load", timeout: 45_000 });
    await page.waitForTimeout(SETTLE_MS);
    // by the mouse, so that no script of the page decides how far the scroll goes
    for (let step = 0; step < 60; step++) {
      await page.mouse.wheel(0, 900);
      await page.waitForTimeout(100);
    }
    await page.waitForTimeout(SETTLE_MS);
  } catch {
    failed.push(url);
  } finally {
    await context.close();
  }
}

const waiting = [...urls];
await Promise.all(Array.from({ length: Number(process.argv[3]) }, async () => {
  while (waiting.length) await load(waiting.shift());
}));
await browser.close();
console.log(JSON.stringify({ failed }));
