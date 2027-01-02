import type { RecordingOptions } from "../recording/recording.types.ts";
import type { DrainStats, RuntimeRecord } from "../runtime.types.ts";
import type { Viewport } from "../viewport.types.ts";

export type EventKind = "session" | "status" | "speech" | "list" | "flag" | "observation" | "gap" | "error";

/** A page as an event names it: the engine's number for it, which is the same for the life of the page, and its address where that is known. */
export interface EventPage { id: number; url: string | null; }

/** What every event of version 1 carries. */
export interface EventBase {
  v: 1;
  session: string;
  /** From 1 with no holes: the order of delivery. */
  seq: number;
  /** Epoch milliseconds. It can go back: a late event keeps its own time, and says so in `late`. */
  t: number;
  /** Whose clock `t` was read from: the page's, or the engine's (where the runtime dated it, and for the session's own events). */
  clock: "page" | "engine";
  page: EventPage | null;
  /** What led to it, where that is known: a sweep's trigger, or the cause of speech. */
  trigger?: string;
  prediction: "predicted" | "none";
  /** The browser's build, once the browser has said it. */
  browser: string | null;
  late?: true;
  /** The engine's own record, unchanged. Its fields are the engine's and are not stable between versions. */
  source?: RuntimeRecord;
}

export interface Provenance {
  package: string;
  engine: string | null;
  nvda: string | null;
  browserBuild: string | null;
  flags: string[];
  agreement: string;
  viewport: SessionViewport | null;
  label: string;
  /** What is limited in what is heard, of a page that was open before the session (`connect`). */
  limitations?: string[];
}

/** The size pages are laid out at, and whether it is the size the agreement was measured at. */
export interface SessionViewport extends Viewport { measured: boolean; }

export type StatusName = "engine-ready" | "browser-ready" | "page-ready" | "browser-reached" | "closed";

export type EndReason = "closed" | "engine-exited" | "browser-closed" | "page-closed";

export type GapReason = "lost-event" | "sweep-skipped" | "sweep-failed" | "dropped" | "engine-exited" | "window-opened" | "reconnected";

export type EventDetails =
  | ({ kind: "session" } & Provenance)
  | { kind: "status"; status: StatusName; reason?: EndReason; incomplete?: IncompleteReason[]; }
  | { kind: "speech"; text: string; utterances: string[]; cause: string; }
  | { kind: "list"; lists: Record<string, unknown>; counts: Record<string, unknown>; }
  | { kind: "flag"; flag: string; detail: string; }
  | { kind: "observation"; what: string; text?: string; }
  | { kind: "gap"; reason: GapReason; detail?: string; count?: number; from?: number; to?: number; }
  | { kind: "error"; where: string; message: string; };

export type SessionEvent = EventBase & EventDetails & { unknown?: true; };

export type EventOf<K extends EventKind> = Extract<SessionEvent, { kind: K; }>;

/** What a part of the session hands to its stream of events, which numbers and dates it. */
export type Draft = EventDetails & Partial<Pick<EventBase, "t" | "clock" | "page" | "trigger" | "prediction" | "source">>;

export interface DrainResult {
  complete: boolean;
  incomplete: IncompleteReason[];
  counts: DrainCounts;
  /** The engine's own totals, unchanged; absent where it did not answer. Like an event's `source`, its fields are the engine's and are not stable between versions. */
  source?: DrainStats;
}

export type IncompleteReason = "timeout" | "engine-exited" | "lost-events" | "sweeps-skipped" | "sweeps-failed";

/** What the engine counted since the drain before this one. */
export type DrainCounts = Pick<DrainStats, "snapshots" | "keys" | "lostSnapshots" | "lostEvents" | "skippedSweeps"> & { failedSweeps: number; };

export interface SessionPage {
  id: number;
  url: string;
  /** Whether Foresay opened it, and so may navigate it. A page that a page opened is not. */
  managed: boolean;
}

/** What `close` ends: only what the session made. */
export interface Ownership { browser: boolean; profile: boolean; }

export interface Readiness {
  /** The engine has booted. */
  engine: Promise<void>;
  /** The engine has reached the browser and proven it to be this session's. */
  browser: Promise<void>;
  /** The first page's listener is in. */
  page: Promise<void>;
}

export interface NavigateOptions { page?: SessionPage | number; timeoutMs?: number; signal?: AbortSignal; }

export interface EventsOptions { since?: number; signal?: AbortSignal; }

export interface DrainOptions { timeoutMs?: number; }

export interface Limits {
  /** Events `history` keeps. */
  history: number;
  /** Events an iterator holds for a consumer that has not taken them. */
  queue: number;
}

export interface Timeouts {
  /** For each of the three stages of a start. */
  engine: number;
  browser: number;
  page: number;
  navigate: number;
  drain: number;
  /** For each process to end at a close, before it is killed. */
  close: number;
}

/** What every way of starting a session takes. */
export interface SessionOptions {
  /** Whether headings, links and the other lists are read. On by default. */
  sweeps?: boolean;
  /** An unpacked runtime bundle, in place of the installed one. */
  bundle?: string;
  /** Cancels the start, at whichever stage it is. */
  signal?: AbortSignal;
  limits?: Partial<Limits>;
  timeouts?: Partial<Timeouts>;
}

export interface LaunchOptions extends SessionOptions {
  browser?: "chromium";
  /** The Chrome, Chromium or Edge to start; else the one `FORESAY_BROWSER` names, or the first compatible one installed. */
  executablePath?: string;
  /** No window. The default is a window. */
  headless?: boolean;
  /** The browser's sandbox, on by default as the session opens any website. */
  sandbox?: boolean;
  /** The size pages are laid out at. Without a window the default is the size the agreement is measured at; with one, the window's own. */
  viewport?: Viewport;
  /** Keep the session in a file. What is typed into its pages is masked, in that file and in every event. */
  recording?: RecordingOptions;
}

export interface ExpectOptions extends SessionOptions {
  /** The folder Playwright makes its browser profiles in: the temporary folder of the process that launches the browser. The default is this process's. */
  profiles?: string;
}

/** A session that observes a browser somebody else launches. */
export interface ExpectedSession extends Session {
  /** The arguments to launch that browser with, as in `chromium.launch({ args: session.launchArgs })`. Without them it is not found and nothing is heard. */
  readonly launchArgs: string[];
}

export type EventListener<K extends EventKind> = (event: EventOf<K>) => void;

export type StopListening = () => void;

export interface Session {
  readonly id: string;
  readonly owns: Readonly<Ownership>;
  readonly ready: Readiness;
  navigate(url: string, options?: NavigateOptions): Promise<void>;
  pages(): SessionPage[];
  openPage(): Promise<SessionPage>;
  /** Calls `listener` for each event of `kind` from now on, as it comes; returns what stops that. */
  on<K extends EventKind>(kind: K, listener: EventListener<K>): StopListening;
  /** The events from now on, as `options` say: with `since`, first those the history still holds after that `seq`. */
  events(options?: EventsOptions): AsyncIterableIterator<SessionEvent>;
  history(): SessionEvent[];
  drain(options?: DrainOptions): Promise<DrainResult>;
  close(): Promise<void>;
}
