import type { Figure } from "./supported.ts";

/** What `rates.json` (agreement/round.py) and the by-shape table of `agreement.txt` say about a figure that the list also says, one line each where they differ. A figure a round did not write has neither and is not held to them. */
export interface Rates {
  pages: number; heldOut: boolean; headline: { agreed: number; units: number; }; ceiling: { agreed: number; units: number; }; shapes: Record<string, { agreed: number; units: number; lowConfidence: boolean; }>;
}

export type Round = Required<Pick<Figure, "population" | "ceiling" | "shapes">> & Figure;

export type Package = { files: string[]; };

/** What the headline rate was measured on: how many pages, whether they were held out (chosen and frozen before the emulator or the fleet read them), and the units compared, which are the units of the rate. */
export interface Population { pages: number; heldOut: boolean; units: number; }

/** The ceiling the oracle puts on the rate: the fleet against itself on the same pages and channels. Agreement above it cannot be told from the oracle's own noise. */
export interface Ceiling { agreement: number; units: number; }

/** The rate of one announcement shape (`"NAME + ROLE"`, the fleet's `q3/shapes.py`), over the units of that shape. `lowConfidence` is set when the list is filled (agreement/round.py), where the attribution shows the shape is weak. */
export interface ShapeFigure { agreement: number; units: number; lowConfidence: boolean; }

/** The figures an earlier round measured for a build, kept as the record when a later round measures the same build again (A11-612): the round's number and its figures by reading. The number is the one its folder `agreement-round-<n>` names; a production exam's folder names none, and its number is a fraction between two rounds (agreement/round.py `PRODUCTION_EXAM_ROUNDS`). */
export interface EarlierRound { round: number; measured: Record<string, Figure>; }

/**
 * A Chromium build with a measured agreement rate, and the Playwright versions that ship that build. The build is what was measured, so it is the key. `measured` is the latest round's figures and the only ones a run reads;
 * `earlier` is the record of the rounds before it, newest first, which nothing reads at run time and which a round never drops (agreement/round.py `fill_list`).
 */
export interface SupportedBuild { chromium: string; playwright: string[]; measured: Record<string, Figure>; earlier?: EarlierRound[]; }

export interface SupportedVersions { builds: SupportedBuild[]; }

/** The list the package ships, and what is wrong with it if it cannot be used: a missing or corrupt list is a broken package, and is said so (in the console, in `run.json` and in each report's sentence), not reported as a build that is merely not measured. */
export interface SupportedRead { list: SupportedVersions; error: string | null; }

/** What a report says about the agreement of the Chromium it ran in. */
export interface Agreement {
  /** The sentence the report carries. */
  line: string;
  measured: boolean;
  chromium: string | null;
  source: string;
  playwright?: string[];
  agreement?: number;
  units?: number;
  date?: string;
  figure?: string;
  population?: Population;
  ceiling?: Ceiling;
  shapes?: Record<string, ShapeFigure>;
}

/** What a measured rate says of one announcement, by its shape. */
export interface ShapeRate { shape: string; measured: boolean; agreement?: number; units?: number; lowConfidence?: boolean; }
