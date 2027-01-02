import type { RuntimeRecord } from "../runtime.types.ts";
import type { Recording } from "./recording.types.ts";

export interface ReplayOptions {
  /** Run the recording's engine rows with the installed engine, in place of playing back what was predicted then. */
  recompute?: boolean;
  /** An unpacked runtime bundle, in place of the installed one. */
  bundle?: string;
}

export interface Replayed extends Recording {
  predictions: "stored" | "recomputed";
  /** The commit of the engine that made recomputed predictions; null where its bundle names none. */
  recomputedWith: string | null;
}

/** What new events are made of. */
export interface Remade { recording: Recording; records: RuntimeRecord[]; bundle: string; }
