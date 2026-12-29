import { fileURLToPath } from "node:url";
import { test, expect } from "@playwright/test";
import { FIELD_WAIT_MS, reachField } from "../corpus/field.ts";

// A11-647: the walk's test types into the first text field of a page, and a real page's field may lie where no pointer reaches it. It is focused, never clicked (A11-1113). npx playwright test --config playwright.plain.config.ts --project=field
const TYPED = "123456";
const SLACK_MS = 2_000;

// served from disk by the test itself: the config reuses whatever already listens on its port, which on a host that is reading pages is another copy of the suite
test.beforeEach(async ({ page }) => {
  await page.route("**/field/blocked.html", (route) => route.fulfill({ path: fileURLToPath(new URL("../../pages/field/blocked.html", import.meta.url)) }));
  await page.goto("/field/blocked.html");
});

const BLOCKED = [
  { id: "covered", field: "a field under a fixed header" },
  { id: "off-window", field: "a field past the window" },
  { id: "moving", field: "a field that never holds still" },
  { id: "ordinary", field: "an ordinary field" },
];

for (const { id, field } of BLOCKED) {
  test(`${field} is focused at once, and is typed into`, async ({ page }) => {
    const target = page.locator(`#${id}`);
    const started = Date.now();

    const reach = await reachField(target);

    expect(Date.now() - started).toBeLessThan(SLACK_MS);
    expect(reach).toEqual({ reached: "focused" });
    await expect(target).toBeFocused();
    await page.keyboard.type(TYPED);
    await expect(target).toHaveValue(TYPED);
  });
}

test("a page with no such field reaches none", async ({ page }) => {
  expect(await reachField(page.locator("#absent"))).toEqual({ reached: "none" });
});

test("a locator that several fields answer to is refused", async ({ page }) => {
  await expect(reachField(page.locator("input"))).rejects.toThrow(/strict mode violation/);
});

for (const { field, id, make } of [{ field: "a disabled field", id: "covered", make: "disabled" }, { field: "an inert field", id: "ordinary", make: "inert" }]) {
  test(`${field} is not reported as focused`, async ({ page }) => {
    const target = page.locator(`#${id}`);
    await target.evaluate((element, attribute) => element.setAttribute(attribute, ""), make);

    expect(await reachField(target)).toEqual({ reached: "unfocused" });

    await expect(target).not.toBeFocused();
  });
}
