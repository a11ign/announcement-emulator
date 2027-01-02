import type { Recorder } from "../recording/recorder.ts";
import type { RecordingOptions } from "../recording/recording.types.ts";
import type { Viewport } from "../viewport.types.ts";
import type { Chromium } from "./chromium.ts";
import type { Engine, EngineOptions } from "./engine.types.ts";
import type { ForesayErrorCode } from "./errors.types.ts";
import type { Pages } from "./pages.ts";
import type { LiveSession } from "./session.ts";
import type { Limits, Timeouts } from "./session.types.ts";
import type { EventStream } from "./stream.ts";

export interface Settings {
  executable: string;
  bundle: string;
  headless: boolean;
  sandbox: boolean;
  sweeps: boolean;
  recording?: RecordingOptions;
  signal?: AbortSignal;
  viewport: Viewport | null;
  limits: Limits;
  timeouts: Timeouts;
}

/** What is made of a session before its processes. */
export interface Made { id: string; stream: EventStream; recorder?: Recorder; }

export interface Started {
  session: LiveSession;
  engine: Engine;
  chromium: Chromium;
  pages: Pages;
  stream: EventStream;
  /** The engine has reached the browser and proven it to be this session's. */
  proven: Promise<unknown>;
  recorder?: Recorder;
}

/** One stage of a start: what is waited for, how long, and what is said where it is not reached. */
export interface Stage<T> { work: Promise<T>; ms: number; code: ForesayErrorCode; what: string; }

export interface Facts {
  bundle: string;
  build: string | null;
  flags: string[];
  viewport: Viewport | null;
}

/** What the engine of a session is made for. */
export interface EngineFor { mark: string; chromium: Chromium; pages: Pages; recorder?: Recorder; onReady: EngineOptions["onReady"]; onRecord: EngineOptions["onRecord"]; }

export interface Found { build: string | null; first: string; }
