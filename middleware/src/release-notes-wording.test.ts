/** The release's public notes are read by people outside the team, so they say what was measured in a reader's words (A11-847). */
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { readNotesInput, renderNotes } from "./release-notes.ts";

const REPOSITORY = fileURLToPath(new URL("../..", import.meta.url));
const INTERNAL_WORDS = [/\bfleet/i, /\bA11-\d+\b/i, /\bADR[ -]?\d*\b/i, /chairman/i, /\bthe owner\b/i, /\boracle\b/i, /\bceiling\b/i];
const notes = () => renderNotes(readNotesInput(REPOSITORY));

test("the Measured agreement section uses none of the team's internal words", () => {
  const section = notes();
  for (const word of INTERNAL_WORDS) assert.doesNotMatch(section, word);
});

test("the section says what was compared with, and what the last two columns hold", () => {
  const section = notes();
  assert.ok(section.includes("Agreement is the share of real NVDA announcements, recorded with Microsoft Edge on Windows, that the predicted speech matches, "));
  assert.ok(section.includes("\n| Chromium | Playwright | Tree source | Agreement | With disputed words counted | Units | Measured | Pages | Two NVDA readings agree on | Edge version |\n"));
  assert.ok(section.includes(`\n#### Agreement by build and tree source\n\nAgreement leaves out the announcements on which the two NVDA readings of a page disagreed, so it and "Two NVDA readings agree on" have different bases. "With disputed words counted" is the agreement with those announcements counted too.\n\n"Two NVDA readings agree on" is how often two NVDA readings of the same pages match each other. "Edge version" is the Microsoft Edge those readings were made with.\n\n| Chromium |`));
});

// A pending changeset's text is printed in the same notes as the section, above it.
test("no pending changeset calls the capture machines the fleet", () => {
  const directory = join(REPOSITORY, ".changeset");
  for (const name of readdirSync(directory).filter((file) => file.endsWith(".md"))) {
    assert.doesNotMatch(readFileSync(join(directory, name), "utf8"), /\bfleet/i, name);
  }
});
