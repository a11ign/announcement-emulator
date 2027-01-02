export type Check = (value: unknown) => boolean;

/** What is wrong with a value, or null. */
export type Problem = (value: unknown) => string | null;

export type Checks = Record<string, Check>;
