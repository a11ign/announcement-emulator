/**
 * Playback of a recording's stored predictions, or new predictions from its engine rows with the installed engine. The rows reach the engine only once the whole file is
 * checked, in a folder of this process's alone. A transcript of speech cannot give new predictions, and none is made from one.
 */
import { closeSync, openSync, writeSync } from "node:fs";
import { join } from "node:path";

import type { RuntimeRecord } from "../runtime.types.ts";
import { ForesayError } from "../session/errors.ts";
import { draftOf } from "../session/events.ts";
import { provenanceOf } from "../session/provenance.ts";
import type { SessionEvent } from "../session/session.types.ts";
import { bundleOf, LIMITS } from "../session/settings.ts";
import { EventStream } from "../session/stream.ts";
import { INPUT_VERSION } from "./format.ts";
import { MODE } from "./name.ts";
import { privateFolder } from "./private-folder.ts";
import { readRecording, readWith } from "./reader.ts";
import type { Recording } from "./recording.types.ts";
import type { Remade, Replayed, ReplayOptions } from "./replay.types.ts";
import { runEngine } from "./run-engine.ts";

const RECORD_AGAIN = "Record it again with `foresay record <address> --output <file> --with-input`";

/** The recording at `path` played back, or run again where `options` say `recompute`. */
export async function replayRecording(path: string, options: ReplayOptions = {}): Promise<Replayed> {
  if (options.recompute) return await recomputed(path, options);
  return { ...(await readRecording(path)), predictions: "stored", recomputedWith: null };
}

async function recomputed(path: string, options: ReplayOptions): Promise<Replayed> {
  const folder = privateFolder();
  try {
    return await recomputedIn(folder.path, path, options);
  } finally {
    folder.remove();
  }
}

/** The recording at `path` run again as `options` say, with the engine's files in `folder`. */
async function recomputedIn(folder: string, path: string, options: ReplayOptions): Promise<Replayed> {
  const input = join(folder, "input.jsonl");
  const recording = await copied(path, input);
  mustRunAgain(path, recording);
  const bundle = bundleOf(options);
  const records = await runEngine(bundle, input, join(folder, "output.json"));
  return { ...recording, ...remade({ recording, records, bundle }), predictions: "recomputed" };
}

/** Reads the recording at `path`, its engine rows into the file at `input`. */
async function copied(path: string, input: string): Promise<Recording> {
  const file = openSync(input, "wx", MODE);
  try {
    return await readWith(path, (row) => { writeSync(file, `${JSON.stringify(row)}\n`); });
  } finally {
    closeSync(file);
  }
}

const unsupported = (path: string, reason: string): ForesayError => new ForesayError("recording-unsupported", `${path} cannot be run again: ${reason}`);

/** Refuses the recording at `path` where its `header` or its `end` says that the installed engine cannot run it. */
function mustRunAgain(path: string, { header, end }: Recording): void {
  if (header.level === "events") throw unsupported(path, `it holds what was predicted and not what the engine was told, and speech cannot be made from speech. ${RECORD_AGAIN}`);
  if (header.inputVersion !== INPUT_VERSION) throw unsupported(path, `its engine rows are of version ${header.inputVersion}, and this package's engine reads version ${INPUT_VERSION}`);
  if (end.incomplete.includes("input-lost")) throw unsupported(path, `not all of what the engine was told is in it. ${RECORD_AGAIN}`);
}

/**
 * The events of `records`, behind one that says which engine of `bundle` made them. A record that names no address is given the one its page had then in
 * `recording`.
 */
function remade({ recording, records, bundle }: Remade): Pick<Replayed, "events" | "recomputedWith"> {
  const { header, events } = recording;
  const stream = new EventStream(events[0]?.session ?? "", { ...LIMITS, history: Infinity });
  stream.browserIs(header.browserBuild);
  const provenance = provenanceOf({ bundle, flags: [], build: header.browserBuild, viewport: header.viewport });
  stream.emit({ kind: "session", ...provenance });
  const byPage = addressed(events);
  for (const record of records) emit(stream, record, byPage);
  return { events: stream.history(), recomputedWith: provenance.engine };
}

/** The events of `events` that name an address, by their page. */
function addressed(events: SessionEvent[]): Map<number, SessionEvent[]> {
  const byPage = new Map<number, SessionEvent[]>();
  for (const event of events) if (event.page?.url) add(byPage, event.page.id, event);
  return byPage;
}

function add(byPage: Map<number, SessionEvent[]>, page: number, event: SessionEvent): void {
  const there = byPage.get(page);
  if (there) there.push(event);
  else byPage.set(page, [event]);
}

/** Tells `record` on `stream`, its address from `byPage` where it has none. */
function emit(stream: EventStream, record: RuntimeRecord, byPage: Map<number, SessionEvent[]>): void {
  stream.emit(draftOf(record, (page) => addressAt(byPage.get(page) ?? [], record.t)));
}

/** The address of a page at `time`, by the events `there` of it. */
function addressAt(there: SessionEvent[], time: number): string | null {
  let found = there[0];
  for (const event of there) if (event.t <= time) found = event;
  return found?.page?.url ?? null;
}
