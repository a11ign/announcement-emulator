import { readFileSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";

import { chromium, expect, test } from "@playwright/test";

import { config } from "../../base.config.ts";
import { boxFontsConfig, FONTS_FOLDER, HOME_FOLDER } from "../corpus/box-fonts.mjs";

// A corpus page is laid out as the box laid it out (A11-971).
test.describe("the corpus project's browser", () => {
  test.skip(process.platform !== "linux", "the boxes' fonts and scrollbars are given to a Linux reading");

  async function corpusPage(environment?: Record<string, string>) {
    const launchOptions = config.projects?.find((p) => p.name === "corpus")?.use?.launchOptions;
    const browser = await chromium.launch({ ...launchOptions, ...(environment && { env: environment }) });
    return { browser, page: await browser.newPage({ viewport: { width: 1000, height: 600 } }) };
  }

  test("lays a page that scrolls out 15 px narrower than its innerWidth", async () => {
    const { browser, page } = await corpusPage();
    await page.setContent("<!doctype html><div style='height: 2000px'></div>");
    expect(await page.evaluate(() => [window.innerWidth, document.documentElement.clientWidth])).toEqual([1000, 985]);
    await browser.close();
  });

  test("draws Helvetica, Arial and sans-serif with Liberation Sans's widths", async () => {
    const environment = { ...(process.env as Record<string, string>), FONTCONFIG_FILE: await boxFontsConfig() };
    const regular = readFileSync(join(HOME_FOLDER, FONTS_FOLDER, "LiberationSans-Regular.ttf")).toString("base64");
    const { browser, page } = await corpusPage(environment);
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
