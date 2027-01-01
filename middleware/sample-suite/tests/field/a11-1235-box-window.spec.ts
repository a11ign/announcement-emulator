import process from "node:process";

import { type Browser, type BrowserContext, expect, type Page, test } from "@playwright/test";

import { asCaptured, resizeAsTheBoxDid } from "../corpus/as-captured.ts";
import type { WindowSize } from "../corpus/as-captured.types.ts";
import { drawnPage } from "../corpus/clock/drawn-page.ts";
import { DRAWN_BY_THE_WALK, gotoHeld, letGo } from "../corpus/clock/page-clock.ts";
import type { Heard } from "./a11-1235-box-window.types.ts";

/**
 * A11-1235: a box opens a page in one window and reads it in another, and the walk does the same. The made page (pages/a11-1235/window.html) has a button 960 px down, inside 988 px and outside 948 px, and a row of
 * two 952 px halves, which wraps at 1896 px and not at 1912 px. Each case is run with the page's time going on by itself, and with the walk holding it.
 * It is a spec of the `field` project, which runs with no Foresay: a held clock looks for Foresay's clock where Foresay is attached, and only an agreement run serves one.
 */
const PAGE = "/a11-1235/window.html";
const heard = (page: Page) => page.evaluate(() => (globalThis as unknown as Heard).heard);
const size = (page: Page) => page.evaluate(() => [window.innerWidth, window.innerHeight]);
const layout = (page: Page) => page.evaluate(() => ({
  isWrapped: (document.getElementById("second") as HTMLElement).offsetTop > 0,
  isButtonOnScreen: (document.getElementById("low") as HTMLElement).getBoundingClientRect().top < window.innerHeight,
}));

const { warn } = console;

for (const isHeld of [false, true]) {
  test.describe(isHeld ? "with the page's clock held" : "with the page's time going on", () => {
    test.beforeEach(() => { test.info().skip(isHeld && process.platform !== "linux", "Chromium lets nobody else draw its frames on macOS"); });
    let browser: Browser;
    let context: BrowserContext | undefined;
    test.beforeAll(async ({ playwright }) => { browser = await playwright.chromium.launch({ args: isHeld ? DRAWN_BY_THE_WALK : [] }); });
    test.afterAll(async () => { await browser.close(); });
    test.afterEach(async () => {
      console.warn = warn;
      if (!context) return;
      await letGo(context);
      await context.close();
      context = undefined;
    });

    async function openIn(opened: WindowSize | null): Promise<Page> {
      context = await browser.newContext({ viewport: opened });
      const page = await (isHeld ? drawnPage(context) : context.newPage());
      const address = new URL(PAGE, test.info().project.use.baseURL).href;
      await (isHeld ? gotoHeld(page, address) : page.goto(address));
      return page;
    }

    for (const [opened, read] of [[[1896, 988], [1912, 948]], [[1904, 1041], [1920, 1009]]] as const) {
      test(`a page opened at ${opened.join("x")} has heard one resize, at ${read.join("x")}, when the walk goes on`, async () => {
        const page = await openIn({ width: opened[0], height: opened[1] });
        const said: string[] = [];
        console.warn = (line: string) => { said.push(line); };
        await resizeAsTheBoxDid(page);
        expect(said).toEqual([]);
        expect(await heard(page)).toEqual([read.join("x")]);
        expect(await size(page)).toEqual(read);
      });
    }

    test("the page is laid out as the box read it", async () => {
      const page = await openIn({ width: 1896, height: 988 });
      expect(await layout(page)).toEqual({ isWrapped: true, isButtonOnScreen: true });
      await asCaptured(page);
      expect(await layout(page)).toEqual({ isWrapped: false, isButtonOnScreen: false });
    });

    for (const [width, height] of [[1912, 948], [1920, 1009], [1008, 729]] as const) {
      test(`a window of ${width}x${height} keeps its size and the page is told one resize`, async () => {
        const page = await openIn({ width, height });
        await asCaptured(page);
        expect(await size(page)).toEqual([width, height]);
        await expect.poll(() => heard(page)).toEqual([`${width}x${height}`]);
      });
    }

    test("a page with no window size of its own is told one resize", async () => {
      const page = await openIn(null);
      await asCaptured(page);
      await expect.poll(() => heard(page)).toEqual([expect.any(String)]);
    });

    test("a second load is in the window the box read in", async () => {
      const page = await openIn({ width: 1896, height: 988 });
      await asCaptured(page);
      await (isHeld ? gotoHeld(page, page.url()) : page.reload());
      expect(await size(page)).toEqual([1912, 948]);
    });

    test("a page that draws no frame is waited for only to the limit, which is said", async () => {
      const page = await openIn({ width: 1896, height: 988 });
      await page.evaluate(() => { globalThis.requestAnimationFrame = () => 0; });
      const said: string[] = [];
      console.warn = (line: string) => { said.push(line); };
      await resizeAsTheBoxDid(page, { capMs: 200 });
      expect(said).toEqual([expect.stringContaining("drew no frame in 200 ms")]);
    });

    test("a page that goes elsewhere on resize does not end the walk", async () => {
      const page = await openIn({ width: 1896, height: 988 });
      await page.evaluate(() => { addEventListener("resize", () => { location.search = "?again"; }); });
      await asCaptured(page);
      await expect.poll(() => page.url()).toContain("?again");
    });
  });
}
