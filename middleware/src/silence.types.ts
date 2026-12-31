import type { Window } from "./format.types.ts";
import type { RuntimeRecord } from "./runtime.types.ts";

/** What the runtime heard of one page (predictor/page_events.py `hear`): the keys and focus moves the page's script told it, with the time of the first event or tree the page gave. */
export interface Heard { page: number; t: number | null; url: string | null; keys: number; focusMoves: number; byKey?: Record<string, number>; }

/** The part of a Playwright step that this file reads: its title, what it was called with, and the steps inside it. */
export interface StepLike { title?: string; category?: string; params?: unknown; error?: unknown; steps?: readonly StepLike[]; }

export type SilenceCause = "unheard" | "untold";

/** What a test that is nearly silent says of itself (the JSON attachment's `nearlySilent`). */
export interface NearlySilent { cause: SilenceCause; keysPressed: number; keysHeard: number; focusMovesHeard: number; focusMovesPredicted: number; }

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

export type WithKey = { key?: unknown; };

export type HeardElsewhereTest = { window: Window; steps: readonly StepLike[] | undefined; };

export type ReachedAPageOptions = { heard: readonly Heard[]; };
