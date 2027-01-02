import type { Api, Comment, Job, Pull, Run } from "./rerun-no-runner.ts";

export type Recorded = { run: Run; jobs: Job[]; annotations: Record<string, { message: string; }[]>; pulls: Pull[]; };

export type Fixtures = { noRunner: Recorded; realFailure: Recorded; mixed: Recorded; cancelledByNewerRun: { job: Job; annotations: { message: string; }[]; }; };

export type Fake = { api: Api; reads: string[]; writes: { path: string; body?: unknown; }[]; comments: Comment[]; };

export type FakeOver = { comments?: Comment[]; current?: Partial<Run>; broken?: number; later?: Partial<Run>[]; };

export type WithBody = { body: string; };

export type BadJob = Job & { noRunner: boolean; };

export type Decision = { action: "ignore" | "leave" | "wait" | "rerun"; reason: string; } |
{ action: "say"; kind: "mixed" | "gave-up"; reason: string; comment: string; };

export type SweepResult = { lines: string[]; failed: boolean; };

export type WithDryRun = { dryRun: boolean; };

export type How = { pull?: Pull; dryRun: boolean; };

export type WithWorkflowRuns = { workflow_runs: Run[]; };

export type SaySaid = { action: "say"; };

export type ConsideredResult = { decision: Decision; pull?: Pull; };

export type WithMessage = { message: string; };

export type KeptRuns = { api: Api; runs: string[]; };
