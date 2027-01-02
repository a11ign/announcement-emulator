/**
 * The agreement of a figure with the words two NVDA readings disagreed on counted too (A11-1237). The figure leaves them out, and "Two NVDA readings agree on" counts them, so the two have different bases.
 * The number is read from the `rates.json` in the figure's own folder, never from the list.
 */
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

import type { Rates } from "./disputed-words.types.ts";
import type { Figure } from "./supported.ts";

/** The rate of `figure` with disputed words counted, as a fraction, read from its folder under the repository `root`. A round with no such field that compared the figure's units and no others left nothing out, so it is the figure itself. Undefined where neither holds. */
export function withDisputedCounted(root: string, figure: Figure): number | undefined {
  const file = join(root, figure.figure, "rates.json");
  if (!existsSync(file)) return undefined;
  const rates = JSON.parse(readFileSync(file, "utf8")) as Rates;
  const counted = rates.headlineWithFleetDiffers;
  if (counted) return counted.agreed / counted.units;
  return figure.ceiling?.units === figure.units ? figure.agreement : undefined;
}
