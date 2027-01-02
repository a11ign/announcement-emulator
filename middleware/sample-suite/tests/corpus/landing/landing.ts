import type { ElementHandle, Page } from "@playwright/test";

import { now, STEP_MS } from "../clock/page-clock.ts";
import type { Landed, PageSeen, Standing } from "../field.types.ts";

/** The walk's two frames, one a step of its clock, which is also what the fleet's edit-field key takes before the next is sent (100 ms on 18114). */
export const ASKED_AFTER_MS = 2 * STEP_MS;
/** The worker's `CATCH_UP_BOUNDS.nearQuietMs`. */
export const QUIET_MS = 300;
/** The worker's `CATCH_UP_BOUNDS.shortCeilingMs`, which is what it gives a `Space`. */
export const LIMIT_MS = 1000;
/** How long a field is given to come to rest: a smooth scroll of thousands of pixels takes over a second on a busy host. */
const REST_LIMIT_MS = 5 * LIMIT_MS;

/**
 * Between the fleet's edit-field key and the NVDA+Space that focuses the field (browseMode.py:744-755, called at :791), the worker asks the page whether it has changed, and holds the key while it does
 * (screenreader-worker page-caught-up.ts and page-changes.ts, A11-1091; ADR 0045: not imported). A scroll to a field can make a page put content in above it, and the focus then scrolls to it again (A11-1284, 18686).
 *
 * Notes `page` as it stands, and gives the wait to make before the field is focused: over at once where the page is then the same and no image is loading, else once it has stood for `QUIET_MS`.
 * The wait says whether it reached `LIMIT_MS` instead. A page that has left, or cannot answer, is not waited for.
 * The focus then waits for `field` to come to rest (`comeToRest`).
 * The worker asks about the lines NVDA reads next, which a test cannot, so the whole document is asked about; a frame's own is not seen, as the worker does not see it.
 */
export async function watchLanding(page: Page, field: ElementHandle<Element>): Promise<Landed> {
  const before = await look(page);
  return async () => {
    const isAtLimit = await isStillChanging(page, before);
    await comeToRest(page, field);
    return isAtLimit;
  };
}

/** Waits for `page`, which was `before` ahead of the scroll; true where it was still changing at the limit. */
async function isStillChanging(page: Page, before: PageSeen | null): Promise<boolean> {
  const until = now(page) + LIMIT_MS;
  await page.waitForTimeout(ASKED_AFTER_MS);
  const seen = await look(page);
  if (!seen || hasStood(seen, before)) return false;
  return isChangingAt(page, { seen, since: now(page) }, until);
}

/** Waits, `REST_LIMIT_MS` at most, until `field` stands where it stood a step of `page`'s time before. While a smooth scroll is still taking it there, `focus()` would end the scroll and leave the field at the window's edge. */
async function comeToRest(page: Page, field: ElementHandle<Element>): Promise<void> {
  const until = now(page) + REST_LIMIT_MS;
  let before: string | null = null;
  let at = await placeAfterAStep(page, field);
  while (at !== before && now(page) < until) {
    before = at;
    at = await placeAfterAStep(page, field);
  }
}

async function placeAfterAStep(page: Page, field: ElementHandle<Element>): Promise<string | null> {
  await page.waitForTimeout(STEP_MS);
  return placeOf(field);
}

/** Where `field` is in the top window, so that a scroll of a page around its frame moves it. */
async function placeOf(field: ElementHandle<Element>): Promise<string | null> {
  try {
    return JSON.stringify(await field.boundingBox());
  } catch {
    return null;
  }
}

/** Whether `seen` is the page as it was `before`, with no image loading. */
function hasStood(seen: PageSeen, before: PageSeen | null): boolean {
  return !seen.isLoading && seen.markup === before?.markup;
}

async function look(page: Page): Promise<PageSeen | null> {
  try {
    return { markup: await page.evaluate(markupOf), isLoading: await page.locator("img").evaluateAll(isAnyLoading) };
  } catch {
    return null;
  }
}

/** Looks at `page` a step at a time until it has stood as in `last` for `QUIET_MS`; true where the time is `until` first. */
async function isChangingAt(page: Page, last: Standing, until: number): Promise<boolean> {
  let standing: Standing | null = last;
  while (standing && isUnsettled(page, standing)) {
    if (now(page) >= until) return true;
    standing = await oneStepOn(page, standing);
  }
  return false;
}

function isUnsettled(page: Page, { seen, since }: Standing): boolean {
  return seen.isLoading || now(page) - since < QUIET_MS;
}

async function oneStepOn(page: Page, last: Standing): Promise<Standing | null> {
  await page.waitForTimeout(STEP_MS);
  const seen = await look(page);
  return seen && { seen, since: seen.markup === last.seen.markup ? last.since : now(page) };
}

/** The markup of the document and of its open shadow roots. Runs in the page, so it takes nothing from this file. */
function markupOf(): string {
  const roots: ShadowRoot[] = [];
  let next: ParentNode[] = [document];
  while (next.length > 0) {
    next = next.flatMap((root) => [...root.querySelectorAll("*")].flatMap((element) => element.shadowRoot ?? []));
    roots.push(...(next as ShadowRoot[]));
  }
  return [document.documentElement.outerHTML, ...roots.map((root) => root.innerHTML)].join("");
}

/** Whether one of `images` is loading: a lazy one far out of view is not, until something scrolls to it. Runs in the page, so it takes nothing from this file. */
function isAnyLoading(images: Element[]): boolean {
  return (images as HTMLImageElement[]).some((image) => {
    if (image.complete || image.loading !== "lazy") return !image.complete;
    const { top, bottom, width, height } = image.getBoundingClientRect();
    return (width > 0 || height > 0) && bottom > -innerHeight && top < 2 * innerHeight;
  });
}
