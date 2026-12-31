export type Noting = Record<symbol, (() => number[]) | undefined>;

export type Call = (...passed: unknown[]) => unknown;

export type Timer = "setInterval" | "setTimeout" | "clearInterval" | "clearTimeout";

export type Turning = { waitedMs: number; capped: boolean; };

export type WrapApply = (target: Call, self: unknown, given: unknown[]) => unknown;

export type WaitForTurningOptions = { capMs?: number; };

export type LookResult = { periods: number[]; parsing: boolean; origin: number | undefined; sinceLoadMs: number; shown: string; };
