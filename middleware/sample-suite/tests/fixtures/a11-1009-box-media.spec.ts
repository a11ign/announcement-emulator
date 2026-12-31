import process from "node:process";

import { chromium, expect, type LaunchOptions, test } from "@playwright/test";

import { config } from "../../base.config.ts";

// A11-1009: the corpus project's browser answers the hover and pointer media features, and says its language, as a box's does. The pages/a11-1009/ pages it loads are the ones the box itself was asked with.
test.describe("the corpus project's browser", () => {
  test.skip(process.platform !== "linux", "what the box answers is given to a Linux reading");

  async function answers(url: string, launchOptions?: LaunchOptions) {
    const browser = await chromium.launch(launchOptions);
    const page = await browser.newPage();
    await page.goto(url);
    const lines = await page.locator("main p").allTextContents();
    const webdriver = await page.evaluate(() => navigator.webdriver);
    await browser.close();
    return { lines, webdriver };
  }
  const corpus = () => config.projects?.find((p) => p.name === "corpus")?.use?.launchOptions;

  test("answers none to hover and pointer, as the box did, and is still not said to be automated", async ({ baseURL }) => {
    expect(await answers(`${baseURL}/a11-1009/media-values.html`, corpus())).toEqual({
      lines: ["hover: none", "any-hover: none", "pointer: none", "any-pointer: none"],
      webdriver: false,
    });
  });

  test("a browser with the suite's own launch options keeps its mouse", async ({ baseURL, launchOptions }) => {
    const { lines } = await answers(`${baseURL}/a11-1009/media-values.html`, launchOptions);
    expect(lines).toEqual(["hover: hover", "any-hover: hover", "pointer: fine", "any-pointer: fine"]);
  });

  test("says en-GB, as the box did", async ({ baseURL, browser }) => {
    const { locale = "en-US" } = config.projects!.find((p) => p.name === "corpus")!.use!;
    // Playwright's own default is `en-US`, said here because a context given none takes the host's language, which may be `en-GB`
    const context = await browser.newContext({ locale: locale });
    const page = await context.newPage();
    await page.goto(`${baseURL}/a11-1009/language.html`);
    // the box's `languages` also lists `en` and `en-US` after it, which Playwright's one `locale` cannot say
    expect(await page.locator("main p").allTextContents()).toEqual(["language: en-GB", "languages: en-GB", "dates: en-GB"]);
    await context.close();
  });
});
