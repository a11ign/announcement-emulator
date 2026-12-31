import type { TestResult } from "@playwright/test/reporter";

export type Sweep = { trigger?: string; lists?: Record<string, unknown>; census?: Record<string, number>; };

export type Attached = Pick<TestResult, "attachments">;

export type Failing = Pick<TestResult, "status" | "errors">;

export type Listed = { address: string; number?: number; };

export type WithSample = { sample: { address: string; number?: number; }[]; };

export type Seen = { result: TestResult; page: number | undefined; };

export type Memory = { overLimit?: unknown; peak?: { copy?: { mb: number; }; }; };

export type WithSweeps = { sweeps?: Sweep[]; };

export type WithReached = { reached?: string; };
