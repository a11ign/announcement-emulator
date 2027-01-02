import type { Heard, RuntimeRecord } from "@a11ign/foresay/integration";

import type { Window } from "./format.types.ts";

/** The part of a Playwright step that this file reads: its title, what it was called with, and the steps inside it. */
export interface StepLike { title?: string; category?: string; startTime?: Date; params?: unknown; error?: unknown; steps?: readonly StepLike[]; }

export type SilenceCause = "unheard" | "untyped" | "untold";

/** What a test that is nearly silent says of itself (the JSON attachment's `nearlySilent`). */
export interface NearlySilent { cause: SilenceCause; keysPressed: number; keysHeard: number; focusMovesHeard: number; focusMovesPredicted: number; /** Said for `untyped` alone. */ charactersTyped?: number; }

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
  /** Whether characters were heard beyond what the test they are counted to typed (`heardElsewhere`): then no test can be said to be the one whose characters never came. */
  charactersElsewhere?: boolean;
}

export type WithKey = { key?: unknown; };

export type WithText = { text?: unknown; };

/** What `judge` found of a test, whatever the cause. */
export type Found = Pick<NearlySilent, "keysPressed" | "keysHeard" | "focusMovesHeard" | "focusMovesPredicted">;

export type Typing = { steps: readonly StepLike[] | undefined; heard: readonly Heard[]; isElsewhere: boolean | undefined; };

export type HeardElsewhereTest = { window: Window; steps: readonly StepLike[] | undefined; };

export type ReachedAPageOptions = { heard: readonly Heard[]; };
