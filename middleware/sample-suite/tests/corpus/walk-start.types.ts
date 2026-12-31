/**
 * Where a box's walk started from (A11-971). `agreement/capture_viewport.py` puts it on a page of the pages file where both passes of the fleet's records agree.
 * The box's sweeps leave a page scrolled. Where its probes then pressed Tab before its walk, the walk starts where those Tabs left the page, which `agreement/earlier_probes.mjs` measures and writes as `scrollY`
 * (A11-1173). Its Tab walk starts there: a header that is shown only while the page is scrolled down is walked (18627). Nothing here knows about a screen reader.
 * `loadAgain`: the page is a feed, which had added results while the box swept it, and the box loaded it again before its Tab walk (screenreader-worker `walk-start-reload.ts`; A11-991).
 * `reloaded`: the box loaded the page again before its Tab walk, a feed or not (A11-1149).
 */

export type WalkStart = { scrollY: number; loadAgain?: boolean; reloaded?: boolean; };

export type PlaceAfterProbesOptions = { sweptTo: number; earlierTabs: number[]; };
