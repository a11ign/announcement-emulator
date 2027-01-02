import type { PageChoice } from "../attach/endpoint.types.ts";

export type ForesayErrorCode =
  | "engine-missing" | "engine-failed" | "engine-timeout" | "engine-protocol" | "engine-exited"
  | "browser-missing" | "browser-failed" | "browser-sandbox" | "browser-timeout" | "browser-closed"
  | "page-timeout" | "cancelled" | "closed" | "not-managed" | "navigation-failed" | "navigation-timeout"
  | "endpoint-not-local" | "endpoint-failed" | "page-ambiguous" | "page-missing"
  | "unsupported-schema" | "invalid-event"
  | "recording-exists" | "recording-failed" | "recording-invalid" | "recording-unsupported" | "recording-incompatible";

export interface ForesayErrorOptions extends ErrorOptions { pages?: PageChoice[]; }
