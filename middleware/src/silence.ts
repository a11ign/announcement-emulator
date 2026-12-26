import { ANNOTATION } from "./label.ts";
import { LAG_MS, type Output, type Window } from "./format.ts";
import type { RuntimeRecord } from "./runtime.ts";

/** What the runtime heard of one page (predictor/page_events.py `hear`): the keys and focus moves the page's script told it, with the time of the first event or tree the page gave. */
export interface Heard { page: number; t: number | null; url: string | null; keys: number; focusMoves: number }

/** The part of a Playwright step that this file reads: its title, what it was called with, and the steps inside it. */
export interface StepLike { title?: string; category?: string; params?: unknown; steps?: readonly StepLike[] }

export type SilenceCause = "unheard" | "untold";

/** What a test that is nearly silent says of itself (the JSON attachment's `nearlySilent`). */
export interface NearlySilent { cause: SilenceCause; keysPressed: number; keysHeard: number; focusMovesHeard: number; focusMovesPredicted: number }

/** At least this many presses with none heard, or `MANY_PRESSES` with fewer than half heard: the page's events did not reach the runtime. */
const SOME_PRESSES = 3;
const MANY_PRESSES = 10;
/** At least this many focus moves heard, and fewer than `TOLD_SHARE` of them told or lost: the runtime heard the page and told almost none of it. */
const MANY_FOCUS_MOVES = 10;
const TOLD_SHARE = 0.2;

/** `Press "Tab"` (Playwright 1.65 and 1.66, for `keyboard.press` and `locator.press`), and the older `keyboard.press(Tab)`. `Type`, `Key down` and `Key up` are not presses, so the count is a lower bound. */
const PRESS_TITLE = /^(?:Press\b|(?:keyboard|locator|page|frameLocator)\.press\()/;

/**
 * How many keys a test pressed, from its Playwright steps and not from anything the page or the runtime kept: those are what is lost when the page's events are. A press with steps inside it is counted once, and
 * the steps inside a step that is no press (a `test.step`, a helper's) are counted. A step is a press by its title; its `params.key`, where Playwright gives one, is a string.
 */
export function keysPressed(steps: readonly StepLike[] | undefined): number {
  let count = 0;
  for (const step of steps ?? []) {
    const key = (step.params as { key?: unknown } | undefined)?.key;
    if (typeof step.title === "string" && PRESS_TITLE.test(step.title) && (key === undefined || typeof key === "string")) count += 1;
    else count += keysPressed(step.steps);
  }
  return count;
}

/** The entries of `heard` that each window owns, by the rule `assign` gives a page: the window that holds the page's first time, with the lag after it. An entry with no time belongs to none. */
export function assignHeard(heard: readonly Heard[], windows: readonly Window[]): Map<Window, Heard[]> {
  const byWindow = new Map<Window, Heard[]>(windows.map((w) => [w, []]));
  for (const entry of heard) {
    const t = entry.t;
    if (typeof t !== "number") continue;
    const owner = windows.filter((w) => t >= w.start && t <= w.end + LAG_MS).sort((a, b) => b.start - a.start)[0];
    if (owner) byWindow.get(owner)!.push(entry);
  }
  return byWindow;
}

/** What one test is judged by. */
export interface Judgement {
  window: Window;
  /** The test result's steps, nested ones inside them. */
  steps: readonly StepLike[] | undefined;
  /** The records `assign` gave the test (no `start` records). */
  records: readonly RuntimeRecord[];
  /** The runtime's own count for the test's pages: `undefined` from a runtime that gives none (a bundle of before). */
  heard: readonly Heard[] | undefined;
  /** Every record of the worker's runtime, `start` ones too: the runtime reaching the browser during the test is one way it reached a page. */
  workerRecords: readonly RuntimeRecord[];
  runtimeFailed: boolean;
}

/**
 * Whether a test's prediction is nearly silent: the test pressed keys that the runtime did not hear (`unheard`), or the runtime heard the page's focus moves and told almost none of them (`untold`; a move
 * that is in `lostEvents` is told as lost). The page's own counts cannot vouch for themselves, since a deaf page counts nothing, so the presses come from Playwright's steps.
 * A page that keeps the focus in one place on purpose raises neither: its keys are heard, and it reports no focus moves.
 * A test is judged only when the runtime reached a page during it, said how much it heard, and did not fail; otherwise nothing is said, as before.
 */
export function judge({ window, steps, records, heard, workerRecords, runtimeFailed }: Judgement): NearlySilent | null {
  if (runtimeFailed || heard === undefined) return null;
  const startedInWindow = workerRecords.some((r) => r.kind === "start" && r.what === "devtools" && r.t >= window.start && r.t <= window.end + LAG_MS);
  if (!startedInWindow && !heard.length) return null;      // a record of another page that came within the lag is no sign that a page of this test reached the runtime
  const pressed = keysPressed(steps);
  const keysHeard = heard.reduce((sum, h) => sum + h.keys, 0);
  const focusMovesHeard = heard.reduce((sum, h) => sum + h.focusMoves, 0);
  const told = records.filter((r) => r.kind === "speech" && r.cause === "focus").length;
  const lost = records.filter((r) => r.kind === "lost" && r.event === "focusin").length;
  const found = { keysPressed: pressed, keysHeard, focusMovesHeard, focusMovesPredicted: told };
  if ((pressed >= SOME_PRESSES && keysHeard === 0) || (pressed >= MANY_PRESSES && keysHeard < pressed / 2)) return { cause: "unheard", ...found };
  if (focusMovesHeard >= MANY_FOCUS_MOVES && told + lost < TOLD_SHARE * focusMovesHeard) return { cause: "untold", ...found };
  return null;
}

const count = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

/** What a reader is told, in the text, the annotation and the terminal: what is missing and what to do, and not that the page has nothing to announce. */
export function nearlySilentMessage(n: NearlySilent): string {
  const middle = n.cause === "unheard"
    ? `The test pressed ${count(n.keysPressed, "key", "keys")} and Foresay heard ${n.keysHeard} of them`
    : `The page reported ${count(n.focusMovesHeard, "focus move", "focus moves")} and Foresay predicted speech for ${n.focusMovesPredicted} of them`;
  return `this prediction is nearly silent. ${middle}, so what NVDA would say is mostly missing here. Do not read this as a page with nothing to announce; run the test again.`;
}

/** A test's output with a warning of Foresay's own: a line directly under `test:`, so that it is read first, and `field` in the JSON. The test's result is not changed: Foresay is advisory, and a fault of its own is not the page's. */
export function withWarning(output: Output, w: Window, message: string, field: Record<string, unknown>): Output {
  const head = `test: ${w.title}\n`;
  const at = output.text.indexOf(head);
  const after = at < 0 ? 0 : at + head.length;
  return { ...output, text: `${output.text.slice(0, after)}WARNING: ${message}\n${output.text.slice(after)}`, json: { ...output.json, ...field } };
}

export const withNearlySilent = (output: Output, w: Window, n: NearlySilent): Output => withWarning(output, w, nearlySilentMessage(n), { nearlySilent: n });

/** The annotation of a nearly silent test: of the type the flags have, and not counted among them, which are about the page and not about Foresay. */
export const nearlySilentAnnotation = (n: NearlySilent) => ({ type: ANNOTATION, description: `nearly-silent: ${nearlySilentMessage(n)}` });
