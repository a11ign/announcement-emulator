import type { TestResult } from "@playwright/test/reporter";

export type Result = Pick<TestResult, "status" | "errors" | "attachments">;

export type WithError = { error: string; };
