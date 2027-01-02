import type { TestCase, TestResult } from "@playwright/test/reporter";

import type { Window } from "./format.types.ts";
import type { NearlySilent } from "./silence.types.ts";

export interface Worker {
  lost?: number; failedSweeps?: number; skippedSweeps?: number; failure?: string; bootMs?: number; heard?: { page: number; t: number | null; url: string | null; keys: number; focusMoves: number; byKey?: Record<string, number>; }[]; pressed?: number; tests?: number; records?: Record<string, unknown>[]; opened?: boolean; steps?: object[];
}

export type EndOfRunOptions = { scrollAsNvda?: boolean; };

export type Annotation = { type: string; description: string; };

export type Attachment = { name: string; body: Buffer; };

export type WithLostEvents = { lostEvents: number; };

export type WithSkippedSweeps = { skippedSweeps: number; };

export type WithFailure = { failure?: string; };

export type Run = { marks: string[]; };

export type WithRuntimes = { runtimes: { ready: Promise<unknown>; stop(): Promise<void>; }[]; };

export interface ReporterOptions {
  bundle: string; sweeps?: boolean; verify?: boolean; followNvdaFocus?: boolean; scrollAsNvda?: boolean;
}

export interface Seen {
  test: TestCase; result: TestResult; worker: number; window: Window;
}

/** What Foresay has to say of a test's own reading: that its browser was not reached, that part of it is missing, or that the test began before Foresay was listening, and by how much. */
export interface Gap {
  reached: boolean; nearly: NearlySilent | null; lateByMs: number | null;
}

export type LateStarted = { title: string; lateByMs: number; };

export type IsOfACallRecord = { kind?: unknown; trigger?: unknown; };

export type Silent = { title: string; nearly: NearlySilent; };

export type WriteOptions = { flagged: number; unassigned: number; unheardKeys: number; nearlySilent: number; browserNotReached: number; startedLate: number; };
