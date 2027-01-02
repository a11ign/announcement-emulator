import type { Figure } from "./supported.ts";
import type { SupportedVersions } from "./supported.types.ts";

export interface NotesInput {
  list: SupportedVersions;
  /** pins.env `NVDA_TAG`: the NVDA release whose source the prediction is built on. */
  nvda: string;
  /** The Edge version(s) the fleet readings behind a figure recorded (`figure` is the figure's path in the list), or none where they record none. */
  edgeOf: (figure: string) => string[];
  /** The figure with the words two NVDA readings disagreed on counted too, or undefined where its round does not say. */
  disputedCountedOf: (figure: Figure) => number | undefined;
}

export type Reading = { environment?: { browserVersion?: unknown; }; };
