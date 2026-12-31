import type { SupportedVersions } from "./supported.types.ts";

export interface NotesInput {
  list: SupportedVersions;
  /** pins.env `NVDA_TAG`: the NVDA release whose source the prediction is built on. */
  nvda: string;
  /** The Edge version(s) the fleet readings behind a figure recorded (`figure` is the figure's path in the list), or none where they record none. */
  edgeOf: (figure: string) => string[];
}

export type Reading = { environment?: { browserVersion?: unknown; }; };
