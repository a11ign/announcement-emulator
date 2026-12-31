export type WithTurns = { turns: () => number; };

export type AfterEachWaitThen = (waits: number) => Promise<unknown>;

export type Evaluate = (...passed: unknown[]) => Promise<unknown>;
