import type { DrainStats, RuntimeOptions, RuntimeRecord } from "../runtime.types.ts";
import type { ForesayError } from "./errors.ts";

/** What a test runner asks of its engine beside what a session does. With `log`, all the engine's stderr goes into that file and none of it to this process's. */
export type RunnerOptions = Pick<RuntimeOptions, "verify" | "followNvdaFocus" | "scrollAsNvda" | "log">;

export interface EngineOptions extends RunnerOptions {
  bundle: string;
  /** How the engine finds its browser: its mark, and its profile folder. */
  browserArgs: string[];
  sweeps: boolean;
  /** The session is recorded: typed text is masked, and with `input` the engine keeps what it is told in that file. */
  recording?: { input: string | null; };
  onRecord: (record: RuntimeRecord) => void;
  /** It has booted: told as its greeting is read, ahead of any record that came with it. */
  onReady?: () => void;
  /** The engine's listener is in the page of `target`, which it numbers `page`. */
  onPage: (target: string, page: number) => void;
  /** The page it numbers `page` has closed. */
  onPageClosed?: (page: number) => void;
  /** What became of the one page the engine is attached to, where `browserArgs` name one (`--address`). */
  onScope?: (news: ScopeNews) => void;
}

/** A `scope` message of the engine's (runtime/scoped.py): what became of an attached page. */
export interface ScopeNews {
  state: string;
  url?: string;
  width?: number;
  height?: number;
  build?: string;
  flags?: string[];
}

/** What a session uses of an engine, and no more. */
export interface Engine {
  /** The engine has booted; rejects for one that ends first or speaks another protocol. */
  ready: Promise<void>;
  /** How long it took to boot, as its greeting said; 0 until then. */
  readonly bootMs: number;
  /** Why it is not running, in the words a test report uses; null while it runs, and for one that ended when it was told to. */
  readonly failure: string | null;
  /** Why it ended, once it has and all it wrote is read. */
  exited: Promise<string>;
  /** The totals of a drain, or null where the engine ended without answering it. */
  drain: () => Promise<DrainStats | null>;
  /** Asks it to end, and kills it if it has not within `ms`. */
  stop: (ms: number) => Promise<void>;
}

export type Answer = (stats: DrainStats | null) => void;

/** Settles `ready`: with no error the engine has booted. */
export type Greeting = (error: ForesayError | null) => void;
