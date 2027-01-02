/**
 * The recording of a launched session. It hears every event on the stream itself, not through an iterator, which drops events when its queue is full. The header is
 * written once the session has said where it comes from, the engine's rows are copied in after the engine has ended, and the file then gets its end line and its name.
 */
import { join } from "node:path";

import { LABEL } from "../label.ts";
import { ForesayError } from "../session/errors.ts";
import { EVENT_KINDS, EVENT_SCHEMA_VERSION } from "../session/events.ts";
import type { DrainResult, EventOf, SessionEvent, StopListening } from "../session/session.types.ts";
import type { EventStream } from "../session/stream.ts";
import { Addresses } from "./addresses.ts";
import { FORMAT, FORMAT_VERSION, INPUT_VERSION } from "./format.ts";
import { copyInput } from "./input.ts";
import { mustMask } from "./masking.ts";
import { privateFolder } from "./private-folder.ts";
import type { PrivateFolder } from "./private-folder.types.ts";
import type { RecorderSettings } from "./recorder.types.ts";
import type { RecordingEnd, RecordingGap, RecordingHeader } from "./recording.types.ts";
import { RecordingFile } from "./writer.ts";

export class Recorder {
  /** Where the engine is to keep what it is told, where that was asked for. */
  readonly input: string | null;
  private readonly settings: RecorderSettings;
  private readonly stream: EventStream;
  private readonly file: RecordingFile;
  private readonly folder: PrivateFolder | null;
  private readonly addresses = new Addresses();
  private readonly gaps = new Set<RecordingGap>();
  private readonly stops: StopListening[];
  /** Events heard before the header could be written. */
  private held: SessionEvent[] | null = [];
  private events = 0;
  private rows = 0;
  /** A drain was answered as complete, and nothing was predicted since. */
  private isDrained = false;
  private isFullyMasked = true;
  private ended: string | null = null;
  private isOver = false;

  /** Hears `stream` from now on, and opens the file of `settings`, or refuses before anything is started: a runtime that cannot mask, or a file that cannot be written. */
  constructor(settings: RecorderSettings, stream: EventStream) {
    mustMask(settings.bundle);
    this.settings = settings;
    this.stream = stream;
    this.file = new RecordingFile(settings.recording, (error) => this.fail(error));
    this.folder = settings.recording.withInput ? folderFor(this.file) : null;
    this.input = this.folder && join(this.folder.path, "input.jsonl");
    this.stops = EVENT_KINDS.map((kind) => stream.on(kind, (event) => this.hear(event as SessionEvent)));
  }

  /** What a drain of the session answered: whether it was `complete`, and why where it was `incomplete`. */
  drained({ complete, incomplete }: DrainResult): void {
    this.isDrained = complete;
    for (const reason of incomplete) this.gaps.add(reason);
  }

  private hear(event: SessionEvent): void {
    this.note(event);
    if (!this.held) this.write(event);
    else if (event.kind === "session") this.begin(event);
    else this.held.push(event);
  }

  /** What `event` says about how whole the recording is. */
  private note(event: SessionEvent): void {
    if (event.kind !== "status") this.moved();
    if (event.kind === "error" && event.where === "input") this.gaps.add("input-lost");
    if (event.kind === "error" && event.where === "mask") this.isFullyMasked = false;
    if (event.kind === "status" && event.status === "closed") this.ended = event.reason ?? "closed";
    if (event.kind === "gap" && event.reason === "engine-exited") this.gaps.add("engine-exited");
  }

  /** Something happened, or was asked for, that the last drain does not cover. */
  moved(): void {
    if (this.ended === null) this.isDrained = false;
  }

  private begin(session: EventOf<"session">): void {
    const early = this.held ?? [];
    this.held = null;
    this.file.header(this.headerOf(session));
    for (const event of [...early, session]) this.write(event);
  }

  private headerOf({ package: version, engine, nvda, browserBuild, viewport }: EventOf<"session">): RecordingHeader {
    const { sweeps, headless, recording } = this.settings;
    const level = recording.withInput ? { level: "events+input" as const, inputVersion: INPUT_VERSION } : { level: "events" as const, inputVersion: null };
    const made = { format: FORMAT, v: FORMAT_VERSION, eventSchema: EVENT_SCHEMA_VERSION, package: version, engine, nvda, browserBuild, viewport } as const;
    return { ...made, options: { sweeps, headless }, ...level, typedTextMasking: true, label: LABEL };
  }

  private write(event: SessionEvent): void {
    const refusal = this.file.add({ row: "event", event: this.addresses.hide(event) as Record<string, unknown> });
    if (refusal) this.gaps.add(refusal);
    else this.events += 1;
  }

  /** Writes the rest and gives the file its name. To be called when the engine has ended. A failure is an `error` event, and no rejection. */
  async finish(): Promise<void> {
    if (this.isOver) return;
    if (this.held) this.abandon();
    else await this.finishBegun();
  }

  /** The session did not start: nothing is kept. */
  abandon(): void {
    if (this.isOver) return;
    this.over();
    this.file.discard();
    this.folder?.remove();
  }

  private async finishBegun(): Promise<void> {
    try {
      await this.keep();
    } catch (error) {
      this.lose(error as ForesayError);
    } finally {
      this.folder?.remove();
    }
  }

  private async keep(): Promise<void> {
    if (this.input) await this.addInput(this.input);
    this.over();
    this.file.add({ row: "end", end: { ...this.end() } });
    await this.file.keep();
  }

  private async addInput(path: string): Promise<void> {
    const { rows, isWhole } = await copyInput(path, (row) => this.file.add({ row: "input", input: this.addresses.hide(row) as Record<string, unknown> }) === null);
    this.rows = rows;
    if (!isWhole) this.gaps.add("input-lost");
  }

  private end(): RecordingEnd {
    const gaps: RecordingGap[] = this.isDrained || this.gaps.size > 0 ? [...this.gaps] : ["not-drained"];
    return { events: this.events, input: this.rows, complete: gaps.length === 0, incomplete: gaps, ended: this.ended ?? "closed", fullyMasked: this.isFullyMasked };
  }

  private over(): void {
    this.isOver = true;
    for (const stop of this.stops) stop();
  }

  /** A write that failed with `error`, a full disk say: the recording ends here and the session goes on. */
  private fail(error: Error): void {
    if (this.isOver) return;
    this.abandon();
    this.tell(error);
  }

  /** The end could not be written, as `error` says. The `.part` file is kept only where the name was taken, as it is then whole. */
  private lose(error: ForesayError): void {
    this.over();
    if (error.code !== "recording-exists") this.file.discard();
    this.tell(error);
  }

  private tell(error: Error): void {
    const message = `the recording was not written: ${error.message.replace(/^foresay: /, "")}`;
    this.stream.emit({ kind: "error", where: "recording", message });
  }
}

/** The folder for the engine's rows of the recording in `file`, which is removed where there can be no folder. */
function folderFor(file: RecordingFile): PrivateFolder {
  try {
    return privateFolder();
  } catch (error) {
    throw withoutFolder(file, error as Error);
  }
}

function withoutFolder(file: RecordingFile, error: Error): ForesayError {
  file.discard();
  return new ForesayError("recording-failed", `no private folder could be made for the engine's rows: ${error.message}`, { cause: error });
}
