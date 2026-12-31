import { fileURLToPath } from "node:url";

import { expect, type Page, test } from "@playwright/test";

import { reachField, typeInto, walkField } from "../corpus/field.ts";

/**
 * A11-1070: a key whose `keydown` or `keypress` the page cancels enters no text, whoever presses it, so the walk's test does not expect it in the field.
 * npx playwright test --config playwright.plain.config.ts --project=field a11-1070
 */
const TYPED = "123456";

test.beforeEach(async ({ page }) => {
  await page.route("**/a11-1070/*.html", (route) => route.fulfill({ path: fileURLToPath(new URL(`../../pages${new URL(route.request().url()).pathname}`, import.meta.url)) }));
});

/** The walk's last step, as corpus.spec.ts takes it. */
async function typeAsTheWalk(page: Page, name: string, typed = TYPED): Promise<string> {
  await page.goto(`/a11-1070/${name}.html`);
  const field = await walkField(page);
  const { reached } = await reachField(field);
  await typeInto(field, typed);
  return reached;
}

test("keys a modal dialog refuses outside it are not expected in a field reached by focus", async ({ page }) => {
  expect(await typeAsTheWalk(page, "modal")).toBe("focused");
  await expect(page.locator("#field")).toHaveValue("");
});

test("keys cancelled at keypress alone are not expected", async ({ page }) => {
  await typeAsTheWalk(page, "keypress");
  await expect(page.locator("#field")).toHaveValue("");
});

test("the keys that are not cancelled are still expected, in order", async ({ page }) => {
  await typeAsTheWalk(page, "some");
  await expect(page.locator("#field")).toHaveValue("1356");
});

test("a key with no key of its own to press does not move the place of the others", async ({ page }) => {
  await typeAsTheWalk(page, "some", "1é234");      // é is inserted with no keydown
  await expect(page.locator("#field")).toHaveValue("1é3");
});

test("a mask that cancels the key and writes the character itself passes as before", async ({ page }) => {
  await typeAsTheWalk(page, "mask");
  await expect(page.locator("#field")).toHaveValue(TYPED);
});

test("a field in a frame is read by the frame's own events", async ({ page }) => {
  await typeAsTheWalk(page, "framed");
  await expect(page.frameLocator("iframe").locator("#field")).toHaveValue("");
});

test("a field that loses its text with no key cancelled still fails", async ({ page }) => {
  await expect(typeAsTheWalk(page, "loses")).rejects.toThrow(/toHaveValue/);
});

test("a cancelled Enter is the new line's, not the character's before it", async ({ page }) => {
  await typeAsTheWalk(page, "enter", "12\n3");
  await expect(page.locator("#field")).toHaveValue("123");
});

test("a page that stops answering once it is typed into fails, and is not waited for without end", async ({ page }) => {
  await expect(typeAsTheWalk(page, "hangs")).rejects.toThrow(/locator\.evaluate: Timeout/);
});
