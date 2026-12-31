import { test, expect, type Page } from "@playwright/test";
import { holdKeysFromThePage, startAtDocumentStart } from "../corpus/start.ts";
import { scrollToWalkStart, SETTLE_MS } from "../corpus/walk-start.ts";
import { asCaptured } from "../corpus/as-captured.ts";
import { scrollThrough } from "../corpus/settle.ts";
import { openPage } from "../corpus/open.ts";
import { TAB_PACE_MS } from "../corpus/walk.ts";
import { placeAfterProbes } from "../../../agreement/earlier_probes.mjs";

// The corpus walk starts where the box's two Tab probes left the page, not where its sweeps did (A11-1173, agreement/earlier_probes.mjs).
const suite = { holdKeysFromThePage, startAtDocumentStart, scrollToWalkStart, asCaptured, scrollThrough, openPage, SETTLE_MS, TAB_PACE_MS };
const PROBES = [8, 8];
test.beforeEach(({ context }) => holdKeysFromThePage(context));

/** Where the walk's first Tab lands from `scrollY`: its text, whether it is inside the window, and where the window then is. */
async function firstStop(page: Page, address: string, scrollY: number) {
  await page.goto(address);
  await scrollToWalkStart(page, { scrollY });
  await startAtDocumentStart(page);
  await page.keyboard.press("Tab");
  await page.waitForTimeout(TAB_PACE_MS);
  return page.evaluate(() => {
    const { top, bottom } = document.activeElement!.getBoundingClientRect();
    return { text: document.activeElement!.textContent, inWindow: bottom > 0 && top < innerHeight };
  });
}

async function measured(page: Page, address: string, sweptTo: number, earlierTabs = PROBES): Promise<number> {
  await page.goto(address);
  return placeAfterProbes(page, { sweptTo, earlierTabs }, suite);
}

const TOP = "/a11-1173/top-header.html";

test("a header at the top of a long page: the probes bring the start back to the top, and its links are inside the window", async ({ page }) => {
  expect(await firstStop(page, TOP, 5000)).toEqual({ text: "Home", inWindow: false });
  const start = await measured(page, TOP, 5000);
  expect(start).toBeLessThan(100);
  expect(await firstStop(page, TOP, start)).toEqual({ text: "Home", inWindow: true });
});

test("a header fixed to the window: the probes leave the page where the sweeps ended", async ({ page }) => {
  const address = "/a11-1173/fixed-header.html";
  expect(await measured(page, address, 5000)).toBe(5000);
  for (const scrollY of [5000, 5000]) expect(await firstStop(page, address, scrollY)).toEqual({ text: "Fixed 1", inWindow: true });
});

test("a page whose eighth Tab lands well down: the start follows that stop", async ({ page }) => {
  const address = "/a11-1173/spaced-links.html";
  const [swept, start] = [8000, await measured(page, address, 8000)];
  const inWindow = (text: string) => page.getByRole("link", { name: text, exact: true }).evaluate((link) => { const { top, bottom } = link.getBoundingClientRect(); return bottom > 0 && top < innerHeight; });
  expect(await inWindow("Link 8")).toBe(true);
  expect(start).toBeGreaterThan(2000);
  expect(start).toBeLessThan(swept);
  // one Tab fewer in the only probe leaves it at an earlier stop
  expect(await measured(page, address, swept, [3])).toBeLessThan(start);
});

test("a page whose top scrolls away: the start is brought back to it after the last probe", async ({ page }) => {
  expect(await measured(page, "/a11-1173/spaced-from-top.html", 8000)).toBeLessThan(100);
});

test("a page with fewer than eight stops: the Tabs go round, and the start is among its stops", async ({ page }) => {
  const address = "/a11-1173/few-stops.html";
  const start = await measured(page, address, 7000);
  expect(start).toBeGreaterThan(1000);
  expect(start).toBeLessThan(2500);
  expect(await firstStop(page, address, start)).toEqual({ text: "Link 1", inWindow: true });
});
