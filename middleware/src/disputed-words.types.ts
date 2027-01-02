import type { Figure } from "./supported.ts";

/** A made-up figure and the repository root its folder is under, as the test makes one. */
export interface MadeFigure { root: string; figure: Figure; }

/** What a figure's `rates.json` says of it: the units of the figure, and the same with those two NVDA readings disagreed on counted too (absent in a round made before that rule). */
export interface Rates {
  headline?: { agreed: number; units: number; };
  headlineWithFleetDiffers?: { agreed: number; units: number; };
}
