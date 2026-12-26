import { test, expect, type Page } from "@playwright/test";
import { reachField, typeInto, walkField } from "../corpus/field.ts";

// A11-1009: the walk types where the box typed. NVDA renders no children of a combo box but a first one that is a focusable text box, so its edit-field key cannot land on the others.
// npx playwright test --config playwright.plain.config.ts --project=field a11-1009
const TYPED = "123456";

/** Types as the walk does into the page as it stands, and gives the id of the field typed into. */
async function typedInto(page: Page): Promise<string | null> {
  const field = await walkField(page);
  await reachField(field);
  await typeInto(field, TYPED);
  return field.getAttribute("id");
}

const PAGES = [
  ["combo-in-combo", "next", "a combo box in a combo box is passed over"],
  ["lone-combo", "first", "a combo box with no combo box around it is typed into"],
  ["text-first-child", "first", "a plain text box that is the first child of a combo box is typed into"],
  ["text-not-first-child", "next", "a plain text box that is not the first child of a combo box is passed over"],
] as const;

for (const [name, id, title] of PAGES) {
  test(title, async ({ page }) => {
    await page.goto(`/a11-1009/${name}.html`);
    expect(await typedInto(page)).toBe(id);
  });
}

/** A combo box of `inside`, with a plain field after it. */
const comboOf = (inside: string) => `<div role="combobox" aria-label="City">${inside}</div><input id="next">`;
const BOX = '<input id="first">';

const CASES = [
  ["a textarea", "first", comboOf('<textarea id="first"></textarea>')],
  ["an editor with the textbox role", "first", comboOf('<div role="textbox" tabindex="0" contenteditable id="first"></div>')],
  ["an editor with no role", "next", comboOf('<div contenteditable id="first"></div>')],
  ["a text box with a list", "next", comboOf('<input list="towns" id="first">')],
  ["a number box, a spin button to NVDA", "next", comboOf('<input type="number" id="first">')],
  ["a disabled text box, which takes no focus", "next", comboOf('<input disabled id="first">')],
  ["a text box after text", "next", comboOf(`City ${BOX}`)],
  ["a text box in a group of its own", "next", comboOf(`<div role="group">${BOX}</div>`)],
  ["a text box in a named wrapper", "next", comboOf(`<div aria-label="Town">${BOX}</div>`)],
  ["a text box in an element with a role of its own", "next", comboOf(`<label>${BOX}</label>`)],
  ["a text box after what is hidden", "first", comboOf(`<button style="display:none">a</button><button style="visibility:hidden">b</button><button aria-hidden="true">c</button>${BOX}`)],
  ["a text box two combo boxes deep", "next", comboOf(`<div role="combobox">${BOX}</div>`)],
  ["a text box in a frame in a combo box", "next", comboOf('<iframe srcdoc="<input id=framed>"></iframe>')],
] as const;

for (const [what, id, body] of CASES) {
  test(`${what}: the walk types into #${id}`, async ({ page }) => {
    await page.setContent(body);
    expect(await typedInto(page)).toBe(id);
  });
}

test("a combo box outside a shadow root counts, and a slot's content is read where it is slotted", async ({ page }) => {
  await page.setContent('<x-combo role="combobox"><input id="first"></x-combo><input id="next">');
  await page.locator("x-combo").evaluate((host) => { host.attachShadow({ mode: "open" }).innerHTML = "<div><slot></slot></div>"; });
  expect(await typedInto(page)).toBe("first");
  await page.locator("x-combo").evaluate((host) => { host.shadowRoot!.innerHTML = "<button>Open</button><slot></slot>"; });
  expect(await typedInto(page)).toBe("next");
});
