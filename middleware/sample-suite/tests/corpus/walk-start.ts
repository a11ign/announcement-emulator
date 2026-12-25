import type { Page } from "@playwright/test";
import { calmPage } from "./as-captured.ts";
import { openPage } from "./open.ts";
import { waitForRedraw } from "./settle.ts";

// The state of the page a box's walk started from, where it is not the state the load left (A11-971). `agreement/capture_viewport.py` puts it on a page of the pages file where both passes of the fleet's records agree.
// `reloaded`: the worker's probes had changed the page (a feed that loads more when it is scrolled), so it loaded the page again before its Tab walk (screenreader-worker `walk-start-reload.ts`).
// `scrollY`: where the page was scrolled to when the box's sweeps had ended; 0 for a page that was loaded again. Nothing here knows about a screen reader.
export type WalkStart = { reloaded: boolean; scrollY: number };

export const SETTLE_MS = 2500;

/** Where the box loaded the page again, loads it again, waits where it is being drawn again (settle.ts) and calms it, as the worker does: no scroll pass and no Escape. Gives the page that holds it (another one where the browser crashed on the load). */
export async function loadAgainAsTheBoxDid(page: Page, address: string, walkStart?: WalkStart): Promise<Page> {
  if (!walkStart?.reloaded) return page;
  const { page: loaded } = await openPage(page, address);      // a navigation, as the worker's is, and not a reload, which would put the scroll back
  await waitForRedraw(loaded);      // as after the first load: a page may empty itself and draw again (18112)
  await calmPage(loaded);
  await loaded.waitForTimeout(SETTLE_MS);
  return loaded;
}
