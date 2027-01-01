import type { LaunchOptions, Session } from "./session.types.ts";

export interface Behaviours { engine?: Behaviour; browser?: Behaviour; }

export interface Asked { method: string; params: Record<string, unknown>; }

export type Work = (session: Session) => Promise<void>;

export type Unnamed = () => Promise<void>;

export type Restore = () => void;

/** What a stand-in engine or browser is told to do. */
export interface Behaviour {
  protocol?: number;
  dies?: string;
  isSilent?: boolean;
  neverReaches?: boolean;
  neverListens?: boolean;
  neverDrains?: boolean;
  diesOnDrain?: boolean;
  onDrain?: unknown[][];
  drains?: Partial<Record<string, number>>[];
  /** How many of its pages the engine says it listens in. */
  pages?: number;
  /** The browser says something that is no message. */
  garbles?: boolean;
  /** The browser starts a helper that stays on and holds its stderr. */
  leavesHelper?: boolean;
}

/** How a stand-in was started. */
export interface Invocation { pid: number; args: string[]; }

export interface StandIns {
  options: LaunchOptions;
  engine: () => Invocation;
  browser: () => Invocation;
  asked: () => Asked[];
}
