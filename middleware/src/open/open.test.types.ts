import type { ChildProcessWithoutNullStreams } from "node:child_process";

import type { Invocation } from "../session/stand-ins.types.ts";

export type Holds = () => boolean;

export interface Given {
  bundle: string;
  browser: string;
  engineStarted: () => Invocation;
  browserStarted: () => Invocation;
}

export interface CommandRun {
  child: ChildProcessWithoutNullStreams;
  out: string;
  err: string;
  ended: Promise<number>;
  profiles: () => string[];
}

/** What is run with something of the host taken away. */
export type Check = () => void;
