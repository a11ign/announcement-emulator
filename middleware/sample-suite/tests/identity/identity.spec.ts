import { test, expect } from "@playwright/test";

test("the user agent is Edge's and navigator.webdriver is false", async ({ page }) => {
  await page.goto("/index.html");
  const told = await page.evaluate(() => ({ userAgent: navigator.userAgent, webdriver: navigator.webdriver }));
  expect(told).toEqual({ userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0", webdriver: false });
});
