import { join } from "node:path";
import process from "node:process";

import { type Browser, expect, type Page, test } from "@playwright/test";

import { boxesLaunch } from "../../base.config.ts";
import { FONTS_FOLDER, HOME_FOLDER } from "../corpus/box-fonts.mjs";

/** A11-1283 (18149): where a Linux browser hints, a letter is a whole number of pixels, and a line of a field breaks later than on a box. */
const HINTING_OFF = "--font-render-hinting=none";
const PAGE = "/a11-1283/letter-widths.html";

/** The launch as `base.config.ts` makes it in a process where CORPUS_PAGES is `pages`. */
function launchWith(pages: string | undefined) {
  const before = process.env.CORPUS_PAGES;
  try {
    setCorpusPages(pages);
    return boxesLaunch([]);
  } finally {
    setCorpusPages(before);
  }
}

function setCorpusPages(pages: string | undefined): void {
  if (pages === undefined) delete process.env.CORPUS_PAGES;
  else process.env.CORPUS_PAGES = pages;
}

/** The first line of the field on `page` as drawn: what is before the caret after End. */
async function firstLine(page: Page): Promise<string> {
  await page.getByRole("textbox").focus();
  await page.keyboard.press("Control+Home");
  await page.keyboard.press("End");
  return page.getByRole("textbox").evaluate((field: HTMLTextAreaElement) => field.value.slice(0, field.selectionEnd).trimEnd());
}

test.describe("letters in a corpus reading's browser", () => {
  test.beforeEach(() => { test.info().skip(process.platform !== "linux", "a macOS reading is made as it was"); });
  let browser: Browser;
  let page: Page;
  test.beforeAll(async ({ playwright }) => {
    if (process.platform !== "linux") return;
    browser = await playwright.chromium.launch(launchWith("pages.json"));
    page = await browser.newPage();
    await page.route("**/a11-1283/font.ttf", (route) => route.fulfill({ path: join(HOME_FOLDER, FONTS_FOLDER, "LiberationMono-Regular.ttf") }));
    await page.goto(new URL(PAGE, test.info().project.use.baseURL).href);
    await page.evaluate(() => document.fonts.ready);
  });
  test.afterAll(async () => { await browser?.close(); });

  test("are as wide as on a box, a fraction of a pixel each", async () => {
    const width = await page.evaluate(() => {
      const text = document.body.appendChild(document.createElement("span"));
      text.style.cssText = "font: 14px Own; white-space: nowrap";
      text.textContent = "m".repeat(100);
      const measured = text.getBoundingClientRect().width;
      text.remove();
      return measured;
    });
    expect(width).toBeCloseTo(840, 0);
  });

  test("break a field's line where a box breaks it", async () => {
    await page.evaluate(() => document.fonts.load("14px Own"));
    expect(await firstLine(page)).toBe("Drop your files here, or add more strings to");
  });
});

test("a team's own test keeps its browser's hinting", () => {
  expect(launchWith(undefined).args).not.toContain(HINTING_OFF);
});
