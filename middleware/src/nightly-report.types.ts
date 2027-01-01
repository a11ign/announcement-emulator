export type Night = { repository: string; workflow: string; sha: string; runUrl: string; job: string; };

export type GreenRuns = { workflow_runs: { head_sha: string; }[]; };

export type Commit = { commit: { message: string; }; };

export type Change = { number: string; title: string; };
