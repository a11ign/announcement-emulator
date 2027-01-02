import type { Server } from "node:http";

import type { Moments } from "../corpus/moments.types.ts";

/** What a made page told: the step, the page's age in ms and what it showed. */
export type Note = { page: string; step: string; age: number; shown: string; };

export type Serving = { server: Server; origin: string; notes: Note[]; loads: string[]; };

/** A made page's entry of the pages file, with the ages its walk is to keep. */
export type Made = { name: string; moments: Required<Omit<Moments, "reloadedBeforeEscape" | "asks" | "starts" | "reads">> & Pick<Moments, "reloadedBeforeEscape" | "asks" | "starts" | "reads">; };

/** One walk of the made `pages`: `clock` is `AE_PAGE_CLOCK`, `holdsMoments` says whether the pages file holds the ages, and `from` is the suite that reads them, this one where none is named. */
export type Reading = { clock: string; pages: Made[]; holdsMoments: boolean; from?: string; };

/** What a made page shows at an `age` of it, in ms. */
export type ShownAt = (age: number) => string | undefined;

/** The walks of the same pages with their ages and without. */
export type Both = { paced: Serving; unpaced: Serving; };
