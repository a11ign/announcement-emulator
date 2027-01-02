import type { Recorder } from "../recording/recorder.ts";
import type { Engine } from "./engine.types.ts";
import type { EndReason, NavigateOptions, Ownership, Readiness, SessionPage, Timeouts } from "./session.types.ts";
import type { EventStream } from "./stream.ts";

/** The browser of a session: one that Foresay started, or one that somebody else launches. */
export interface SessionBrowser {
  readonly owns: Readonly<Ownership>;
  /** Why the browser ended, or the part of it that is watched, once it has. That ends the session, as `endReason` says. One that somebody else launches never does. */
  readonly exited: Promise<string>;
  /** Why the session ends where `exited` resolves; without it, `browser-closed`. */
  endReason?: () => EndReason | undefined;
  /**
   * For a browser the engine put something in that goes on after the session: the engine is ended before the session's last event, so that what it could not take
   * out is said ahead of it, and this is then told whether the engine ended badly.
   */
  afterDetach?: (isEngineLost: boolean) => void;
  pages: () => SessionPage[];
  /** The address of the page the engine numbers `id`, where it is known. */
  urlOf: (id: number) => string | null;
  navigate: (url: string, options: NavigateOptions, ending: AbortSignal) => Promise<void>;
  openPage: (ending: AbortSignal) => Promise<SessionPage>;
  /** The session is ending, as `reason` says, and its engine is about to be stopped. */
  leave?: (reason: EndReason) => void;
  /** Ends what is owned of the browser, killing it if it has not ended within `ms`. */
  close: (ms: number) => Promise<void>;
}

export interface SessionParts {
  id: string;
  engine: Engine;
  browser: SessionBrowser;
  ready: Readiness;
  stream: EventStream;
  timeouts: Timeouts;
  recorder?: Pick<Recorder, "drained" | "finish" | "moved">;
}
