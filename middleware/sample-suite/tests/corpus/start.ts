import type { Page } from "@playwright/test";
import { isModalOpen } from "./as-captured.ts";

/**
 * Puts the walk's first Tab at the start of the document, as the fleet's walk does (screenreader-worker `resetFocusToDocumentStart`; A11-718, a deliberate change of the measure, Owner 2026-12-19).
 * The fleet only blurs, and NVDA's `Control+Home` caret supplies the start. A test has no caret, and in Chromium a blur empties `document.activeElement` but leaves the sequential focus navigation starting point
 * where the focus was (A11-638), so a page whose editor takes the focus on load (jsfiddle.net) is walked from inside the editor. So the test moves the starting point itself: it focuses a `tabindex="-1"` element placed
 * first in the body, which makes that the starting point, and removes it, so that the walk and the tree read the page's own DOM. The element is out of the layout and out of the tab order, and the scroll is left alone. The page does hear it: a mutation of the body and a `focusin` and `focus` on the element, and no `blur` of its own when it goes. It lives in this file, not in walk.ts, so that the exam's old-walk project (agreement/production_exam.sh), which swaps in the walk of before #103, still has it.
 * The fleet's `Control+Home` is then pressed too (A11-1084): NVDA takes that key for itself, so the next Tab is taken from the top whatever the page does with its focus. A runtime hears it; the page and the browser, which
 * NVDA would not give it to, do not. NVDA scrolls what its caret comes to into view (browseMode.py `_set_selection`, `obj.scrollIntoView()`), so what the document starts with is brought into view as far as it needs to be.
 * The Tab that follows is NVDA's too (A11-1113, `keepNextTabFromThePage`).
 */
export async function startAtDocumentStart(page: Page): Promise<void> {
  await nvdasEscape(page);
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    const body = document.body;
    if (!body) return; // a document with no body (an SVG image, say) has no tab order to start
    const start = document.createElement("span");
    start.tabIndex = -1;
    start.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
    body.prepend(start);
    start.focus({ preventScroll: true });
    start.remove();
  });
  await nvdasControlHome(page);
  await keepNextTabFromThePage(page);
}

/**
 * The first Tab after `Control+Home` is NVDA's (A11-1113). The caret is then not where the focus put it, so `script_tab` focuses the element itself and sends no key (`_tabOverride`, browseMode.py:2121-2174,
 * release 2026.3.2), and `keyboardHandler.py:411` traps the `keyup` of a key it did not send: a page that moves the focus on a Tab hears none. Here both are stopped before the page, and the `keydown` is not
 * prevented, so that the browser still moves the focus. Every later Tab reaches the page: the focus has moved the caret by then (`_lastCaretMoveWasFocus`).
 * A browser's Tab also selects the text of an `input`, and NVDA's `setFocus()` does not (`as_nvdas_focus_leaves`, runtime/predictor/tabs.py): the selection is taken back as the field's `focus` is heard, ahead of
 * its `focusin`, where the runtime notes it. The boxes say no `selected` of a prefilled first stop (runtime/fixtures/a11-1113/nvda.json).
 * The `keyup` is waited for no longer than the window keeps the focus, or until the next key: where the first stop is in a frame it goes to the frame, and the next Tab's `keyup` is the page's.
 */
async function keepNextTabFromThePage(page: Page): Promise<void> {
  await page.evaluate(() => {
    const down = (event: KeyboardEvent) => {
      if (event.key !== "Tab") return;
      event.stopImmediatePropagation();
      removeEventListener("keydown", down, true);
      const arrived = (focused: FocusEvent) => {
        const field = focused.composedPath()[0];
        if (field === window) return;
        removeEventListener("focus", arrived, true);
        // a number or email field has no selection to take back
        if (field instanceof HTMLInputElement && field.selectionStart !== null) field.setSelectionRange(0, 0);
      };
      const up = (released: KeyboardEvent) => {
        if (released.key !== "Tab") return;
        released.stopImmediatePropagation();
        stop();
      };
      // the capture of `blur` on the window also hears every element's own
      const left = (blurred: FocusEvent) => { if (blurred.target === window) stop(); };
      const stop = () => {
        removeEventListener("keyup", up, true);
        removeEventListener("keydown", stop, true);
        removeEventListener("blur", left, true);
        removeEventListener("focus", arrived, true);
      };
      addEventListener("focus", arrived, true);
      addEventListener("keyup", up, true);
      addEventListener("keydown", stop, true);
      addEventListener("blur", left, true);
    };
    addEventListener("keydown", down, true);
  });
}

/**
 * The `Escape` the box presses before the `Control+Home` of its Tab walk (A11-1093; screenreader-worker 0.30.7: `probeFocusOrder`, capture-probes.ts:3456, and `anchorWith`, capture-setup.ts:1801-1802). Where the focus takes
 * typing NVDA is in focus mode, leaves it and keeps the key (browseMode.py `script_disablePassThrough`), so the page does not hear it. Anywhere else the page does. As the worker, none while a modal dialog is open and the
 * focus takes no typing (pre-walk-dialog-state.ts `escapeHoldFor`). The box holds it only for a dialog that was open when the capture began, which a test cannot say: any open one holds it here.
 */
async function nvdasEscape(page: Page): Promise<void> {
  const typing = await focusTakesTyping(page);
  if (!typing && await isModalOpen(page)) return;
  if (typing) await keepFromThePage(page, "Escape");
  await page.keyboard.press("Escape");
}

/** The worker's `focusTypesIntoPage` (browse-mode-guard.ts:60-68) on the deep active element, through open shadow roots and same-origin frames. */
async function focusTakesTyping(page: Page): Promise<boolean> {
  return page.evaluate(() => {
    let element = document.activeElement as HTMLElement | null;
    for (;;) {
      const inner: Element | null | undefined = element?.shadowRoot?.activeElement ?? (element as HTMLIFrameElement | null)?.contentDocument?.activeElement;
      if (!inner) break;
      element = inner as HTMLElement;
    }
    if (!element) return false;
    const tag = element.tagName.toLowerCase();
    if (element.isContentEditable || tag === "textarea" || tag === "select") return true;
    if (["textbox", "searchbox", "combobox", "spinbutton", "slider", "application"].includes(element.getAttribute("role") ?? "")) return true;
    return tag === "input" && ["text", "search", "email", "url", "tel", "password", "number"].includes((element as HTMLInputElement).type);
  });
}

/** The next press of `key` is heard by the runtime's listener, which the page has before this one, and stopped before the page or the browser acts on it. */
async function keepFromThePage(page: Page, key: string): Promise<void> {
  await page.evaluate((kept) => {
    const taken = (event: KeyboardEvent) => {
      if (event.key !== kept) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (event.type === "keyup") for (const type of ["keydown", "keyup"] as const) window.removeEventListener(type, taken, true);
    };
    for (const type of ["keydown", "keyup"] as const) window.addEventListener(type, taken, true);
  }, key);
}

const AFTER_SCROLL_MS = 500;

/** NVDA's `Control+Home`, as the test can press it: heard by the runtime's listener, which the page has before this one, and stopped before the page or the browser acts on it. */
async function nvdasControlHome(page: Page): Promise<void> {
  await keepFromThePage(page, "Home");
  await page.keyboard.press("Control+Home");
  if (await scrollToWhatTheDocumentStartsWith(page)) await page.waitForTimeout(AFTER_SCROLL_MS);      // a header that hid on the way down comes back
}

/** Scrolls the window as far as it takes to show the document's first content, where it is out of view; says whether it did. With `scrollBy` and never `scrollIntoView`, which in Chromium also moves the place the browser's
 * next Tab starts from, to after the element. */
async function scrollToWhatTheDocumentStartsWith(page: Page): Promise<boolean> {
  return page.evaluate(() => {
    const hasText = (element: Element) => [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent?.trim());
    const isContent = (element: Element) => element.checkVisibility({ visibilityProperty: true }) && !element.closest('[aria-hidden="true"]') && (element.matches("img, input, select, textarea") || hasText(element));
    const first = [...(document.body?.querySelectorAll(":not(script, style)") ?? [])].find(isContent);
    if (!first) return false;
    const { top, bottom } = first.getBoundingClientRect();
    const before = scrollY;
    if (bottom <= 0) scrollBy({ top, behavior: "instant" });
    else if (top >= innerHeight) scrollBy({ top: bottom - innerHeight, behavior: "instant" });
    return scrollY !== before;
  });
}
