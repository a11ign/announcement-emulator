import { test, expect, type Page } from "@playwright/test";
import { waitForTurning, watchTimers } from "../corpus/turning.ts";

// The wait for a page that turns (A11-935): the walk reads it where it rests, and a page with no repeating timer is not waited for.
test.beforeEach(({ context }) => watchTimers(context));

async function open(page: Page, how: string): Promise<void> {
  await page.goto(`/a11-935/turning.html?${how}`);
}

test("a slider that stops is waited for until it has", async ({ page }) => {
  await open(page, "interval");
  const { capped } = await waitForTurning(page);
  await expect(page.locator("#slide")).toHaveText("Slide 4", { timeout: 1 });
  expect(capped).toBe(false);
});

test("a chain of timeouts is a repeating timer from its first turn", async ({ page }) => {
  await open(page, "chain");
  await page.waitForFunction(() => (window as unknown as { turns: () => number }).turns() > 0);
  const { capped } = await waitForTurning(page);
  expect(await page.evaluate(() => (window as unknown as { turns: () => number }).turns())).toBe(4);
  expect(capped).toBe(false);
});

test("a slider that never stops is waited for to the cap after its load", async ({ page }) => {
  await open(page, "endless");
  const { capped, waitedMs } = await waitForTurning(page, { capMs: 3000 });
  expect(capped).toBe(true);
  expect(waitedMs).toBeGreaterThan(1500);
  expect(waitedMs).toBeLessThan(10_000);
});

test("a page that loads itself again is waited for no longer than the cap", async ({ page }) => {
  await open(page, "reloading");
  const { capped, waitedMs } = await waitForTurning(page, { capMs: 4000 });
  expect(capped).toBe(true);
  expect(waitedMs).toBeLessThan(10_000);
});

// What a look meets just after a page has loaded itself again: the new document, still being parsed, with the script that sets its timer not yet run. That is not a page with no timer.
test("a document still being parsed is not taken for one with no repeating timer", async ({ page }) => {
  await open(page, "none");
  await page.evaluate(() => {
    document.open();
    document.write("<p id='late'>Slide 1</p>");
    setTimeout(() => {
      document.write("<script>let lateTurns = 1; setInterval(() => { document.getElementById('late').textContent = 'Slide ' + (lateTurns += 1); }, 1000);</script>");
      document.close();
    }, 500);
  });
  expect((await waitForTurning(page, { capMs: 4000 })).capped).toBe(true);
});

test("a timer that changes nothing is waited for twice its period", async ({ page }) => {
  await open(page, "idle");
  const { capped, waitedMs } = await waitForTurning(page);
  expect(capped).toBe(false);
  expect(waitedMs).toBeGreaterThanOrEqual(2000);
  expect(waitedMs).toBeLessThan(10_000);
});

for (const how of ["none", "once"]) {
  test(`a page with no repeating timer (${how}) is not waited for`, async ({ page }) => {
    await open(page, how);
    expect((await waitForTurning(page)).waitedMs).toBeLessThan(1000);
  });
}

test("the page's timers read as the browser's own", async ({ page }) => {
  await open(page, "none");
  expect(await page.evaluate(() => [String(setTimeout), String(setInterval)].every((text) => text.includes("[native code]")))).toBe(true);
});
