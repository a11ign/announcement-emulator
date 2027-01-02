import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { withDisputedCounted } from "./disputed-words.ts";
import type { MadeFigure, Rates } from "./disputed-words.types.ts";
import { readNotesInput, renderNotes } from "./release-notes.ts";

const REPOSITORY = fileURLToPath(new URL("../..", import.meta.url));

const counted = ({ root, figure }: MadeFigure) => withDisputedCounted(root, figure);

/** A figure of 100 units with an agreement of 90%, whose two readings' own agreement is over `readingUnits`, in a folder holding `rates`, if given. */
function aFigure(readingUnits: number, rates?: Rates): MadeFigure {
  const root = mkdtempSync(join(tmpdir(), "ae-disputed-"));
  mkdirSync(join(root, "round"));
  if (rates) writeFileSync(join(root, "round", "rates.json"), JSON.stringify(rates));
  return { root, figure: { agreement: 0.9, units: 100, date: "2026-10-26", figure: "round/", ceiling: { agreement: 0.96, units: readingUnits } } };
}

test("a round that says the rate with disputed words counted gives it", () => {
  assert.equal(counted(aFigure(104, { headlineWithFleetDiffers: { agreed: 91, units: 104 } })), 91 / 104);
});

test("a round that does not say, and compared the figure's units and no others, left nothing out", () => {
  assert.equal(counted(aFigure(100, {})), 0.9);
});

test("neither that field nor equal units, or no rates.json at all, gives no rate", () => {
  assert.equal(counted(aFigure(104, {})), undefined);
  assert.equal(counted(aFigure(100)), undefined);
});

test("this repository's notes give the 2026-12-17 rows with disputed words counted, beside Agreement", () => {
  const notes = renderNotes(readNotesInput(REPOSITORY));
  for (const row of [
    "160.0.8195.19 | 1.66.0 | devtools-linux | 94.3% | 92.0%", "160.0.8195.19 | 1.66.0 | devtools-macos | 88.2% | 85.7%",
    "159.0.8154.6 | 1.65.1, 1.65.2 | devtools-linux | 94.0% | 91.8%", "159.0.8154.6 | 1.65.1, 1.65.2 | devtools-macos | 87.4% | 85.0%",
  ]) assert.ok(notes.includes(`| ${row} |`), row);
});
