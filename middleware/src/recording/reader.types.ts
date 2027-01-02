import type { SessionEvent } from "../session/session.types.ts";
import type { RecordingEnd, RecordingHeader } from "./recording.types.ts";

export type InputSink = (row: Record<string, unknown>) => void;

/** What has been read of the recording at `path` so far. */
export interface Reading {
  path: string;
  header: RecordingHeader | null;
  events: SessionEvent[];
  /** How many values the events hold so far. */
  values: number;
  /** The engine rows so far. */
  input: number;
  end: RecordingEnd | null;
  onInput: InputSink;
}
