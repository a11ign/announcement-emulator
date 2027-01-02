import { type ElementHandle, expect, type FrameLocator, type Locator, type Page, selectors } from "@playwright/test";

import type { FieldReach, Pressed, Scrolled } from "./field.types.ts";
import { watchLanding } from "./landing/landing.ts";
import { agreementRun, readingEnded } from "./reading.ts";
import { scrollToAsNvda } from "./scroll-as-nvda.ts";

/**
 * The fields the walk's test types into, in document order: the ones NVDA's next-edit-field command lands on and its typing probe is made in (screenreader-worker `probeTypedFeedback`). An input of a text kind or a textarea,
 * and an editor an author made of another element: `contenteditable`, or a `textbox` or `searchbox` role (a multi-line cell editor, a rich-text box). A selector of the first kind alone left the second unreached, so the
 * fleet's record held a click and six typed keys where the test's report held none (A11-770, 18181).
 */
export const TEXT_FIELD = [
  'input:not([type])', 'input[type="text"]', 'input[type="search"]', 'input[type="email"]', 'input[type="url"]', 'input[type="tel"]', 'input[type="number"]', "textarea",
  '[contenteditable]:not([contenteditable="false"])', '[role="textbox"]:not([aria-readonly="true"]):not([aria-disabled="true"])', '[role="searchbox"]:not([aria-readonly="true"]):not([aria-disabled="true"])',
].join(", ");

/**
 * The fleet's probe reaches its field with NVDA's edit-field key, which cannot land in what is `inert` or hidden from the accessibility tree (A11-902: a chat box held `inert`, an `aria-hidden` input of 1x1).
 * The walk skips the same, and takes a read-only field as the fleet does.
 */
const UNREACHABLE = '[inert], [inert] *, [aria-hidden="true"], [aria-hidden="true"] *';

/**
 * NVDA's buffer holds what is rendered, whatever its box measures: it leaves a node out for `aria-hidden`, and asks nothing of its size (`isVisible`, nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:830-840,
 * 2026.3.2). Playwright calls an empty box hidden, so its `visible` filter passed over a field 0 px wide that the fleet's edit-field key lands on (A11-1123, 18688).
 */
const RENDERED = "ae-rendered";

/** A selector engine: the elements under `root`, through open shadow roots, that match the CSS `selector`, are rendered and have the `visibility` `visible`. Runs in the page, so it takes nothing from this file. */
function renderedEngine() {
  const isRendered = (element: Element): boolean => {
    if (!element.checkVisibility({ visibilityProperty: true })) {
      // an element with no box of its own is what its children are
      const style = getComputedStyle(element);
      return style.display === "contents" && style.visibility === "visible" && [...(element.shadowRoot ?? element).childNodes].some(isShown);
    }
    return element.getClientRects().length > 0;
  };
  const isShown = (node: ChildNode): boolean => {
    if (node instanceof Element) return isRendered(node);
    if (!(node instanceof Text) || !node.data.trim()) return false;
    const range = document.createRange();
    range.selectNodeContents(node);
    return range.getClientRects().length > 0;
  };
  const queryAll = (root: Document | Element | ShadowRoot, selector: string): Element[] => {
    const found: Element[] = [];
    const visit = (scope: Document | Element | ShadowRoot) => {
      if (scope instanceof Element && scope.shadowRoot) visit(scope.shadowRoot);
      for (const element of scope.querySelectorAll("*")) {
        if (element.matches(selector) && isRendered(element)) found.push(element);
        if (element.shadowRoot) visit(element.shadowRoot);
      }
    };
    visit(root);
    return found;
  };
  return { query: (root: Element, selector: string) => queryAll(root, selector)[0], queryAll };
}

/** as the file loads, before a page is made, and in a world of its own: what a page has done to the DOM's methods does not change which field is the walk's */
const registered = selectors.register(RENDERED, renderedEngine, { contentScript: true });

/** The field the walk types into: the first rendered `TEXT_FIELD` that the fleet's edit-field key can reach (neither `UNREACHABLE` nor `leftOutOfBuffer`). It matches nothing where the page has none.
 * It is chosen once and then held by its place, so that a page that hides its field once it has the focus does not move the walk to another. */
export async function walkField(page: Page): Promise<Locator> {
  await registered;
  return (await fieldIn(page)) ?? page.locator(":not(*)");
}

/** The walk's field in `scope` or in a frame of it, in document order, as the fleet's edit-field key goes into frames (A11-963), or null. A field is held by its place among the rendered fields of its own document,
 * and a frame by its place among the visible frames, so that a field that comes or goes does not move the walk to another frame. */
async function fieldIn(scope: Page | FrameLocator): Promise<Locator | null> {
  // the engine only filters: `and` keeps the order of its second locator, the CSS selector's, as `fieldsAndFrames` has it
  const fields = scope.locator(`${RENDERED}=${TEXT_FIELD}`).and(scope.locator(TEXT_FIELD));
  const frames = scope.locator("iframe").filter({ visible: true });
  const fieldsAndFrames = fields.or(frames).and(scope.locator(`${TEXT_FIELD}, iframe`));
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

/** True where NVDA leaves one of `elements` out of its buffer, so that its edit-field key cannot land on it. NVDA renders no children of a combo box (`renderChildren = false` for `ROLE_SYSTEM_COMBOBOX`,
 * nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp, 2026.3.2) but its first accessible child, and that one only where it is a focusable text box (`getTextBoxInComboBox`). A combo box with no combo box
 * around it is in the buffer, and the key lands on it (A11-1009, 18139: "From" is a combo box in a combo box, and the box typed into "Depart Date"). It renders no children either of a dialog or an application inside
 * the document (`isEmbeddedApp`, gecko_ia2.cpp:748-855; Chromium gives an `alertdialog` and a `<dialog>` the role of a dialog), and makes no buffer for them (A11-1157, 18630: the site's search is in a menu that is a
 * dialog, and the box typed into the field after it). Runs in the page, so it takes nothing from this file. */
function leftOutOfBuffer(elements: Element[]): boolean {
  const roleOf = (of: Element) => of.getAttribute("role")?.trim().split(/\s+/, 1)[0] ?? "";
  // only a shadow root has a `host`: `document.host` is whatever element a page has named `host`
  const parentOf = (of: Element): Element | null => {
    const root = of.getRootNode();
    return of.assignedSlot ?? of.parentElement ?? (root instanceof ShadowRoot ? root.host : null);
  };
  const childrenOf = (of: Element) => {
    if (of.shadowRoot) return [...of.shadowRoot.childNodes];
    const assigned = of instanceof HTMLSlotElement ? of.assignedNodes() : [];
    return assigned.length > 0 ? assigned : [...of.childNodes];
  };
  const isNamed = (of: Element) => ["aria-label", "aria-labelledby", "title"].some((name) => of.hasAttribute(name));
  const isGone = (of: Element) => of.matches('[aria-hidden="true"], [inert]') || getComputedStyle(of).display === "none";
  const isInvisible = (of: Element) => getComputedStyle(of).visibility === "hidden";
  const isDecoration = (of: Element) => of.matches('img[alt=""]') && !isNamed(of);
  // an element with no role, name or focus of its own is not in the accessibility tree: its children stand where it does
  const isLookedThrough = (of: Element) => (of.matches("div, span, slot, i, a:not([href])") || of.tagName.includes("-"))
    && ["", "none", "presentation", "generic"].includes(roleOf(of)) && !isNamed(of) && !of.hasAttribute("tabindex");
  const isEmbeddedApp = (of: Element) => ["dialog", "alertdialog", "application"].includes(roleOf(of).toLowerCase()) || (of.matches("dialog") && !roleOf(of));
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
    for (let around = parentOf(element); around; around = parentOf(around)) {
      if (isEmbeddedApp(around)) return true;
      if (roleOf(around) === "combobox") comboBoxes.push(around);
    }
    if (comboBoxes.length === 0) return false;
    const isPlainTextBox = element.matches(textBox) && ["", "textbox", "searchbox"].includes(roleOf(element)) && !element.matches("[list], :disabled");
    // a combo box around the nearest one renders none of it: the nearest is no text box
    return comboBoxes.length > 1 || !isPlainTextBox || firstAccessibleChild(comboBoxes[0]!) !== element;
  });
}

/** Types `typed` where the focus is, which `reachField` has put on `field`, and checks what became of it: a read-only field keeps the value it had, any other holds what was typed, less the keys the page cancelled. */
export async function typeInto(field: Locator, typed: string): Promise<void> {
  const readOnlyValue = await readOnlyValueOf(field);
  const taken = await typeNotingCancelled(field, typed);
  if (readOnlyValue === null) await expectTyped(field, taken);
  else await expect(field).toHaveValue(readOnlyValue);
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
  }, undefined, { timeout: FIELD_WAIT_MS });
  await field.page().keyboard.type(typed);
  // `evaluate` has no time limit of its own, and a page that no longer answers would hold the test until its own ran out
  let giveUp: NodeJS.Timeout | undefined;
  const pressed = await Promise.race([
    notes.evaluate(({ events, stop }) => {
      stop();
      return events.map((event) => ({ type: event.type, key: event.key, cancelled: event.defaultPrevented }));
    }).catch(() => []),
    new Promise<never[]>((resolve) => { giveUp = setTimeout(() => resolve([]), FIELD_WAIT_MS); }),
  ]);
  clearTimeout(giveUp);
  void notes.dispose().catch(() => {});
  return charactersTaken(typed, pressed);
}

/** The characters of `typed` whose `keydown` and `keypress` were not cancelled. */
function charactersTaken(typed: string, pressed: Pressed[]): string {
  const characters = [...typed];
  const cancelled = new Set<number>();
  let at = -1;
  for (const { type, key, cancelled: isCancelled } of pressed) {
    // a `keypress` is of the key whose `keydown` came last; a character that has no key of its own gives neither
    if (type === "keydown") {
      const next = characters.indexOf(key === "Enter" ? "\n" : key, at + 1);
      if (next === -1) continue;
      at = next;
    }
    if (isCancelled) cancelled.add(at);
  }
  return characters.filter((_, place) => !cancelled.has(place)).join("");
}

/** Waits until what was typed is in `field`, in order, whatever the page puts between the characters (`123,456`): in its value where it has one, else in its text (an editor made of another element has no value). */
export async function expectTyped(field: Locator, typed: string): Promise<void> {
  const pattern = inOrder(typed);
  const holdsValue = await field.evaluate((element) => element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement, undefined, { timeout: FIELD_WAIT_MS });
  if (holdsValue) await expect(field).toHaveValue(pattern);
  else await expect(field).toContainText(pattern);
}

/** Matches the characters of `typed` in order, with anything between them. */
function inOrder(typed: string): RegExp {
  const literal = (character: string) => character.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp([...typed].map(literal).join("[\\s\\S]*"));
}

/** The value of `field` where it is read-only, else null. */
async function readOnlyValueOf(field: Locator): Promise<string | null> {
  return field.evaluate((element) => ((element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement) && element.readOnly ? element.value : null), undefined, { timeout: FIELD_WAIT_MS });
}

/**
 * The walk's field, reached as the fleet's edit-field key reaches it: scrolled to, focused and never clicked (A11-1113, A11-1123). Its NVDA+Space then focuses what it landed on (`_focusLastFocusableObject`,
 * browseMode.py:744-755), so Chromium puts back the selection that an earlier Tab made there (`AXNodeObject::OnNativeFocusAction`, ax_node_object.cc:6975/6994). A click puts a caret there instead.
 */
export const FIELD_WAIT_MS = 10_000;      // for each call that waits for the field, so that a page that has lost it does not hold the test until the test's own limit

/** Scrolls to `field` and focuses it (`"unfocused"` where neither it nor anything around it takes the focus); `"none"` where the page has no such field. In an agreement run it waits between the two for a page that
 * the scroll changed (./landing.ts, A11-1284; `isAtLimit` where it never stopped), and returns once the reading of the field has ended (./reading.ts): the fleet presses NVDA's focus-mode key and NVDA+Tab before it
 * types (screenreader-worker `landOnControl`, `probeTypedFeedback`), and a key typed while the page still moves ends the reading where NVDA never had it (A11-1123: 18112's header slides back in once the page is at the top). */
export async function reachField(field: Locator, { waitForReading = agreementRun } = {}): Promise<FieldReach> {
  if (!(await field.count())) return { reached: "none" };
  // held from before the scroll, which can show a field that comes before this one and move what `field` answers to
  const held = (await field.elementHandle({ timeout: FIELD_WAIT_MS })) as ElementHandle<Element>;
  await leaveWhereHeld(held);
  const isAtLimit = await scrollAndLand(held, { page: field.page(), isAgreement: waitForReading });
  // a page that draws the field again as it is scrolled to has only the locator to say which it is now
  const focused = (await isStillThere(held))
    ? await held.evaluate(focusItOrAround)
    : await field.evaluate(focusItOrAround, undefined, { timeout: FIELD_WAIT_MS });
  if (waitForReading) await readingEnded(field.page());
  return { reached: focused ? "focused" : "unfocused", ...(isAtLimit && { isAtLimit }) };
}

/** Scrolls to `held` as NVDA does. In an agreement run (`isAgreement`) it then waits for a `page` that the scroll changed and for `held` to come to rest, and says whether it never stopped. */
async function scrollAndLand(held: ElementHandle<Element>, { page, isAgreement }: Scrolled): Promise<boolean> {
  const landed = isAgreement ? await watchLanding(page, held) : null;
  await scrollToAsNvda(held);
  return (await landed?.()) ?? false;
}

/** Whether `held` is still in its page. False also where the page has gone to another document, which the wait before the focus gives a page time to do. */
async function isStillThere(held: ElementHandle<Element>): Promise<boolean> {
  try {
    return await held.evaluate((element) => element.isConnected);
  } catch {
    return false;
  }
}

/** Focuses `element`, else the nearest element around it that takes the focus, through shadow roots, and says whether one did: NVDA focuses the focusable object that holds what it lands on
 * (`_get_focusableNVDAObjectAtStart`, browseMode.py:1810). Runs in the page, so it takes nothing from this file. */
function focusItOrAround(element: Element): boolean {
  // only a shadow root has a `host`: `document.host` is whatever element a page has named `host`
  const parentOf = (of: Element): Element | null => {
    const root = of.getRootNode();
    return of.assignedSlot ?? of.parentElement ?? (root instanceof ShadowRoot ? root.host : null);
  };
  for (let at: Element | null = element; at; at = parentOf(at)) {
    // a page that moves the focus on as the element takes it (a search box that opens another over itself) keeps it where it put it
    let isTaken = false;
    const note = () => { isTaken = true; };
    at.addEventListener("focus", note);
    (at as HTMLElement).focus();
    at.removeEventListener("focus", note);
    // `focus()` returns as well where no focus is taken: a disabled or inert element, one behind a modal dialog
    if (isTaken || at.matches(":focus")) return true;
  }
  return false;
}

/** Takes the focus off `field` where it holds it already, so that reaching it is an arrival (A11-1093). The fleet's probe comes to its field with NVDA's edit-field key, and NVDA is in focus mode there. The walk's own
 * `Escape` presses left that mode (NVDA's `script_disablePassThrough`), and focusing a field that has the focus moves none, so nothing would turn it on again. */
async function leaveWhereHeld(field: ElementHandle<Element>): Promise<void> {
  await field.evaluate((element) => { if (element.matches(":focus")) (element as HTMLElement).blur(); });
}
