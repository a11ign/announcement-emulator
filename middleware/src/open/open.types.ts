import type { ForesayError } from "../session/errors.ts";
import type { EventKind, EventOf, IncompleteReason, LaunchOptions, Session, SessionEvent } from "../session/session.types.ts";

export interface OpenArguments {
  url: string;
  browser?: string;
  lists: boolean;
  jsonl: boolean;
  /** What is handed to `foresay.launch`. */
  browsing: Pick<LaunchOptions, "headless" | "sandbox" | "sweeps" | "viewport" | "recording">;
}

export type CommandName = "open" | "record";

export interface RecordValues { output?: string; force?: boolean; "with-input"?: boolean; }

/** The command line of `open` or `record` as `parseArgs` reads it. */
export interface ParsedLine {
  values: RecordValues & { browser?: string; viewport?: string; headless?: boolean; lists?: boolean; jsonl?: boolean; "no-sandbox"?: boolean; "no-sweeps"?: boolean; };
  positionals: string[];
}

export type Parsed = { asked: OpenArguments; problem: null; } | { asked: null; problem: string; };

export interface Streams { stdout: NodeJS.WritableStream; stderr: NodeJS.WritableStream; }

export interface Output {
  /** A line on stdout; resolves once it is handed on. */
  write: (line: string) => Promise<void>;
  /** A line on stderr. */
  say: (line: string) => void;
  flush: () => Promise<void>;
}

export interface Stop {
  /** Aborted by the first signal, its reason the exit code. */
  first: AbortSignal;
  /** Aborted by a second one. */
  second: AbortSignal;
  readerGone: Ask;
  release: () => void;
}

export interface LinesOptions {
  /** When the first navigation began, from which times are counted. */
  start: number;
  /** Whether lists are printed in full. */
  lists: boolean;
  /** Whether what a blank page said before `start` is printed too: a page the session did not open is read, blank or not. */
  keepsBlank?: boolean;
}

/** Where the commands differ in how they drive a session. */
export interface Manner {
  /** What is done while the events are printed. It resolves only with an end of the session. */
  first: (opened: Opened) => Promise<Ending>;
  /** Since when, in words, nothing was predicted for a page that is said to be silent. */
  since: string;
  keepsBlank: boolean;
  /** The last line, once `session` is closed. */
  last: (session: Session) => string;
}

/** What a command does with its stop and its output, giving its exit code. */
export type Work = (command: Command) => Promise<number>;

/** A command's own lines of what it says first, and how it says a person ends it. */
export interface Announced { about: string[]; toEnd: string; }

export type Lines = (event: SessionEvent) => string[];

export type LineOf<K extends EventKind> = (event: EventOf<K>, options: LinesOptions) => string[];

export type LinesByKind = { [K in EventKind]?: LineOf<K> };

/** The address to say before an event's line: none, or one. */
export type NewPage = (event: SessionEvent) => string[];

export type Watched = Pick<Session, "pages">;

export interface WatchOptions {
  everyMs: number;
  /** How long after a page is first seen at an address the command says that nothing was predicted for it. */
  silentMs: number;
  onSilent: (url: string) => void;
}

export interface Watcher {
  /** Resolves when no page is open any more. */
  noPagesLeft: Promise<void>;
  /** Notes that something was predicted for the page of `event`. */
  heard: (event: SessionEvent) => void;
  stop: () => void;
}

/** Where a recording's outcome is said, and the exit code of the session it was of. */
export interface Recorded { output: Output; code: number; }

/** What the command has before it has a session. */
export interface Command { stop: Stop; output: Output; }

export interface Opened extends Command { session: Session; asked: Pick<OpenArguments, "lists" | "jsonl">; }

export type Release = () => void;

export interface PrintTo { output: Output; watcher: Watcher; }

/** Asks for the end, with the exit code it is to have. */
export type Ask = (code: number) => void;

/** What the command said of a stdout that failed, and the exit codes it asked for. */
export interface StdoutFailure { said: string; codes: number[]; }

export type Notify = () => void;

export type Ending =
  | { how: "stopped"; code: number; }
  | { how: "closed"; incomplete?: IncompleteReason[]; }
  | { how: "engine-exited"; }
  | { how: "failed"; error: ForesayError; };
