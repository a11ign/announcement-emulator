/** Work on a made clock, which it moves on with `advance`. */
export type Timed = (advance: (ms: number) => Promise<unknown>) => Promise<void>;

/** A line of the engine's that carries a record. */
export interface Said { rec: object; }
