import type { IncompleteReason, SessionEvent, SessionViewport } from "../session/session.types.ts";

/** What a launch is asked to keep of its session. */
export interface RecordingOptions {
  /** The file to write, which must not be there yet. */
  path: string;
  /** Keep what the engine was told as well, which is what new predictions can be made from. */
  withInput?: boolean;
  /** Replace a file that is at `path`. */
  overwrite?: boolean;
}

/** The first line of a recording: what made it. */
export interface RecordingHeader {
  format: "foresay-recording";
  v: 1;
  eventSchema: number;
  package: string;
  engine: string | null;
  nvda: string | null;
  browserBuild: string | null;
  viewport: SessionViewport | null;
  options: { sweeps: boolean; headless: boolean; };
  level: "events" | "events+input";
  /** The version of the engine's rows, where it holds them. */
  inputVersion: number | null;
  /** The engine ran with its mask of typed text on. It does not say that all was masked: `fullyMasked` of the end line does. */
  typedTextMasked: true;
  label: string;
}

/** Why a recording does not hold all of its session. */
export type RecordingGap = IncompleteReason | "not-drained" | "limit-reached" | "event-refused" | "input-lost";

/** The last line of a recording. A file with none was cut short. */
export interface RecordingEnd {
  events: number;
  input: number;
  complete: boolean;
  incomplete: RecordingGap[];
  ended: string;
  /** False where a field that was typed into could not be read, so that what it holds may not be masked. */
  fullyMasked: boolean;
}

export interface Recording { header: RecordingHeader; events: SessionEvent[]; end: RecordingEnd; }

/** One line after the header. */
export type Row =
  | { row: "event"; event: Record<string, unknown>; }
  | { row: "input"; input: Record<string, unknown>; }
  | { row: "end"; end: Record<string, unknown>; };

/** How much one file may hold, unpacked: a reader refuses more, so a writer writes no more. */
export interface Limits { bytes: number; lineBytes: number; rows: number; depth: number; /** In all the events, which a reader holds in memory. */ values: number; }
