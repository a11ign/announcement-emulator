import { fileURLToPath } from "node:url";
import { test, expect } from "@playwright/test";
import { TEXT_FIELD, reachField, expectTyped } from "../corpus/field.ts";

// A11-770: the walk's test types into the first text field, and a page whose only editor is made of another element (a div with `contenteditable` and the `textbox` role) has none of the kinds the selector once held, so the test
// typed nowhere where the fleet's probe typed. npx playwright test --config playwright.plain.config.ts --project=field editor-field
const TYPED = "123456";

test.beforeEach(async ({ page }) => {
  await page.route("**/a11-770/editor.html", (route) => route.fulfill({ path: fileURLToPath(new URL("../../pages/a11-770/editor.html", import.meta.url)) }));
  await page.goto("/a11-770/editor.html");
});

test("an editor made of a div is the first text field, is reached and is typed into", async ({ page }) => {
  const field = page.locator(TEXT_FIELD).filter({ visible: true }).first();

  expect(await reachField(field)).toEqual({ reached: "clicked", clickMs: expect.any(Number) });
  await page.keyboard.type(TYPED);

  await expectTyped(field, TYPED);
  await expect(page.locator("#editor")).toHaveText(TYPED);
});

test("an input before the editor in the document is the first text field", async ({ page }) => {
  await page.evaluate(() => document.querySelector("h1")!.insertAdjacentHTML("afterend", '<input id="plain" type="text" aria-label="Plain">'));
  const field = page.locator(TEXT_FIELD).filter({ visible: true }).first();

  await reachField(field);
  await page.keyboard.type(TYPED);

  await expect(page.locator("#plain")).toHaveValue(TYPED);
  await expectTyped(field, TYPED);
});

test("an element that says it is not editable is not a text field", async ({ page }) => {
  await page.evaluate(() => { document.querySelector("#editor")!.setAttribute("contenteditable", "false"); document.querySelector("#editor")!.removeAttribute("role"); });

  expect(await page.locator(TEXT_FIELD).count()).toBe(0);
});

for (const attribute of ["aria-readonly", "aria-disabled"]) {
  test(`a textbox that is ${attribute} is not a text field, and an input after it is`, async ({ page }) => {
    await page.evaluate((name) => { document.querySelector("#editor")!.setAttribute(name, "true"); document.querySelector("#editor")!.removeAttribute("contenteditable"); document.body.insertAdjacentHTML("beforeend", '<input id="after" type="text" aria-label="After">'); }, attribute);

    await expect(page.locator(TEXT_FIELD).filter({ visible: true }).first()).toHaveAttribute("id", "after");
  });
}
