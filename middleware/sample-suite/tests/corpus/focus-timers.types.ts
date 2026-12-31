export type Timer = "setTimeout" | "clearTimeout" | "clearInterval";

export type Call = (...passed: unknown[]) => unknown;

export type WrapApply = (target: Call, self: unknown, given: unknown[]) => unknown;
