import type { Limits, Timeouts } from "./session.types.ts";

/** What the `options` of a `connect` come to. */
export interface ConnectSettings {
  bundle: string;
  sweeps: boolean;
  signal?: AbortSignal;
  limits: Limits;
  timeouts: Timeouts;
}
