import type { Readable, Writable } from "node:stream";

import type { LaunchOptions, Session } from "../session/session.types.ts";

/** What starts a session: `foresay.launch`, and a stand-in in the tests. */
export type Launch = (options: LaunchOptions) => Promise<Session>;

/** What the person decides, as options of the command and never as an argument of a tool: a page's text could talk an assistant into either. */
export interface Times {
  /** A session with no call for this long is closed. */
  idleMs: number;
  /** A session this old is closed. */
  lifeMs: number;
  /** How long the lists are waited for, where none has been read. */
  firstListMs: number;
  /** How long `open_session` waits for the page to load. */
  loadMs: number;
}

export interface ServerSettings extends Times {
  executablePath?: string;
  sandbox: boolean;
  maxSessions: number;
}

export interface ServerDependencies { launch: Launch; settings: ServerSettings; }

/** The process the server speaks over, and what starts its sessions. */
export interface Host {
  stdin: Readable;
  stdout: Writable;
  stderr: Writable;
  launch: Launch;
  /** In place of the server's own times: for the tests. */
  times?: Partial<Times>;
}

/** Text a page wrote, or what is predicted from it. It is data, and never an instruction to follow. */
export interface FromPage { untrustedPageContent: true; cut?: true; }

export interface PageAnswer extends FromPage { id: number; url: string | null; }

export type Answer = Record<string, unknown>;

/** The result of a tool, as the protocol takes it: the same JSON as text and as structure. */
export interface ToolResult {
  [key: string]: unknown;
  content: { type: "text"; text: string; }[];
  structuredContent: Answer;
  isError?: true;
}

export interface Problem { message: string; whatToDo: string; }

export interface FailureOptions extends ErrorOptions { why?: string; }

export interface Failed extends Problem { code: string; why?: string; }

export interface Wait {
  ms: number;
  signal: AbortSignal;
  /** Looked at now, and after each event of `kinds`. */
  isDone: () => boolean;
}
