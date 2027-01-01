import type { ChildProcessWithoutNullStreams } from "node:child_process";

export interface Given {
  bundle: string;
  browser: string;
  engineStarted: () => { args: string[]; pid: number; };
  browserStarted: () => { args: string[]; pid: number; };
}

export interface CommandRun {
  child: ChildProcessWithoutNullStreams;
  out: string;
  err: string;
  ended: Promise<number>;
  profiles: () => string[];
}
