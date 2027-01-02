import type { Engine, EngineOptions, RunnerOptions } from "../engine.types.ts";
import type { LiveSession } from "../session.ts";
import type { ExpectedSession, Limits, Provenance, Readiness, Timeouts } from "../session.types.ts";
import type { EventStream } from "../stream.ts";
import type { ExpectedBrowser } from "./expected-browser.ts";

export interface ExpectSettings {
  bundle: string;
  sweeps: boolean;
  profiles: string;
  signal?: AbortSignal;
  limits: Limits;
  timeouts: Timeouts;
  /** What only a test worker's engine is asked for. */
  runner?: RunnerOptions;
}

/** What the engine of a session with somebody else's browser is made for. */
export interface EngineFor { mark: string; browser: ExpectedBrowser; onReady: EngineOptions["onReady"]; onRecord: EngineOptions["onRecord"]; }

/** What the three stages of such a session, or of one attached to a page, are waited for with; `close` ends the session, and `unreached` is said where the browser is not reached. */
export interface Stages {
  settings: Pick<ExpectSettings, "timeouts" | "signal">;
  unreached: string;
  engine: Engine;
  browser: Pick<ExpectedBrowser, "reached" | "listening">;
  stream: EventStream;
  close: Close;
}

export type ObservingSession = LiveSession & Pick<ExpectedSession, "launchArgs">;

/** What is waited for after the stage before it. */
export type Stage = () => Promise<void>;

/** Ends the session. */
export type Close = () => Promise<void>;

/** Whether a wait that failed ends the session. */
export type Ending = () => boolean;

export type ProvenanceFor = (build: string | null) => Provenance;

export interface Observing { session: ObservingSession; ready: Readiness; engine: Engine; }
