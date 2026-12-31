export type Job = { if?: string; needs?: string | string[]; };

export type Workflow = { on?: { push?: { paths?: string[]; } | null; }; jobs?: Record<string, Job>; };

export type Run = { event: "push" | "workflow_dispatch"; branch: string; draft: boolean; };

export type Value = string | boolean;

export type ChainOperand = () => Value;
