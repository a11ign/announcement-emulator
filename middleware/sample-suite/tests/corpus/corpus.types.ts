import type { Moments } from "./moments.types.ts";
import type { WalkStart } from "./walk-start.types.ts";

// The pages are the ones of ./pages.json, or of the file CORPUS_PAGES names: a list of `{ address }`, or select_pages.py's output (its `sample`). The steps below do not depend on which.
// A page may carry the `viewport` its fleet records say it was captured in (agreement/capture_viewport.py, A11-644): it is read at that size. One that carries none is read at the project's, which is Foresay's own default, the fleet's.
// Its `walkStart` is where the box's walk started from (walk-start.ts, A11-971): a page that carries none is walked from the top.

/** `moments`: the page's ages at the box's steps (moments.ts, A11-1230). */
export type Page = { address: string; viewport?: { width: number; height: number; }; walkStart?: WalkStart; moments?: Moments; };

export type Listed = { sample: Page[]; };

export type InOneStep = (walk: () => Promise<void>) => Promise<void>;
