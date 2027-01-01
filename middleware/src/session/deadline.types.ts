import type { ForesayErrorCode } from "./errors.types.ts";

export interface Bound {
  ms: number;
  code: ForesayErrorCode;
  /** What did not happen in time, as the message says it. */
  what: string;
  signal?: AbortSignal;
}
