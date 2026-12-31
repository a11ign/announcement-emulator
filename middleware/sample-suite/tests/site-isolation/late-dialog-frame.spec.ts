import { expect, test } from "@playwright/test";

import { walkPast } from "../misses/late-dialog-walk.ts";

// A11-742 step 3: the project runs the browser with site isolation, so the frame of another site is a target of its own, as allbirds' is. In the headless shell's default it shares the page's process, and the page's tree holds it.
test("a full-viewport frame from another site takes the focus after the third Tab", async ({ page }) => {
  await walkPast(page, "/late-dialog/frame-overlay.html", () => page.locator("iframe#overlay").waitFor({ timeout: 5000 }), 4);
  expect(await page.evaluate(() => document.activeElement?.id)).toBe("overlay");
  expect(page.frames().length).toBe(2);
  expect(await page.evaluate(() => document.querySelector<HTMLIFrameElement>("iframe#overlay")!.contentDocument)).toBeNull();      // another site's document: the page cannot read it, so what the middleware says of it is the frame's
});
