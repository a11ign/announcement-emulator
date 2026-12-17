import { fileURLToPath } from "node:url";
import { test, expect, errors, type Locator } from "@playwright/test";
import { FIELD_CLICK_MS, reachField } from "../corpus/field.ts";

// A11-647: the walk's test types into the first text field of a page, and a click on a real page's field may never pass Playwright's checks. npx playwright test --config playwright.plain.config.ts --project=field
const TYPED = "123456";
const SLACK_MS = 2_000;

// served from disk by the test itself: the config reuses whatever already listens on its port, which on a host that is reading pages is another copy of the suite
test.beforeEach(async ({ page }) => {
  await page.route("**/field/blocked.html", (route) => route.fulfill({ path: fileURLToPath(new URL("../../pages/field/blocked.html", import.meta.url)) }));
  await page.goto("/field/blocked.html");
});

const BLOCKED = [
  { id: "covered", field: "a field under a fixed header", why: /intercepts pointer events/ },
  { id: "off-window", field: "a field past the window", why: /outside of the viewport/ },
  { id: "moving", field: "a field that never holds still", why: /not stable/ },
];

for (const { id, field, why } of BLOCKED) {
  test(`${field} is focused once the click's time is up, and is typed into`, async ({ page }) => {
    const target = page.locator(`#${id}`);
    const started = Date.now();

    const reach = await reachField(target);

    expect(Date.now() - started).toBeLessThan(FIELD_CLICK_MS + SLACK_MS);
    expect(reach).toEqual({ reached: "focused", clickMs: expect.any(Number), why: expect.stringMatching(why) });
    await expect(target).toBeFocused();
    await page.keyboard.type(TYPED);
    await expect(target).toHaveValue(TYPED);
  });
}

test("an ordinary field is clicked, without waiting for the click's time", async ({ page }) => {
  const target = page.locator("#ordinary");
  const started = Date.now();

  const reach = await reachField(target);

  expect(Date.now() - started).toBeLessThan(SLACK_MS);
  expect(reach).toEqual({ reached: "clicked", clickMs: expect.any(Number) });
  await expect(target).toBeFocused();
});

test("a page with no such field reaches none", async ({ page }) => {
  expect(await reachField(page.locator("#absent"))).toEqual({ reached: "none" });
});

test("a failure that is not the click's time running out is thrown", async ({ page }) => {
  // four fields answer to `input`: the click is refused at once
  await expect(reachField(page.locator("input"))).rejects.toThrow(/strict mode violation/);
});

test("a field that leaves the page while it is clicked is not waited for without end", async ({ page }) => {
  const target = page.locator("#covered");
  await page.evaluate(() => setTimeout(() => document.querySelector("#covered")!.remove(), 1_000));

  await expect(reachField(target)).rejects.toThrow(/locator\.focus: Timeout/);
});

test("a retry log that names no reason is reported by the check the click never got past", async () => {
  const log = "locator.click: Timeout 10000ms exceeded.\nCall log:\n\u001b[2m  - attempting click action\u001b[22m\n\u001b[2m    - waiting for element to be visible, enabled and stable\u001b[22m\n";
  // a page cannot be made to hold Playwright at that check without saying why, as hud.gov's chat field did: the locator stands in for it
  const stuck = { count: async () => 1, click: async () => { throw new errors.TimeoutError(log); }, focus: async () => {}, evaluate: async () => true } as unknown as Locator;

  expect(await reachField(stuck)).toEqual({ reached: "focused", clickMs: expect.any(Number), why: "waiting for element to be visible, enabled and stable" });
});

const UNFOCUSABLE = [
  { field: "a disabled field", id: "covered", make: "disabled", why: /not enabled/ },
  { field: "an inert field", id: "ordinary", make: "inert", why: /is inert|intercepts pointer events/ },
];

for (const { field, id, make, why } of UNFOCUSABLE) {
  test(`${field} is not reported as focused`, async ({ page }) => {
    const target = page.locator(`#${id}`);
    await target.evaluate((element, attribute) => element.setAttribute(attribute, ""), make);

    const reach = await reachField(target);

    expect(reach).toEqual({ reached: "unfocused", clickMs: expect.any(Number), why: expect.stringMatching(why) });
    await expect(target).not.toBeFocused();
  });
}

test("a click whose navigation outlasts the click's time is reported as made", async ({ page }) => {
  await page.route("**/slow.html", async (route) => {
    await new Promise((done) => setTimeout(done, FIELD_CLICK_MS + SLACK_MS));
    await route.fulfill({ contentType: "text/html", body: "<title>Slow</title>" });
  });
  await page.evaluate(() => document.querySelector("#ordinary")!.addEventListener("click", () => location.assign("/field/slow.html")));

  expect(await reachField(page.locator("#ordinary"))).toEqual({ reached: "clicked", clickMs: expect.any(Number) });
  await page.waitForURL("**/slow.html");
});
