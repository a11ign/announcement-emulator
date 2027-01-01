import type { LaunchOptions, Session } from "./session.types.ts";

export interface Behaviours { engine?: Behaviour; browser?: Behaviour; }

export interface Asked { method: string; params: Record<string, unknown>; }

export type Work = (session: Session) => Promise<void>;

export type Unnamed = () => Promise<void>;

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
}

/** How a stand-in was started. */
export interface Invocation { pid: number; args: string[]; }

export interface StandIns {
  options: LaunchOptions;
  engine: () => Invocation;
  browser: () => Invocation;
  asked: () => Asked[];
}
