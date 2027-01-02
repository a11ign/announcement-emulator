import type { Recorder } from "../recording/recorder.ts";
import type { Engine } from "./engine.types.ts";
import type { EndReason, NavigateOptions, Ownership, Readiness, SessionPage, Timeouts } from "./session.types.ts";
import type { EventStream } from "./stream.ts";

/** The browser of a session: one that Foresay started, or one that somebody else launches. */
export interface SessionBrowser {
  readonly owns: Readonly<Ownership>;
  /** Why an owned browser ended, once it has. One that is not owned never ends its session. */
  readonly exited: Promise<string>;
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
