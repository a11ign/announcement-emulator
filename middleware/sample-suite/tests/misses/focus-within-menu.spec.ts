import { expect, test } from "@playwright/test";
/**
 * How long the walk waits after each Tab. This walk waits its own time, shorter than the corpus walk's (TAB_PACE_MS, tests/corpus/walk.ts): this page is read in about a second, and a Tab at 100 ms is answered after the browser has done with that read, so the walk waits a little longer
 * than that and leaves the browser room to answer the questions the middleware asks of each focus. The pace is measured in results/focus-within-menu-a11-663/README.md.
 */
const PACE_MS = 150;

/**
 * A11-663: a sub-menu that the page draws only while the focus is in its item (`:focus-within`). Its four links are in the browser's tree only while one of them has the focus, so a tree read after the test has tabbed on
 * does not hold them. Tab through the page at a pace like the corpus walk's, as the `banner` project walks caselaw.nationalarchives.gov.uk, whose menu is built so.
 */
const STOPS = ["Home", "Records", "Reading judgments", "Advanced search", "Glossary", "Contact us", "About", "Back to the top"];

test("every link of a menu that is shown only while it has the focus takes the focus in turn", async ({ page }) => {
  await page.goto("/misses/focus-within-menu.html");
  await page.waitForTimeout(6000); // the page is long, and a tree of it is read by the first Tab
  for (const name of STOPS) {
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name, includeHidden: true })).toBeFocused();
    await page.waitForTimeout(PACE_MS);
  }
});
