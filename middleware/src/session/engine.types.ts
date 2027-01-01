import type { DrainStats, RuntimeRecord } from "../runtime.types.ts";
import type { ForesayError } from "./errors.ts";

export interface EngineOptions {
  bundle: string;
  /** How the engine finds its browser: its mark, and its profile folder. */
  browserArgs: string[];
  sweeps: boolean;
  onRecord: (record: RuntimeRecord) => void;
  /** It has booted: told as its greeting is read, ahead of any record that came with it. */
  onReady?: () => void;
  /** The engine's listener is in the page of `target`, which it numbers `page`. */
  onPage: (target: string, page: number) => void;
  /** The page it numbers `page` has closed. */
  onPageClosed?: (page: number) => void;
}

/** What a session uses of an engine, and no more. */
export interface Engine {
  /** The engine has booted; rejects for one that ends first or speaks another protocol. */
  ready: Promise<void>;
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
