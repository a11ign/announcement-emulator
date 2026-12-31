import { expect, type Page, test } from "@playwright/test";

import { reachField, typeInto, walkField } from "../corpus/field.ts";

/**
 * A11-1157: the walk types where the box typed. NVDA renders no children of a dialog or an application inside a document, so its edit-field key passes over the fields in one.
 * npx playwright test --config playwright.plain.config.ts --project=field a11-1157
 */
const TYPED = "123456";

/** Types as the walk does into the page as it stands, and gives the id of the field typed into. */
async function typedInto(page: Page): Promise<string | null> {
  const field = await walkField(page);
  await reachField(field);
  await typeInto(field, TYPED);
  return field.getAttribute("id");
}

const FIRST = '<input id="first">';

const CASES = [
  ["a field in a dialog", "next", `<div role="dialog" aria-label="Menu"><form>${FIRST}</form></div>`],
  ["a field in an alert dialog", "next", `<div role="alertdialog" aria-label="Menu">${FIRST}</div>`],
  ["a field in an application", "next", `<div role="application" aria-label="Map">${FIRST}</div>`],
  ["a field in a dialog whose role is in capitals", "next", `<div role="DIALOG" aria-label="Menu">${FIRST}</div>`],
  ["a field in an open dialog element", "next", `<dialog open>${FIRST}</dialog>`],
  ["a field in a dialog element with another role", "first", `<dialog open role="group">${FIRST}</dialog>`],
  ["a field in a combo box in a dialog", "next", `<div role="dialog"><div role="combobox">${FIRST}</div></div>`],
  ["a field in a frame in a dialog", "next", '<div role="dialog"><iframe srcdoc="<input id=framed>"></iframe></div>'],
  ["a field in a region", "first", `<div role="region" aria-label="Menu">${FIRST}</div>`],
] as const;

for (const [what, id, body] of CASES) {
  test(`${what}: the walk types into #${id}`, async ({ page }) => {
    await page.setContent(`${body}<input id="next">`);
    expect(await typedInto(page)).toBe(id);
  });
}
