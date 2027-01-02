import { expectBrowser } from "./session/expect/expect.ts";
import { launch } from "./session/launch.ts";

export { compareRecordings } from "./comparison/compare.ts";
export type { ComparedPage, ComparedSide, Comparison, Difference } from "./comparison/comparison.types.ts";
export { htmlReport } from "./html-report/report.ts";
export { LABEL } from "./label.ts";
export { readRecording } from "./recording/reader.ts";
export type { Recording, RecordingEnd, RecordingGap, RecordingHeader, RecordingOptions } from "./recording/recording.types.ts";
export { replayRecording } from "./recording/replay.ts";
export type { Replayed, ReplayOptions } from "./recording/replay.types.ts";
export { ForesayError } from "./session/errors.ts";
export type { ForesayErrorCode } from "./session/errors.types.ts";
export { EVENT_SCHEMA_VERSION, parseEvent } from "./session/events.ts";
export type { DrainCounts, DrainOptions, DrainResult, EndReason, EventBase, EventDetails, EventKind, EventListener, EventOf, EventPage, EventsOptions, ExpectedSession, ExpectOptions, GapReason, IncompleteReason, LaunchOptions, Limits, NavigateOptions, Ownership, Provenance, Readiness, Session, SessionEvent, SessionOptions, SessionPage, SessionViewport, StatusName, StopListening, Timeouts } from "./session/session.types.ts";
export { FLEET_VIEWPORT } from "./viewport.ts";
export type { Viewport } from "./viewport.types.ts";

/**
 * Foresay with no test runner. Nothing reachable from this entry imports Playwright, types included.
 * `await foresay.launch()` gives a `Session` with a browser of its own, and `await foresay.expectBrowser()` one that observes a browser the caller launches.
 */
export const foresay = { launch, expectBrowser };
