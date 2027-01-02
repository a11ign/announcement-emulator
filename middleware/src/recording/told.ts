/** What a person is told about a recording, wherever it is shown. */
import { isPrediction } from "../open/lines.ts";
import type { SessionEvent } from "../session/session.types.ts";
import type { Recording, RecordingEnd, RecordingGap } from "./recording.types.ts";

const GAPS: Record<RecordingGap, string> = {
  timeout: "the engine did not answer in time, so the last speech and the flags may be missing",
  "engine-exited": "the engine ended, so the last speech and the flags may be missing",
  "lost-events": "some events of the page were not told",
  "sweeps-skipped": "some lists were not read",
  "sweeps-failed": "some lists could not be read",
  "not-drained": "the session was not drained as it ended, so the last speech and the flags may be missing",
  "limit-reached": "it reached the size a recording may have, so the rest is not in it",
  "event-refused": "something predicted was not of the shape a recording holds, so it is not in it",
  "input-lost": "not all of what the engine was told is in it, so it cannot be run again",
};

export const NOT_MASKED = "! a field that was typed into could not be read, so what it holds may not be masked in this recording";

/** That `where` has no prediction, and what that does not mean. */
export const nothingIn = (where: string): string => `nothing was predicted in ${where}. That is not proof that NVDA would say nothing.`;

export const NOTHING = nothingIn("this recording");

/** What is said of the recording `recording`, at `path`, once it is written. */
export function written(path: string, recording: Recording): string[] {
  const how = recording.end.complete ? "complete" : "incomplete";
  return [`the recording is in ${path}, and is ${how}`, ...warnings(recording.end), ...silence(recording)];
}

/** What is wrong with a recording by its `end` line: nothing for one that is `complete` and `fullyMasked`, else what is `incomplete` or may show. */
export function warnings({ complete, incomplete, fullyMasked }: RecordingEnd): string[] {
  const missing = complete ? [] : [`! this recording is incomplete: ${incomplete.map((gap) => GAPS[gap] ?? "something is missing").join("; ")}`];
  return fullyMasked ? missing : [...missing, NOT_MASKED];
}

/** When the first page of `events` was opened, from which times are counted. */
export function startOf(events: SessionEvent[]): number {
  const opened = events.find((event) => event.page?.url && event.page.url !== "about:blank");
  return (opened ?? events[0])?.t ?? 0;
}

/** The line for a recording in whose `events` nothing is predicted. */
export function silence({ events }: Pick<Recording, "events">): string[] {
  return events.some((event) => isPrediction(event)) ? [] : [NOTHING];
}
