/**
 * Two recordings compared: their pages are aligned by path, and within each page the speech, the flags and each list are aligned by what led to a line and by its
 * words. Times are not compared. Two recordings that were not made the same way are refused (`recording-incompatible`).
 */
import type { Recording, RecordingHeader } from "../recording/recording.types.ts";
import { ForesayError } from "../session/errors.ts";
import { aligned } from "./align.ts";
import type { ComparedPage, ComparedSide, Comparison, Difference, Line, PredictedPage, Sequences, Trait } from "./comparison.types.ts";
import { pagesOf } from "./pages.ts";

const sizeOf = ({ viewport }: RecordingHeader): string => (viewport ? `${viewport.width}x${viewport.height}` : "the window's own size");

/** What two recordings must have in common, each by what says it and what it is called. */
const SAME: Trait[] = [
  ["recording format version", (header) => String(header.v)],
  ["viewport", sizeOf],
  ["lists", ({ options }) => (options.sweeps ? "read" : "not read (--no-sweeps)")],
];

/** What `after` predicts that `before` does not, what it leaves out, and what it says at another place. */
export function compareRecordings(before: Recording, after: Recording): Comparison {
  mustCompare(before.header, after.header);
  const [first, second] = [pagesOf(before.events), pagesOf(after.events)];
  const steps = aligned({ before: first.map((page) => page.path), after: second.map((page) => page.path) });
  const pages = steps.map(([left, right]) => comparedPage(first[left ?? -1], second[right ?? -1])).filter((page) => page.differences.length > 0);
  const count = (change: Difference["change"]): number => pages.reduce((sum, page) => sum + page.differences.filter((each) => each.change === change).length, 0);
  return { before: sideOf(before, first), after: sideOf(after, second), pages, added: count("added"), omitted: count("omitted"), moved: count("moved") };
}

function mustCompare(before: RecordingHeader, after: RecordingHeader): void {
  for (const [what, of] of SAME) {
    const [one, other] = [of(before), of(after)];
    if (one !== other) throw new ForesayError("recording-incompatible", `the two recordings cannot be compared: ${what} is ${one} in the first and ${other} in the second`);
  }
}

function sideOf({ header, end }: Recording, pages: PredictedPage[]): ComparedSide {
  const sites = pages.filter(({ url }) => URL.canParse(url) && new URL(url).host).map(({ url }) => new URL(url).origin);
  return { header, end, sites: [...new Set(sites)], lines: pages.reduce((sum, page) => sum + page.lines.length, 0) };
}

/** The differences of one load of a page, `before` and `after`, which one of the two may not have. */
function comparedPage(before: PredictedPage | undefined, after: PredictedPage | undefined): ComparedPage {
  const path = before?.path ?? after?.path ?? "";
  const one = bySequence(before?.lines ?? []), other = bySequence(after?.lines ?? []);
  const sequences = [...new Set([...one.keys(), ...other.keys()])];
  return { path, in: sidesOf(before, after), differences: sequences.flatMap((name) => differences({ before: one.get(name) ?? [], after: other.get(name) ?? [] })) };
}

/** Which recordings have the page, of `before` and `after`. */
function sidesOf(before: PredictedPage | undefined, after: PredictedPage | undefined): ComparedPage["in"] {
  if (before && after) return "both";
  return before ? "before" : "after";
}

function bySequence(lines: Line[]): Map<string, Line[]> {
  const found = new Map<string, Line[]>();
  for (const line of lines) {
    const there = found.get(line.sequence);
    if (there) there.push(line);
    else found.set(line.sequence, [line]);
  }
  return found;
}

const keyOf = ({ action, text }: Line): string => JSON.stringify([action, text]);

/** What differs between one sequence of a page, `before`, and the same one of the other recording, `after`. A line left out at one place and put in at another is one move. */
function differences({ before, after }: Sequences): Difference[] {
  const steps = aligned({ before: before.map((line) => keyOf(line)), after: after.map((line) => keyOf(line)) });
  const left = steps.filter(([, right]) => right === null).map(([at]) => before[at ?? -1] as Line);
  const put = steps.filter(([at]) => at === null).map(([, right]) => after[right ?? -1] as Line);
  const leftByWords = new Map<string, number>();
  for (const { text } of left) leftByWords.set(text, (leftByWords.get(text) ?? 0) + 1);
  const moved = new Map<string, number>();
  const putIn = put.map(({ cause, text }): Difference => ({ change: taken(leftByWords, text) ? counted(moved, text) : "added", cause, text }));
  const leftOut = left.filter(({ text }) => !taken(moved, text)).map(({ cause, text }): Difference => ({ change: "omitted", cause, text }));
  return [...leftOut, ...putIn];
}

/** Takes one of `words` from `counts`, where there is one. */
function taken(counts: Map<string, number>, words: string): boolean {
  const there = counts.get(words) ?? 0;
  if (there > 0) counts.set(words, there - 1);
  return there > 0;
}

function counted(moved: Map<string, number>, words: string): "moved" {
  moved.set(words, (moved.get(words) ?? 0) + 1);
  return "moved";
}
