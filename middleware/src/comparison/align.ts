/** Two sequences aligned by their longest common subsequence. */
import { ForesayError } from "../session/errors.ts";
import type { Aligned, Pair, Place } from "./comparison.types.ts";

/** The most cells the table of the part that differs may have: about 6,000 lines against 6,000, in 144 MB. */
export const MOST_CELLS = 36_000_000;

/** The steps that turn `before` into `after` with the most kept. What both start and end with takes no room in the table. */
export function aligned({ before, after }: Pair): Aligned[] {
  const head = sharedStart(before, after);
  const tail = sharedEnd(before.slice(head), after.slice(head));
  const middle = differing({ before: before.slice(head, before.length - tail), after: after.slice(head, after.length - tail) });
  return [
    ...Array.from({ length: head }, (_, at): Aligned => [at, at]),
    ...middle.map(([left, right]) => [left === null ? null : left + head, right === null ? null : right + head] as Aligned),
    ...Array.from({ length: tail }, (_, at): Aligned => [before.length - tail + at, after.length - tail + at]),
  ];
}

/** How many keys `one` and `other` start with alike. */
function sharedStart(one: string[], other: string[]): number {
  let count = 0;
  while (count < one.length && count < other.length && one[count] === other[count]) count += 1;
  return count;
}

/** How many keys `one` and `other` end with alike. */
function sharedEnd(one: string[], other: string[]): number {
  let count = 0;
  while (count < one.length && count < other.length && one.at(-1 - count) === other.at(-1 - count)) count += 1;
  return count;
}

/** `aligned` for a `pair` with no common start or end. */
function differing(pair: Pair): Aligned[] {
  const { before, after } = pair;
  const isOneSided = before.length === 0 || after.length === 0;
  if (!isOneSided && (before.length + 1) * (after.length + 1) > MOST_CELLS) throw new ForesayError("recording-incompatible", "a page of the two differs in too many lines to be compared");
  return walked(pair, isOneSided ? new Uint32Array(0) : lengths(pair));
}

/** For each pair of places in `pair`, how long the longest common subsequence of what follows them is. */
function lengths(pair: Pair): Uint32Array {
  const width = pair.after.length + 1;
  const table = new Uint32Array((pair.before.length + 1) * width);
  for (let left = pair.before.length - 1; left >= 0; left -= 1) {
    for (let right = pair.after.length - 1; right >= 0; right -= 1) table[left * width + right] = lengthAt(pair, table, [left, right]);
  }
  return table;
}

function lengthAt({ before, after }: Pair, table: Uint32Array, [left, right]: Place): number {
  const width = after.length + 1;
  const below = (left + 1) * width + right;
  if (before[left] === after[right]) return 1 + (table[below + 1] ?? 0);
  return Math.max(table[below] ?? 0, table[left * width + right + 1] ?? 0);
}

/** The steps of `pair` through `table` from the start; with an empty one, all of one side is left out and all of the other put in. */
function walked(pair: Pair, table: Uint32Array): Aligned[] {
  const steps: Aligned[] = [];
  let place: Place = [0, 0];
  while (place[0] < pair.before.length || place[1] < pair.after.length) {
    steps.push(stepAt(pair, table, place));
    place = past(place, steps.at(-1) as Aligned);
  }
  return steps;
}

/** The place after `step` from `place`. */
function past(place: Place, step: Aligned): Place {
  return [place[0] + (step[0] === null ? 0 : 1), place[1] + (step[1] === null ? 0 : 1)];
}

/** The step to take at `place` of `pair`: both sides where their keys are the same, else the side that keeps more of `table`, the first where neither does. */
function stepAt(pair: Pair, table: Uint32Array, place: Place): Aligned {
  const [left, right] = place;
  if (left >= pair.before.length) return [null, right];
  if (right >= pair.after.length) return [left, null];
  return inBoth(pair, table, place);
}

/** `stepAt` where neither side of `pair` is at its end at `place`, by `table`. */
function inBoth(pair: Pair, table: Uint32Array, place: Place): Aligned {
  const { before, after } = pair;
  const [left, right] = place;
  if (before[left] === after[right]) return [left, right];
  const width = after.length + 1;
  return (table[(left + 1) * width + right] ?? 0) >= (table[left * width + right + 1] ?? 0) ? [left, null] : [null, right];
}
