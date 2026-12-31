import { fileURLToPath } from "node:url";

import { expect, type Page, test } from "@playwright/test";

import { reachField, walkField } from "../corpus/field.ts";
import { holdKeysFromThePage, startAtDocumentStart } from "../corpus/start.ts";
import type { WithArrivals, WithHeard } from "./a11-1113-as-the-boxes.types.ts";

// A11-1113: the walk's test reaches a control as NVDA and the boxes do: a field is focused and never clicked, and the first Tab after `Control+Home` is kept from the page.
// npx playwright test --config playwright.plain.config.ts --project=field a11-1113
// The words NVDA's code says of these pages are in middleware/runtime/test_a11_1113_as_the_boxes.py.
test.beforeEach(async ({ page }) => {
  await page.route("**/a11-1113/*.html*", (route) => route.fulfill({ path: fileURLToPath(new URL(`../../pages${new URL(route.request().url()).pathname}`, import.meta.url)) }));
});

/** Opens the page `name` and presses `tabs` Tabs, as a walk that no `Control+Home` came before. */
test.beforeEach(({ context }) => holdKeysFromThePage(context));

/** A page of its own, loaded: `setContent` would take the held keys off the window. */
async function load(page: Page, html: string): Promise<void> {
  await page.goto(`data:text/html,${encodeURIComponent(html)}`);
}

async function tabbed(page: Page, name: string, tabs: number): Promise<void> {
  await page.goto(`/a11-1113/${name}.html`);
  for (let i = 0; i < tabs; i += 1) await page.keyboard.press("Tab");
}

const selection = (page: Page) => page.evaluate(() => { const field = document.activeElement as HTMLInputElement; return [field.selectionStart, field.selectionEnd]; });
const focused = (page: Page) => page.evaluate(() => document.activeElement?.id ?? "");
const heard = (page: Page) => page.evaluate(() => (globalThis as unknown as WithHeard).heard.filter((key) => key.endsWith(" Tab")));
const forget = (page: Page) => page.evaluate(() => { (globalThis as unknown as WithHeard).heard.length = 0; });

async function reachTheWalksField(page: Page) {
  return (await reachField(await walkField(page))).reached;
}

test("a field that an earlier Tab selected has its selection back", async ({ page }) => {
  await tabbed(page, "tabbed", 2);

  expect(await reachTheWalksField(page)).toBe("focused");

  expect(await selection(page)).toEqual([0, 5]);
});

test("a field that no Tab reached has no selection", async ({ page }) => {
  await tabbed(page, "untabbed", 1);

  await reachTheWalksField(page);

  expect(await selection(page)).toEqual([0, 0]);
});

test("a field that holds the focus is arrived at once, with its selection", async ({ page }) => {
  await tabbed(page, "tabbed", 1);
  await page.evaluate(() => { const counted = globalThis as unknown as WithArrivals; counted.arrivals = 0; document.activeElement!.addEventListener("focus", () => { counted.arrivals += 1; }); });

  await reachTheWalksField(page);

  expect(await page.evaluate(() => (globalThis as unknown as WithArrivals).arrivals)).toBe(1);
  expect(await selection(page)).toEqual([0, 5]);
});

test("a textarea that an earlier Tab reached has no selection", async ({ page }) => {
  await tabbed(page, "textarea", 2);

  await reachTheWalksField(page);

  expect(await selection(page)).toEqual([0, 0]);
});

test("a field that opens a panel on a click is not clicked", async ({ page }) => {
  await tabbed(page, "opens-on-click", 0);

  await reachTheWalksField(page);

  await expect(page.locator("#search")).toBeFocused();
  await expect(page.locator("#panel")).toBeHidden();
});

for (const [name, field, around] of [["in the page", '[role="textbox"][aria-label="Name"]', "box"], ["in a shadow root", '[role="textbox"][aria-label="Shadow"]', "host"]] as const) {
  test(`a text box that takes no focus, ${name}, gives it to the box around it`, async ({ page }) => {
    await tabbed(page, "unfocusable", 0);

    expect(await reachField(page.locator(field))).toEqual({ reached: "focused" });

    expect(await focused(page)).toBe(around);
  });
}

test("a field that moves the focus on as it takes it keeps it where the page put it", async ({ page }) => {
  await load(page, '<main tabindex="-1" id="main"><input id="search"><input id="overlay"></main><script>search.addEventListener("focus", () => overlay.focus());</script>');

  expect(await reachField(page.locator("#search"))).toEqual({ reached: "focused" });

  await expect(page.locator("#overlay")).toBeFocused();
});

test("a field that is the first stop is not selected, then or when it is reached again", async ({ page }) => {
  await tabbed(page, "one-field", 0);
  await startAtDocumentStart(page);

  await page.keyboard.press("Tab");

  expect(await selection(page)).toEqual([0, 0]);
  await page.keyboard.press("Tab");
  await reachTheWalksField(page);
  expect(await selection(page)).toEqual([0, 0]);
});

test("only the first stop's selection is taken back", async ({ page }) => {
  await tabbed(page, "tabbed", 0);
  await startAtDocumentStart(page);
  await page.keyboard.press("Tab");

  await page.keyboard.press("Tab");
  await page.keyboard.press("Shift+Tab");

  expect(await selection(page)).toEqual([0, 5]);
});

test("a field the page moves the first Tab's focus on to keeps the selection the page gave it", async ({ page }) => {
  await load(page, '<input value="hello" onfocus="next.focus()"><input id="next" value="world">');
  await page.evaluate(() => (document.getElementById("next") as HTMLInputElement).setSelectionRange(1, 4));
  await startAtDocumentStart(page);

  await page.keyboard.press("Tab");

  expect(await focused(page)).toBe("next");
  expect(await selection(page)).toEqual([1, 4]);
});

test("the window getting the focus between the Tab and the field changes nothing of what is taken back", async ({ page }) => {
  await tabbed(page, "one-field", 0);
  await startAtDocumentStart(page);

  await page.evaluate(() => {
    const field = document.querySelector("input")!;
    globalThis.dispatchEvent(new KeyboardEvent("keydown", { key: "Tab" }));
    globalThis.dispatchEvent(new FocusEvent("focus"));
    field.setSelectionRange(0, 5);
    field.focus();
  });

  expect(await selection(page)).toEqual([0, 0]);
});

test("a first stop that has no selection to take back is focused all the same", async ({ page }) => {
  await load(page, '<input type="number" value="5" id="count">');
  await startAtDocumentStart(page);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));

  await page.keyboard.press("Tab");

  expect(await focused(page)).toBe("count");
  expect(errors).toEqual([]);
});

test("a page that moves the focus on the keyup of Tab does not move the first stop, and does move the second", async ({ page }) => {
  await tabbed(page, "moves-on-keyup", 0);
  await startAtDocumentStart(page);

  await page.keyboard.press("Tab");

  expect(await focused(page)).toBe("one");
  expect(await heard(page)).toEqual([]);

  await page.keyboard.press("Tab");

  expect(await focused(page)).toBe("three");
  expect(await heard(page)).toEqual(["keydown Tab", "keyup Tab"]);
});

test("the page hears no key of NVDA's Control+Home, and hears the test's own Control after it", async ({ page }) => {
  await load(page, "<button>One</button><script>globalThis.heard = []; for (const type of ['keydown', 'keyup']) document.addEventListener(type, (event) => heard.push(type + ' ' + event.key))</script>");
  const all = () => page.evaluate(() => (globalThis as unknown as WithHeard).heard);
  await startAtDocumentStart(page);
  const atTheStart = await all();

  await page.keyboard.press("Control");

  expect(atTheStart).not.toContain("keydown Control");
  expect(atTheStart).not.toContain("keyup Control");
  const afterwards = await all();
  expect(afterwards.slice(atTheStart.length)).toEqual(["keydown Control", "keyup Control"]);
});

for (const name of ["moves-on-focus", "moves-on-timer"]) {
  test(`${name}: the page still moves the first stop on, and hears neither key of its Tab`, async ({ page }) => {
    await tabbed(page, name, 0);
    await startAtDocumentStart(page);

    await page.keyboard.press("Tab");

    await expect(page.locator("#two")).toBeFocused();
    expect(await heard(page)).toEqual([]);
  });
}

for (const [name, after] of [["window-cancels", "one"], ["window-moves", "two"]] as const) {
  test(`a capture listener the page put on the window hears no first Tab (${name})`, async ({ page }) => {
    await tabbed(page, name, 0);
    await startAtDocumentStart(page);

    await page.keyboard.press("Tab");

    expect(await focused(page)).toBe("one");
    await page.keyboard.press("Tab");
    expect(await focused(page)).toBe(after);      // the second Tab is the page's
  });
}

test("an armed listener hears a key once, however many nodes the page's parser added", async ({ page }) => {
  await load(page, "<main><p>one</p><p>two</p></main><script>document.body.append(document.createElement('div'))</script>");
  await page.evaluate(() => {
    document.body.dataset.heard = "";
    globalThis.__heldFromThePage!.keydown.add((event) => { document.body.dataset.heard += event.key; });
  });

  await page.keyboard.press("a");

  expect(await page.evaluate(() => document.body.dataset.heard)).toBe("a");
});

test("a page opened without the held keys is refused, not walked with a page that hears them", async ({ browser }) => {
  const page = await browser.newPage();
  await page.goto("data:text/html,<button>One</button>");

  await expect(startAtDocumentStart(page)).rejects.toThrow("holdKeysFromThePage");
  await page.close();
});

test("a page that cancels Tab lets the first one move the focus, and not the second", async ({ page }) => {
  await tabbed(page, "cancels-tab", 0);
  await startAtDocumentStart(page);

  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");

  expect(await focused(page)).toBe("one");
});

test("where the first stop is in a frame, the page hears every later Tab pressed in it", async ({ page }) => {
  await tabbed(page, "framed", 0);
  await startAtDocumentStart(page);

  for (let i = 0; i < 3; i += 1) await page.keyboard.press("Tab");

  expect(await focused(page)).toBe("first");
  // the `keyup` of the Tab that brought the focus back
  expect(await heard(page)).toEqual(["keyup Tab"]);
  await forget(page);
  await page.keyboard.press("Tab");
  expect(await heard(page)).toEqual(["keydown Tab", "keyup Tab"]);
});

test("another key before the first Tab reaches the page, and does not use up the Tab that is kept", async ({ page }) => {
  await tabbed(page, "moves-on-keyup", 0);
  await startAtDocumentStart(page);
  await forget(page);

  await page.keyboard.press("a");
  await page.keyboard.press("Tab");

  expect(await page.evaluate(() => (globalThis as unknown as WithHeard).heard)).toEqual(["keydown a", "keyup a"]);
});

test("a key let go while the first Tab is down reaches the page", async ({ page }) => {
  await tabbed(page, "moves-on-keyup", 0);
  await startAtDocumentStart(page);
  await page.keyboard.down("a");
  await forget(page);

  await page.keyboard.down("Tab");
  await page.keyboard.up("a");
  await page.keyboard.up("Tab");

  expect(await page.evaluate(() => (globalThis as unknown as WithHeard).heard)).toEqual(["keyup a"]);
});

test("a key pressed before the first Tab is let go ends the wait for its keyup", async ({ page }) => {
  await tabbed(page, "moves-on-keyup", 0);
  await startAtDocumentStart(page);
  await forget(page);

  await page.keyboard.down("Tab");
  await page.keyboard.down("a");
  await page.keyboard.up("Tab");

  expect(await heard(page)).toEqual(["keyup Tab"]);
});
