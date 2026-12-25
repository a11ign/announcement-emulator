import { readFileSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";
import { chromium, test, expect, type Page } from "@playwright/test";
import { config } from "../../base.config.ts";
import { boxFontsConfig, FONTS_FOLDER, HOME_FOLDER } from "../corpus/box-fonts.mjs";
import { scrollThrough } from "../corpus/settle.ts";
import { loadAgainAsTheBoxDid } from "../corpus/walk-start.ts";

// The corpus walk reads a page in the state the box read it in (A11-971).
const results = (page: Page) => page.getByRole("link", { name: /^Result \d+$/ });

for (const [walkStart, held] of [[{ reloaded: true, scrollY: 0 }, 10], [{ reloaded: false, scrollY: 0 }, 20], [undefined, 20]] as const) {
  test(`a page that loads more on a scroll holds ${held} results for the walk where walkStart is ${JSON.stringify(walkStart)}`, async ({ page }) => {
    await page.goto("/a11-971/load-more.html");
    await scrollThrough(page);
    await expect(results(page)).toHaveCount(20);
    const walked = await loadAgainAsTheBoxDid(page, "/a11-971/load-more.html", walkStart);
    await expect(results(walked)).toHaveCount(held);
    expect(await walked.evaluate(() => window.scrollY)).toBe(0);
  });
}

test("the second load waits for a page that is drawn again, as the first does", async ({ page }) => {
  const address = "/a11-971/draws-again-late.html";
  const walked = await loadAgainAsTheBoxDid(page, address, { reloaded: true, scrollY: 0 });
  await expect(walked.getByRole("link")).toHaveCount(20, { timeout: 1 });
});

test.describe("the corpus project's browser", () => {
  test.skip(process.platform !== "linux", "the boxes' fonts and scrollbars are given to a Linux reading");

  async function corpusPage(env?: Record<string, string>) {
    const launchOptions = config.projects?.find((p) => p.name === "corpus")?.use?.launchOptions;
    const browser = await chromium.launch({ ...launchOptions, ...(env ? { env } : {}) });
    return { browser, page: await browser.newPage({ viewport: { width: 1000, height: 600 } }) };
  }

  test("lays a page that scrolls out 15 px narrower than its innerWidth", async () => {
    const { browser, page } = await corpusPage();
    await page.setContent("<!doctype html><div style='height: 2000px'></div>");
    expect(await page.evaluate(() => [window.innerWidth, document.documentElement.clientWidth])).toEqual([1000, 985]);
    await browser.close();
  });

  test("draws Helvetica, Arial and sans-serif with Liberation Sans's widths", async () => {
    const env = { ...(process.env as Record<string, string>), FONTCONFIG_FILE: await boxFontsConfig() };
    const regular = readFileSync(join(HOME_FOLDER, FONTS_FOLDER, "LiberationSans-Regular.ttf")).toString("base64");
    const { browser, page } = await corpusPage(env);
    const text = "Electrical Engineering and Computer Science";
    const spans = ["TheFile", "&apos;Liberation Sans&apos;", "Helvetica", "Arial", "sans-serif"].map((family) => `<span style="font: 16px ${family}; white-space: nowrap">${text}</span><br>`);
    await page.setContent(`<!doctype html><style>@font-face { font-family: TheFile; src: url(data:font/ttf;base64,${regular}); }</style>${spans.join("")}`);
    await page.evaluate(() => document.fonts.ready);
    const [file, installed, ...asked] = await page.locator("span").evaluateAll((all) => all.map((span) => span.getBoundingClientRect().width));
    expect(Math.abs(installed! - file!) / file!).toBeLessThan(0.01);      // the family by its name is the downloaded file: DejaVu Sans is over 10% wider
    expect(asked).toEqual([installed, installed, installed]);
    await browser.close();
  });
});
