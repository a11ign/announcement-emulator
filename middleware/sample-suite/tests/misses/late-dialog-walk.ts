import type { Page } from "@playwright/test";

import type { WalkPastOpens } from "./late-dialog-walk.types.ts";

/**
 * A11-742: a page's own dialog that opens AFTER load, partway through a Tab walk. Each page opens it 1.5 s after load. The walk is paced as the corpus walk is (screenreader-worker's A11-743 test does the same): three
 * presses, then wait (bounded at 5 s) for the dialog, then press on, so the dialog opens at step 3 whatever the machine's speed. The assertions are of the page; what the middleware reports of it is held by check-report.mjs.
 */
export async function walkPast(page: Page, url: string, opens: WalkPastOpens, after = 3) {
  await page.goto(url);
  for (let i = 0; i < 3; i++) { await page.keyboard.press("Tab"); await page.waitForTimeout(100); }
  await opens();
  for (let i = 0; i < after; i++) { await page.keyboard.press("Tab"); await page.waitForTimeout(150); }
  await page.waitForTimeout(300);
}
