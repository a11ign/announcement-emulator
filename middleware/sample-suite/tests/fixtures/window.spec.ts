import { test, expect } from "@playwright/test";
import { config } from "../../base.config.ts";

// The window a corpus page with no recorded size is read at (A11-764): every record of the fleet at 1920x1080 says innerWidth 1904 x innerHeight 1041, so that is what the walk's page is laid out in.
test("the corpus project's default window is the fleet's innerWidth 1904 x innerHeight 1041", async ({ page }) => {
  const corpus = config.projects?.find((p) => p.name === "corpus");
  expect(corpus?.use?.viewport).toEqual({ width: 1904, height: 1041 });

  await page.setViewportSize(corpus!.use!.viewport!);
  expect(await page.evaluate(() => [window.innerWidth, window.innerHeight])).toEqual([1904, 1041]);
});
