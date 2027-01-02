type Trigger = { paths?: string[]; types?: string[]; branches?: string[]; workflows?: string[]; } | null;

export type Step = { "continue-on-error"?: boolean; id?: string; if?: string; uses?: string; run?: string; env?: Record<string, string>; "working-directory"?: string; with?: { name?: string; identity?: string; "fetch-depth"?: number; }; };

export type Job = {
  "timeout-minutes"?: number | string; "continue-on-error"?: boolean; if?: string; needs?: string | string[]; uses?: string; "runs-on"?: string; permissions?: Record<string, string>; env?: Record<string, string>; concurrency?: Concurrency; steps?: Step[]; strategy?: { matrix?: string; }; };
type Concurrency = { group?: string; "cancel-in-progress"?: boolean | string; };

export type Workflow = { name?: string; on?: Record<string, Trigger>; concurrency?: Concurrency; jobs?: Record<string, Job>; };

export type Row = Record<string, string | boolean>;

export type Policy = { subject_pattern: string; claim_pattern: Record<string, string>; permissions: Record<string, string>; };

export type Claims = { sub: string; job_workflow_ref: string; event_name: string; };

export type WithInclude = { include: Row[]; };

export type BuildsOfResult = { platform: string; job: string; };

export type WithShard = { shard: number[]; };
export type Expressed = { shard: string; };

export type Narrowed = { if: string; needs: string[]; };

export type WithOutputs = { outputs: Record<string, string>; };

export type WithTextEnvironment = { env?: Record<string, string>; };

export type WithEnv = { env?: Record<string, number>; };

export type Strategy = { "max-parallel": number; matrix: { build: unknown[]; shard: number[]; }; };

export type WithMatrix = { "max-parallel": number; matrix: { shard: number[]; }; };

export type NamedExamOver = { ASKED?: string; BEFORE?: string; };

export type WithScripts = { scripts: Record<string, string>; };

export type Tsconfig = { include: string[]; };

export type PullRequestEventOver = { action?: string; draft?: boolean; head?: string; labelName?: string; baseChanged?: boolean; };

export type ReviewEventOver = { state?: string; base?: string; head?: string; draft?: boolean; };

export type WithOn = { on?: unknown; };

export type WithPermissions = { permissions?: unknown; };

export type WithName = { name?: string; };

export type WithDirectoryUse<T> = (directory: string) => T;

export type TraceRunsOver = { mode?: string; bundle?: string; draft?: boolean; cancelled?: boolean; };

export type StepShape = { name?: string; "continue-on-error"?: boolean; };

export type WithTimeout = { "timeout-minutes"?: number | string; };
