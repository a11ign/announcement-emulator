import { test, expect } from "@playwright/test";
import { pages } from "./pages.ts";

// A11-583: the keyboard walk of ../corpus/corpus.spec.ts on a page whose banner the team's test has already dismissed (./dismiss.setup.ts), so that the passive browser and the fleet's hold the banner in the same state.
// The steps are a copy: ../corpus is frozen for round one of the agreement (agreement/make_freeze.py) and a spec cannot be imported. Change them only together.
const MAX_STOPS = 150;
const CYCLE = 3;
const TYPED = "123456";
const TEXT_FIELD = 'input:not([type]), input[type="text"], input[type="search"], input[type="email"], input[type="url"], input[type="tel"], input[type="number"], textarea';

const cycled = (stops: string[]) => stops.length >= CYCLE * 2 && stops.slice(-CYCLE).every((stop, i) => stop === stops[i]);

for (const { address, button } of pages) {
  test(`keyboard walk of ${address}`, async ({ page }, testInfo) => {
    await page.goto(address, { waitUntil: "load" });
    await page.waitForTimeout(2500);
    await expect(page.getByRole("button", { name: button, exact: true })).toBeHidden();
    // what agreement/measure.py reads the passive side's banner state from, when the tree has no banner left to tell of; said only once the banner is seen to be gone
    await testInfo.attach("banner-dismissed.json", { body: JSON.stringify({ button }), contentType: "application/json" });
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());

    const stops: string[] = [];
    for (let i = 0; i < MAX_STOPS && !cycled(stops); i += 1) {
      await page.keyboard.press("Tab");
      stops.push(await page.evaluate(() => { const el = document.activeElement; return el && el !== document.body ? `${el.tagName}#${el.id}:${(el.textContent ?? "").trim().slice(0, 30)}` : ""; }));
    }
    expect(stops.filter(Boolean).length).toBeGreaterThan(0);

    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");

    const field = page.locator(TEXT_FIELD).filter({ visible: true }).first();
    if (await field.count()) {
      await field.click();
      await page.keyboard.type(TYPED);
      await expect(field).toHaveValue(new RegExp(TYPED));
    }
  });
}
