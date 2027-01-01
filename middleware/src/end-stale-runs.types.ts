import type { Api } from "./rerun-no-runner.ts";

/** The repository a run's head is in. */
export type Head = { full_name: string; owner: { login: string; }; };

/** An unfinished run of a workflow, as far as a sweep reads it. */
export type Run = { id: number; name: string; path: string; event: string; head_sha: string; head_branch: string; head_repository: Head | null; created_at: string; run_started_at: string; html_url: string; };

/** A place in a merge queue. `headCommit` is null where GitHub has built no commit for it yet. */
export type Entry = { headCommit: { oid: string; } | null; pullRequest: { number: number; }; };

export type Pull = { created_at: string; state: "open" | "closed"; closed_at: string | null; head: { ref: string; repo: { full_name: string; } | null; }; };

/** The REST API of the repository, and the one thing only GraphQL says: what is in a branch's merge queue. */
export type Github = Api & { mergeQueue: (branch: string) => Promise<unknown>; };

export type QueueAnswer = { errors?: { message: string; }[]; data?: { repository?: { mergeQueue?: { entries: { pageInfo: { hasNextPage: boolean; }; nodes: Entry[]; }; }; }; }; };

export type Stale = { run: Run; reason: string; };

export type Act = (github: Github, run: Run) => Promise<string>;

export type Outcome = { line: string; failed: boolean; };

/** The queues read so far in one sweep. */
export type Lookup = { github: Github; queues: Map<string, Entry[]>; };

export type Target = { repository: string; token: string; request: typeof fetch; };

export type SweepOptions = { dryRun?: boolean; };

export type Fake = { github: Github; cancelled: number[]; reads: string[]; };

export type Asked = { url: string; body: string; };

export type Recorder = { asked: Asked[]; request: typeof fetch; };

export type FakeState = { runs: Run[]; entries?: Entry[]; pulls?: Pull[]; queueAnswer?: unknown; broken?: RegExp; refused?: { id: number; message: string; }; };
