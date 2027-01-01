import type { Page } from "@playwright/test";

import type { ResizeBounds, WindowSize } from "./as-captured.types.ts";
import { during } from "./clock/page-clock.ts";
import { unlessRefused } from "./clock/unless-refused.ts";
import { waitForSettle } from "./settle.ts";

/**
 * The page as the fleet reads it (A11-865). The worker changes a page before the walk that is scored, so a walk that does not is compared with a page in another state. It does two things that change what a
 * Tab finds: it calms the page, and the first `anchorToTop()` presses Escape. So a menu that fades out on blur has gone when the next Tab is pressed, and a drawer's Escape handler has run.
 * The page is calmed when the box calms it (A11-1129): once its load has settled (`capture-core.ts` `captureWithNvda`). Calmed any sooner, an entry animation is stopped where it began: a button that grows from `scale(0)`
 * stays 0 px wide (18626). A box makes no scroll pass before it, but in a capture of a frozen page, which the walk does not tell apart.
 * A box also resizes the window after the load (A11-934, 1.3 s in, from 1896x988 to 1912x948), before NVDA reads anything, so the walk resizes its own (`READING_WINDOWS`, A11-1235). Where the record's window is not
 * one of those, the window is kept and the page is told a `resize`, which a page that lays itself out again on one needs (18600's tab roles).
 * The style text and the pause are `CALM_PAGE_EXPRESSION`'s (screenreader-worker `src/clean-capture.ts`), and the dialog rule is `findOpenModal`'s (`src/dialog-at-start.ts`), both read at 099a61b.
 * Nothing here knows about a screen reader.
 */
export const CALM_STYLE_ID = "a11y-calm-page";
const CALM_CSS = "*, *::before, *::after { animation-play-state: paused !important; transition: none !important; scroll-behavior: auto !important; }";

/**
 * The window a box reads a page in, by the one its fleet record says. The record is taken before the worker activates its window, so it says what the page was opened at (A11-1235: the committed records of 1896x988
 * hold Tab stops 1897 px wide, 1912 less the scrollbar, and documents 948 px high; those of 1904x1041, the launch on the page, documents 1009 px high).
 */
export const READING_WINDOWS: ReadonlyMap<string, WindowSize> = new Map([
  ["1896x988", { width: 1912, height: 948 }],
  ["1904x1041", { width: 1920, height: 1009 }],
]);
/** The last guard of the wait for the page to have heard its resize, of the page's time. */
export const RESIZE_CAP_MS = 5000;

export async function asCaptured(page: Page): Promise<void> {
  await resizeAsTheBoxDid(page);
  await waitForSettle(page);
  await calmPage(page);
  await sendEscapeUnlessModal(page);
}

/**
 * Gives `page` the window the box read it in, and goes on once it has heard of it, or after `capMs` of the page's time. A window the box did not change keeps its size.
 */
export async function resizeAsTheBoxDid(page: Page, { capMs = RESIZE_CAP_MS }: ResizeBounds = {}): Promise<void> {
  const opened = page.viewportSize();
  const read = opened && READING_WINDOWS.get(`${opened.width}x${opened.height}`);
  if (!read) return tellResize(page);
  await during(page, page.setViewportSize(read));
  if (await unlessRefused(during(page, resizeHeard(page, capMs)))) return;
  console.warn(`asCaptured: ${page.url()} did not say in ${capMs} ms that it had heard its window was resized (it drew no frame, or it has gone to another document), and the walk goes on`);
}

/**
 * The browser sends `resize` as it draws the next frame of `page`, before that frame's animation callbacks: two of them on, every listener has run, whatever it did with the event. Refused after `capMs` with no frame,
 * and where the document has gone: a page may load again on `resize`, and `waitForSettle` then waits for the next.
 */
const resizeHeard = (page: Page, capMs: number) => page.evaluate((cap) => new Promise<void>((resolve, reject) => {
  const guard = setTimeout(() => reject(new Error("no frame")), cap);
  requestAnimationFrame(() => requestAnimationFrame(() => { clearTimeout(guard); resolve(); }));
}), capMs);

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
