import type { Run } from "./rerun-no-runner.ts";
import type { TraceJob } from "./wait-for-trace.ts";

export type Row = "passed" | "stale" | "broken" | "running" | "norunner" | "cancelled" | "skipped" | "nolayout";

/** One look at GitHub: the head's runs and the newest one's jobs. An error is thrown by every request of that look. */
export type Seen = Error | { runs?: Run[]; jobs?: TraceJob[]; };

export type Verdict = { state: "pass" | "fail" | "wait"; reason: string; };

export type Clock = { now: () => number; sleep: (ms: number) => Promise<unknown>; };

export type WaitForTraceLog = (line: string) => void;

export type Answer = { workflow_runs: Run[]; };
