import type { Bounds } from "./open.types.ts";

/**
 * Where a box's walk started from (A11-971). `agreement/capture_viewport.py` puts it on a page of the pages file where both passes of the fleet's records agree.
 * The box's sweeps leave a page scrolled. Where its probes then pressed Tab before its walk, the walk starts where those Tabs left the page, which `agreement/earlier_probes.mjs` measures and writes as `scrollY`
 * (A11-1173). Its Tab walk starts there: a header that is shown only while the page is scrolled down is walked (18627). Nothing here knows about a screen reader.
 * `loadAgain`: every pass of the box loaded the page again before its Tab walk (screenreader-worker `walk-start-reload.ts`): a feed, which had added results while it was swept (A11-991), or any other page, whose history
 * then holds what it wrote there as it was read (A11-1188).
 * `reloaded`: any pass of the box loaded the page again before its Tab walk (A11-1149).
 */

export type WalkStart = { scrollY: number; loadAgain?: boolean; reloaded?: boolean; };

/** A page's walk start, with the wait after its second load where that is not `SETTLE_MS` (a paced walk's, moments.ts). */
export type SecondLoad = WalkStart & { settleMs?: number; };

/** How the second load of a page is made: `openPage`'s `watch`, and the wait once the page is calmed. */
export type SecondLoadBounds = Pick<Bounds, "watch"> & { settleMs: number; };

export type PlaceAfterProbesOptions = { sweptTo: number; earlierTabs: number[]; };
