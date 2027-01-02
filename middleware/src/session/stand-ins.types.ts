import type { ChildProcess } from "node:child_process";

import type { LaunchOptions, Session } from "./session.types.ts";

export interface Behaviours { engine?: Behaviour; browser?: Behaviour; }

export interface Asked { method: string; params: Record<string, unknown>; sessionId?: string; }

export type Work = (session: Session) => Promise<void>;

export type Unnamed = () => Promise<void>;

export type Restore = () => void;

/** What a stand-in engine or browser is told to do. */
export interface Behaviour {
  protocol?: number;
  /** Lines the engine writes once it has greeted. */
  afterReady?: unknown[];
  dies?: string;
  isSilent?: boolean;
  neverReaches?: boolean;
  neverListens?: boolean;
  neverDrains?: boolean;
  /** How long it takes to answer a drain. */
  drainDelayMs?: number;
  /** It ends once it has greeted and said its lines. */
  exitsAfterReady?: boolean;
  /** Lines the engine writes when it is told to quit, before it ends. */
  onQuit?: unknown[];
  /** It does not end when told to, nor at the end of its stdin. */
  ignoresQuit?: boolean;
  diesOnDrain?: boolean;
  onDrain?: unknown[][];
  drains?: Partial<Record<string, number>>[];
  /** How many of its pages the engine says it listens in. */
  pages?: number;
  /** Rows the engine keeps in the file `AE_RECORD` names, where it names one. */
  input?: unknown[];
  /** Lines the engine writes to stderr. */
  diagnostics?: string[];
  /** The browser ends as it starts and says nothing. */
  diesSilently?: boolean;
  /** The browser says something that is no message. */
  garbles?: boolean;
  /** The browser starts a helper that stays on and holds its stderr. */
  leavesHelper?: boolean;
  /** The browser starts a process in its group that writes into the profile after the browser has ended. */
  leavesWriter?: boolean;
}

/** How a stand-in was started. */
export interface Invocation { pid: number; args: string[]; kept?: string; meta?: string; }

export interface StandIns {
  options: LaunchOptions;
  engine: () => Invocation;
  browser: () => Invocation;
  asked: () => Asked[];
}

/** A stand-in browser run by hand, and the folder it keeps its files in. */
export type StandInBrowser = { folder: string; browser: ChildProcess };
