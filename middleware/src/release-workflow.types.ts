type Step = { id?: string; uses?: string; with?: Record<string, unknown>; run?: string; };
type Job = { if?: string; uses?: string; with?: Record<string, unknown>; needs?: string | string[]; outputs?: Record<string, string>; permissions?: Record<string, string>; concurrency?: { group?: string; "cancel-in-progress"?: boolean; }; strategy?: { matrix?: { include?: Record<string, unknown>[]; }; }; steps?: Step[]; };

export type Workflow = { on?: Record<string, { paths?: string[]; branches?: string[]; } | null>; permissions?: Record<string, string>; jobs?: Record<string, Job>; };

export type WithCron = { cron: string; };

export type WithSha256File = { sha256: string; file: string; };

export type WithBuilds = { builds: { chromium: string; playwright: string[]; }[]; };
