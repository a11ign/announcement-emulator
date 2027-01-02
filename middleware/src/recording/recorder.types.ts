import type { RecordingOptions } from "./recording.types.ts";

/** What of a launch's settings its recording needs. */
export interface RecorderSettings {
  recording: RecordingOptions;
  bundle: string;
  sweeps: boolean;
  headless: boolean;
}
