import { expect, test as setup } from "@playwright/test";

import { pages } from "./pages.ts";
import { STATE } from "./state.ts";

// A11-583: the team's test dismisses each site's banner, as most suites do, and keeps what the browser remembers of it, so that the walk's page loads with no banner, as a returning visitor's does. It is a test of its own
// because a dismissal on the walk's own page would come after the page had loaded: the banner would be in the title, the lists and the first stops the walk's page is measured by.
setup("dismiss each page's consent banner", async ({ page }) => {
  for (const { address, button } of pages) {
    await page.goto(address, { waitUntil: "load" });
    await page.getByRole("button", { name: button, exact: true }).click();
    await expect(page.getByRole("button", { name: button, exact: true })).toBeHidden();
    await page.waitForTimeout(1000);      // the site writes its consent cookie
  }
  await page.context().storageState({ path: STATE });
});
