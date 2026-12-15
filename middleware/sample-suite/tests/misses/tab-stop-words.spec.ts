import { test, expect } from "@playwright/test";

// A11-607: the words of a Tab stop. A native <select> has no "N of M", a field named by its placeholder says it once, and a link is "same page" by the address of the page it is on,
// also when the same worker read other pages before it: the earlier pages here are what made NVDA+Tab judge a link by an address that was no longer the page's.
test("the stops of a page read after others say what NVDA says", async ({ page }) => {
  for (const earlier of ["/index.html", "/misses/same-page-route.html", "/misses/same-page.html"]) {
    await page.goto(earlier);
    await page.keyboard.press("Tab");
    await page.waitForTimeout(500);
  }
  await page.goto("/misses/tab-stop-words.html");
  for (const stop of [
    page.getByRole("link", { name: "Skip to content" }),
    page.getByRole("combobox", { name: "Show per page" }),
    page.getByRole("combobox", { name: "Product Type" }),
    page.getByRole("searchbox", { name: "Search Departments" }),
    page.getByRole("textbox", { name: "Enter your email address" }),
    page.getByRole("link", { name: "Contact Us" }),
  ]) {
    await page.keyboard.press("Tab");
    await expect(stop).toBeFocused();
  }
});
