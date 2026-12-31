import { expect, type Page, test } from "@playwright/test";

import { reachField, typeInto, walkField } from "../corpus/field.ts";

/**
 * A11-963: NVDA's edit-field key goes into frames, so the walk's field may be a frame's.
 * npx playwright test --config playwright.plain.config.ts --project=field a11-963
 */
const TYPED = "123456";
const FRAMED = '<iframe title="search" srcdoc="<input id=framed>"></iframe>';

/** Types as the walk does into a page of `body`, and gives how the field was reached. */
async function typeAsTheWalk(page: Page, body: string): Promise<string> {
  await page.setContent(body);
  const field = await walkField(page);
  const { reached } = await reachField(field);
  if (reached !== "none") await typeInto(field, TYPED);
  return reached;
}

const framed = (page: Page) => page.frameLocator('iframe[title="search"]').locator("#framed");

test("a frame's field before the page's own is the walk's field", async ({ page }) => {
  expect(await typeAsTheWalk(page, `${FRAMED}<input id="own">`)).toBe("focused");
  await expect(framed(page)).toHaveValue(TYPED);
  await expect(page.locator("#own")).toHaveValue("");
});

test("the page's field before a frame stays the walk's field", async ({ page }) => {
  await typeAsTheWalk(page, `<input id="own">${FRAMED}`);
  await expect(page.locator("#own")).toHaveValue(TYPED);
  await expect(framed(page)).toHaveValue("");
});

test("a frame without a field is passed over", async ({ page }) => {
  await typeAsTheWalk(page, '<iframe srcdoc="<p>no field</p>"></iframe><input id="own">');
  await expect(page.locator("#own")).toHaveValue(TYPED);
});

test("a frame hidden from the accessibility tree is passed over, and so is an unreachable field before the walk's", async ({ page }) => {
  await typeAsTheWalk(page, `<div aria-hidden="true">${FRAMED}<input></div><input id="own">`);
  await expect(page.locator("#own")).toHaveValue(TYPED);
  await expect(framed(page)).toHaveValue("");
});

test("a frame within a frame is read too", async ({ page }) => {
  await typeAsTheWalk(page, `<iframe title="outer" srcdoc="<iframe title=search srcdoc='<input id=framed>'></iframe>"></iframe><input id="own">`);
  await expect(page.frameLocator('iframe[title="outer"]').frameLocator('iframe[title="search"]').locator("#framed")).toHaveValue(TYPED);
});

test("a frame that is itself a field keeps its place among the fields", async ({ page }) => {
  await typeAsTheWalk(page, '<iframe role="textbox" aria-hidden="true"></iframe><input id="own">');
  await expect(page.locator("#own")).toHaveValue(TYPED);

  await page.setContent('<iframe role="textbox" title="editor"></iframe>');
  await expect(await walkField(page)).toHaveAttribute("title", "editor");
});

test("a frame's field stays the walk's when a field before the frame goes", async ({ page }) => {
  await page.setContent(`<input aria-hidden="true" id="gone">${FRAMED}`);
  const field = await walkField(page);
  await page.locator("#gone").evaluate((element) => element.remove());
  await expect(field).toHaveAttribute("id", "framed");
});
