import type { RunnerOptions } from "../engine.types.ts";
import type { Session } from "../session.types.ts";

export interface WorkerOptions extends RunnerOptions {
  /** An unpacked runtime bundle. */
  bundle: string;
  /** What the worker's browser is launched with, as `browserArgs(mark)` gives it. */
  mark: string;
  /** The folder Playwright makes its browser profiles in. The default is this process's temporary folder. */
  profiles?: string;
  /** Whether headings, links and the other lists are read. On by default. */
  sweeps?: boolean;
}

/** The session of a test worker: it hears the worker's browsers, one after another, and no part of it rejects for an engine that fails. */
export interface WorkerSession extends Pick<Session, "ready" | "on" | "drain" | "close"> {
  /** How long the engine took to boot; 0 until it has. */
  readonly bootMs: number;
  /** Why the engine is not running, in the words a test report uses; null while it runs. */
  readonly failure: string | null;
}
