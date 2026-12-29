import { stripVTControlCharacters } from "node:util";
import { errors, expect, type FrameLocator, type Locator, type Page } from "@playwright/test";

// The fields the walk's test types into, in document order: the ones NVDA's next-edit-field command lands on and its typing probe is made in (screenreader-worker `probeTypedFeedback`). An input of a text kind or a textarea,
// and an editor an author made of another element: `contenteditable`, or a `textbox` or `searchbox` role (a multi-line cell editor, a rich-text box). A selector of the first kind alone left the second unreached, so the
// fleet's record held a click and six typed keys where the test's report held none (A11-770, 18181).
export const TEXT_FIELD = [
  'input:not([type])', 'input[type="text"]', 'input[type="search"]', 'input[type="email"]', 'input[type="url"]', 'input[type="tel"]', 'input[type="number"]', "textarea",
  '[contenteditable]:not([contenteditable="false"])', '[role="textbox"]:not([aria-readonly="true"]):not([aria-disabled="true"])', '[role="searchbox"]:not([aria-readonly="true"]):not([aria-disabled="true"])',
].join(", ");

// The fleet's probe reaches its field with NVDA's edit-field key, which cannot land in what is `inert` or hidden from the accessibility tree (A11-902: a chat box held `inert`, an `aria-hidden` input of 1x1).
// The walk skips the same, and takes a read-only field as the fleet does.
const UNREACHABLE = '[inert], [inert] *, [aria-hidden="true"], [aria-hidden="true"] *';

/** True where NVDA leaves one of `elements` out of its buffer, so that its edit-field key cannot land on it. NVDA renders no children of a combo box (`renderChildren = false` for `ROLE_SYSTEM_COMBOBOX`,
 * nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp, 2026.3.2) but its first accessible child, and that one only where it is a focusable text box (`getTextBoxInComboBox`). A combo box with no combo box
 * around it is in the buffer, and the key lands on it (A11-1009, 18139: "From" is a combo box in a combo box, and the box typed into "Depart Date"). Runs in the page, so it takes nothing from this file. */
function leftOutOfBuffer(elements: Element[]): boolean {
  const roleOf = (of: Element) => of.getAttribute("role")?.trim().split(/\s+/)[0] ?? "";
  // only a shadow root has a `host`: `document.host` is whatever element a page has named `host`
  const parentOf = (of: Element): Element | null => {
    const root = of.getRootNode();
    return of.assignedSlot ?? of.parentElement ?? (root instanceof ShadowRoot ? root.host : null);
  };
  const childrenOf = (of: Element) => {
    if (of.shadowRoot) return [...of.shadowRoot.childNodes];
    const assigned = of instanceof HTMLSlotElement ? of.assignedNodes() : [];
    return assigned.length ? assigned : [...of.childNodes];
  };
  const isNamed = (of: Element) => ["aria-label", "aria-labelledby", "title"].some((name) => of.hasAttribute(name));
  const isGone = (of: Element) => of.matches('[aria-hidden="true"], [inert]') || getComputedStyle(of).display === "none";
  const isInvisible = (of: Element) => getComputedStyle(of).visibility === "hidden";
  const isDecoration = (of: Element) => of.matches('img[alt=""]') && !isNamed(of);
  // an element with no role, name or focus of its own is not in the accessibility tree: its children stand where it does
  const isLookedThrough = (of: Element) => (of.matches("div, span, slot, i, a:not([href])") || of.tagName.includes("-"))
    && ["", "none", "presentation", "generic"].includes(roleOf(of)) && !isNamed(of) && !of.hasAttribute("tabindex");
  const firstAccessibleChild = (of: Element): Node | null => {
    for (const child of childrenOf(of)) {
      if (child instanceof Text && child.data.trim() && !isInvisible(of)) return child;
      if (!(child instanceof Element) || isGone(child) || isDecoration(child)) continue;
      // what is invisible may hold what is visible again
      if (!isInvisible(child) && !isLookedThrough(child)) return child;
      const inner = firstAccessibleChild(child);
      if (inner) return inner;
    }
    return null;
  };
  const textBox = 'textarea, input:not([type]), input[type="text" i], input[type="search" i], input[type="email" i], input[type="url" i], input[type="tel" i], [role="textbox"], [role="searchbox"]';
  return elements.some((element) => {
    const comboBoxes: Element[] = [];
    for (let around = parentOf(element); around; around = parentOf(around)) if (roleOf(around) === "combobox") comboBoxes.push(around);
    if (!comboBoxes.length) return false;
    const isPlainTextBox = element.matches(textBox) && ["", "textbox", "searchbox"].includes(roleOf(element)) && !element.matches("[list], :disabled");
    // a combo box around the nearest one renders none of it: the nearest is no text box
    return comboBoxes.length > 1 || !isPlainTextBox || firstAccessibleChild(comboBoxes[0]!) !== element;
  });
}

/** The walk's field in `scope` or in a frame of it, in document order, as the fleet's edit-field key goes into frames (A11-963), or null. A field is held by its place among the visible fields of its own document,
 * and a frame by its place among the visible frames, so that a field that comes or goes does not move the walk to another frame. */
async function fieldIn(scope: Page | FrameLocator): Promise<Locator | null> {
  const fields = scope.locator(TEXT_FIELD).filter({ visible: true });
  const frames = scope.locator("iframe").filter({ visible: true });
  const fieldsAndFrames = scope.locator(`${TEXT_FIELD}, iframe`).filter({ visible: true });
  const reachable = scope.locator(`:not(${UNREACHABLE})`);
  const count = await fieldsAndFrames.count();
  let fieldsPassed = 0;
  let framesPassed = 0;
  for (let i = 0; i < count; i += 1) {
    const found = fieldsAndFrames.nth(i);
    const isReachable = (await found.and(reachable).count()) > 0 && !(await found.evaluateAll(leftOutOfBuffer));
    if (await found.and(scope.locator("iframe")).count()) {
      const framed = isReachable ? await fieldIn(frames.nth(framesPassed).contentFrame()) : null;
      if (framed) return framed;
      framesPassed += 1;
      // a frame that an author made a field is one of `fields` too
      if (!(await found.and(scope.locator(TEXT_FIELD)).count())) continue;
    }
    if (isReachable) return fields.nth(fieldsPassed);
    fieldsPassed += 1;
  }
  return null;
}

/** The field the walk types into: the first visible `TEXT_FIELD` that the fleet's edit-field key can reach (neither `UNREACHABLE` nor `leftOutOfBuffer`). It matches nothing where the page has none.
 * It is chosen once and then held by its place, so that a page that hides its field once it has the focus does not move the walk to another. */
export async function walkField(page: Page): Promise<Locator> {
  return (await fieldIn(page)) ?? page.locator(":not(*)");
}

/** Matches the characters of `typed` in order, with anything between them. */
function inOrder(typed: string): RegExp {
  const literal = (character: string) => character.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp([...typed].map(literal).join("[\\s\\S]*"));
}

/** The value of `field` where it is read-only, else null. */
async function readOnlyValueOf(field: Locator): Promise<string | null> {
  return field.evaluate((element) => ((element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement) && element.readOnly ? element.value : null), undefined, { timeout: FIELD_CLICK_MS });
}

/** Waits until what was typed is in `field`, in order, whatever the page puts between the characters (`123,456`): in its value where it has one, else in its text (an editor made of another element has no value). */
export async function expectTyped(field: Locator, typed: string): Promise<void> {
  const pattern = inOrder(typed);
  const holdsValue = await field.evaluate((element) => element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement, undefined, { timeout: FIELD_CLICK_MS });
  if (holdsValue) await expect(field).toHaveValue(pattern);
  else await expect(field).toContainText(pattern);
}

type Pressed = { type: string; key: string; cancelled: boolean };

/** The characters of `typed` whose `keydown` and `keypress` were not cancelled. */
function charactersTaken(typed: string, pressed: Pressed[]): string {
  const characters = [...typed];
  const cancelled = new Set<number>();
  let at = -1;
  for (const { type, key, cancelled: isCancelled } of pressed) {
    // a `keypress` is of the key whose `keydown` came last; a character that has no key of its own gives neither
    if (type === "keydown") {
      const next = characters.indexOf(key === "Enter" ? "\n" : key, at + 1);
      if (next < 0) continue;
      at = next;
    }
    if (isCancelled) cancelled.add(at);
  }
  return characters.filter((_, place) => !cancelled.has(place)).join("");
}

/** Types `typed` where the focus is, and gives the characters of it that the page did not cancel: a `keydown` or `keypress` that is `defaultPrevented` once its dispatch has ended enters no text in a browser, whoever
 * presses the key (a modal dialog that refuses every key outside it). The events are noted at the capture of the field's own window, which a page's `stopPropagation` further down cannot keep them from, and are read
 * once all is typed. Where the notes cannot be read (the page went elsewhere, or no longer answers), every character is given. */
async function typeNotingCancelled(field: Locator, typed: string): Promise<string> {
  const notes = await field.evaluateHandle((element) => {
    const view = element.ownerDocument.defaultView!;
    const events: KeyboardEvent[] = [];
    const note = (event: KeyboardEvent) => { if (event.isTrusted) events.push(event); };
    view.addEventListener("keydown", note, true);
    view.addEventListener("keypress", note, true);
    return { events, stop: () => { view.removeEventListener("keydown", note, true); view.removeEventListener("keypress", note, true); } };
  }, undefined, { timeout: FIELD_CLICK_MS });
  await field.page().keyboard.type(typed);
  // `evaluate` has no time limit of its own, and a page that no longer answers would hold the test until its own ran out
  let giveUp: NodeJS.Timeout | undefined;
  const pressed = await Promise.race([
    notes.evaluate(({ events, stop }) => {
      stop();
      return events.map((event) => ({ type: event.type, key: event.key, cancelled: event.defaultPrevented }));
    }).catch(() => []),
    new Promise<never[]>((resolve) => { giveUp = setTimeout(() => resolve([]), FIELD_CLICK_MS); }),
  ]);
  clearTimeout(giveUp);
  void notes.dispose().catch(() => {});
  return charactersTaken(typed, pressed);
}

/** Types `typed` where the focus is, which `reachField` has put on `field`, and checks what became of it: a read-only field keeps the value it had, any other holds what was typed, less the keys the page cancelled. */
export async function typeInto(field: Locator, typed: string): Promise<void> {
  const readOnlyValue = await readOnlyValueOf(field);
  const taken = await typeNotingCancelled(field, typed);
  if (readOnlyValue === null) await expectTyped(field, taken);
  else await expect(field).toHaveValue(readOnlyValue);
}

// The walk's field, reached as a keyboard walk's test types into it: clicked, else focused. A `click` has no time limit of its own (`actionTimeout` is 0), and on a real page a field may never pass
// Playwright's checks: something lies over it, it stands past the window, or it never holds still. Playwright then retries until the test's own limit ends the test, which took 11 of the 65 saved pages 180 s each
// and left their typing unread (A11-647). `focus()` needs no pointer, no place on the screen and no stillness, and moves the focus to the same field, as a keyboard user's Tab does, where it can take it.
export const FIELD_CLICK_MS = 10_000;

// What a test attaches as `test-field.json`, so that a reading says by itself which pages typed without a click, and why.
export type FieldReach = { reached: "none" } | { reached: "clicked"; clickMs: number } | { reached: "focused" | "unfocused"; clickMs: number; why: string };

// what Playwright's retry log says of an element it cannot click
const REASON = /intercepts pointer events|outside of the viewport|not stable|not enabled|not visible|is inert/;
// what the log says once the pointer was pressed: what may still run out after that is the wait for what the click started, such as a navigation
const CLICK_MADE = "click action done";

// the first line of the log that names a reason, else its last line: the check the click never got past
function reasonOf({ message }: Error): string {
  const lines = stripVTControlCharacters(message).split("\n").map((line) => line.replace(/^[\s-]+/, "")).filter(Boolean);
  return lines.find((line) => REASON.test(line)) ?? lines.at(-1) ?? "";
}

/** Takes the focus off `field` where it holds it already, so that reaching it is an arrival (A11-1093). The fleet's probe comes to its field with NVDA's edit-field key, and NVDA is in focus mode there. The walk's own
 * `Escape` presses left that mode (NVDA's `script_disablePassThrough`), and a click on a field that has the focus moves none, so nothing would turn it on again. */
async function leaveWhereHeld(field: Locator): Promise<void> {
  await field.evaluate((element) => { if (element.matches(":focus")) (element as HTMLElement).blur(); }, undefined, { timeout: FIELD_CLICK_MS });
}

/** Clicks `field` where the page lets a pointer reach it, else focuses it (`"unfocused"` where it cannot take the focus either); `"none"` where the page has no such field. Every other failure is thrown. */
export async function reachField(field: Locator): Promise<FieldReach> {
  if (!(await field.count())) return { reached: "none" };
  await leaveWhereHeld(field);
  const started = Date.now();
  try {
    await field.click({ timeout: FIELD_CLICK_MS });
    return { reached: "clicked", clickMs: Date.now() - started };
  } catch (error) {
    if (!(error instanceof errors.TimeoutError)) throw error;
    const clickMs = Date.now() - started;
    if (error.message.includes(CLICK_MADE)) return { reached: "clicked", clickMs };
    // bounded as the click is: a field that has left the page since would be waited for without end
    await field.focus({ timeout: FIELD_CLICK_MS });
    // `focus()` returns as well where the field takes no focus: a disabled one, an inert one, one behind a modal dialog
    const focused = await field.evaluate((element) => element.matches(":focus"), undefined, { timeout: FIELD_CLICK_MS });
    return { reached: focused ? "focused" : "unfocused", clickMs, why: reasonOf(error) };
  }
}
