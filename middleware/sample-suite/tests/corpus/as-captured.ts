import type { Page } from "@playwright/test";

import { waitForSettle } from "./settle.ts";

/**
 * The page as the fleet reads it (A11-865). The worker changes a page before the walk that is scored, so a walk that does not is compared with a page in another state. It does two things that change what a
 * Tab finds: it calms the page, and the first `anchorToTop()` presses Escape. So a menu that fades out on blur has gone when the next Tab is pressed, and a drawer's Escape handler has run.
 * The page is calmed when the box calms it (A11-1129): once its load has settled (`capture-core.ts` `captureWithNvda`). Calmed any sooner, an entry animation is stopped where it began: a button that grows from `scale(0)`
 * stays 0 px wide (18626). A box makes no scroll pass before it, but in a capture of a frozen page, which the walk does not tell apart.
 * A box also resizes the window after the load (A11-934, 1.3 s in, from 1896x988 to 1912x948), which the walk's browser does not: a page that lays itself out again on `resize` is told one (18600's tab roles).
 * The style text and the pause are `CALM_PAGE_EXPRESSION`'s (screenreader-worker `src/clean-capture.ts`), and the dialog rule is `findOpenModal`'s (`src/dialog-at-start.ts`), both read at 099a61b.
 * Nothing here knows about a screen reader.
 */
export const CALM_STYLE_ID = "a11y-calm-page";
const CALM_CSS = "*, *::before, *::after { animation-play-state: paused !important; transition: none !important; scroll-behavior: auto !important; }";

export async function asCaptured(page: Page): Promise<void> {
  await tellResize(page);
  await waitForSettle(page);
  await calmPage(page);
  await sendEscapeUnlessModal(page);
}

/** The event alone: the window of the walk keeps its size. */
async function tellResize(page: Page): Promise<void> {
  await page.evaluate(() => { globalThis.dispatchEvent(new Event("resize")); });
}

/** Stops the page's transitions, animations and smooth scrolling. A second call adds no second style element. */
export async function calmPage(page: Page): Promise<void> {
  await page.evaluate(({ id, css }) => {
    if (!document.getElementById(id)) {
      const style = document.createElement("style");
      style.id = id;
      style.textContent = css;
      (document.head || document.documentElement).appendChild(style);
    }
    for (const animation of document.getAnimations()) {
      try { animation.pause(); } catch { /* one that will not pause is left running, as the worker leaves it */ }
    }
  }, { id: CALM_STYLE_ID, css: CALM_CSS });
}

/**
 * Sends no Escape while a modal dialog is open: the worker holds its own then, so as not to close the dialog the capture began in (A11-820).
 * The Escape is an event dispatched inside the page, not `page.keyboard.press`: a real key is the test beginning to act, and the load would be read from the page as it was before it.
 */
async function sendEscapeUnlessModal(page: Page): Promise<void> {
  if (await isModalOpen(page)) return;
  await page.evaluate(() => {
    const target = document.activeElement ?? document.documentElement;
    const escape = { key: "Escape", code: "Escape", keyCode: 27, which: 27, bubbles: true, cancelable: true, composed: true };
    target.dispatchEvent(new KeyboardEvent("keydown", escape));
    target.dispatchEvent(new KeyboardEvent("keyup", escape));
  });
}

export async function isModalOpen(page: Page): Promise<boolean> {
  return page.evaluate(() => {
    const shown = (element: Element) => typeof element.checkVisibility !== "function" || element.checkVisibility();
    return [...document.querySelectorAll("[role='dialog'][aria-modal='true'], [role='alertdialog'][aria-modal='true']")].some((element) => !element.closest("[aria-hidden='true']") && shown(element))
      || [...document.querySelectorAll("dialog")].some((element) => element.matches(":modal") && shown(element));
  });
}
