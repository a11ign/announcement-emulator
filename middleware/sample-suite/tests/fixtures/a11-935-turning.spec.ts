import { expect, type Page, test } from "@playwright/test";

import { waitForTurning, watchTimers } from "../corpus/turning.ts";
import type { AfterEachWaitThen, Evaluate, WithTurns } from "./a11-935-turning.types.ts";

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
  await page.waitForFunction(() => (globalThis as unknown as WithTurns).turns() > 0);
  const { capped } = await waitForTurning(page);
  expect(await page.evaluate(() => (globalThis as unknown as WithTurns).turns())).toBe(4);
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

/** A page that loads itself again can meet every look with another document that shows the same thing (A11-1063). The loads are placed between the looks, so that no run depends on how fast the host is. */
function afterEachWait(page: Page, then: AfterEachWaitThen): void {
  const wait = page.waitForTimeout.bind(page);      // how `waitForTurning` waits between two looks
  let waits = 0;
  page.waitForTimeout = async (ms) => {
    await wait(ms);
    await then(waits += 1);
  };
}

test("a page that is another document at every look is not at rest", async ({ page }) => {
  await open(page, "idle");
  afterEachWait(page, () => page.reload());
  expect((await waitForTurning(page, { capMs: 4000 })).capped).toBe(true);
});

test("a page that loads itself again once is at rest twice its period into the new document", async ({ page }) => {
  await open(page, "idle");
  afterEachWait(page, async (waits) => { if (waits === 1) await page.reload(); });
  expect((await waitForTurning(page)).capped).toBe(false);
  expect(await page.evaluate(() => performance.now())).toBeGreaterThanOrEqual(2000);
});

test("a new address in the same document is not a new document", async ({ page }) => {
  await open(page, "idle");
  afterEachWait(page, (waits) => page.evaluate((turn) => history.pushState(null, "", `?idle&turn=${turn}`), waits));
  expect((await waitForTurning(page, { capMs: 8000 })).capped).toBe(false);
});

test("a look that met no document is not one that met the same thing", async ({ page }) => {
  await open(page, "idle");
  const evaluate = page.evaluate.bind(page) as Evaluate;
  let looks = 0;
  page.evaluate = (async (...passed: unknown[]) => {
    if ((looks += 1) > 1) throw new Error("Execution context was destroyed, most likely because of a navigation");
    return evaluate(...passed);
  }) as Page["evaluate"];
  expect((await waitForTurning(page, { capMs: 4000 })).capped).toBe(true);
});
