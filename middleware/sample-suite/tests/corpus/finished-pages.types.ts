export type Ended = { kind: "read"; } | { kind: "page"; } | { kind: "own-code"; error: string; at: string; };

export type WithOverLimit = { overLimit?: unknown; };
