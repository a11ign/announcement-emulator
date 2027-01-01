import type { RuntimeRecord } from "../runtime.types.ts";
import { ForesayError } from "./errors.ts";
import type { DetailsOf, Fields, UrlOf } from "./events.types.ts";
import type { Draft, EventDetails, EventKind, EventPage, GapReason, SessionEvent } from "./session.types.ts";

/** The version of the event schema. A field may be added to it; a change to one that is there makes the next version. */
export const EVENT_SCHEMA_VERSION = 1;

/** Every kind of event there is, for a consumer that listens to all of them. */
export const EVENT_KINDS: readonly EventKind[] = ["session", "status", "speech", "list", "flag", "observation", "gap", "error"];
const KINDS = new Set<string>(EVENT_KINDS);

/** The causes of speech whose time is the tree's, which the engine reads; every other cause is an event of the page's, at the page's time. */
const ENGINE_DATED_CAUSES = new Set(["load", "state"]);

/** How the engine says that a sweep was tried and failed, and was not merely left out. */
const FAILED_SWEEP = "the sweep failed";

const PREDICTED = new Set(["speech", "list", "flag"]);

const text = (value: unknown, otherwise = ""): string => (typeof value === "string" ? value : otherwise);
const object = (value: unknown): Fields => (value && typeof value === "object" ? value as Fields : {});
const strings = (value: unknown): string[] => (Array.isArray(value) ? value as string[] : []);

const gap = (reason: GapReason, detail: unknown): EventDetails => ({ kind: "gap", reason, detail: text(detail) });

const DETAILS: Partial<Record<string, DetailsOf>> = {
  speech: (r) => ({ kind: "speech", text: text(r.text), utterances: strings(r.utterances), cause: text(r.cause) }),
  sweep: (r) => ({ kind: "list", lists: object(r.lists), counts: object(r.counts) }),
  flag: (r) => ({ kind: "flag", flag: text(r.flag), detail: text(r.detail) }),
  lost: (r) => gap("lost-event", r.cause),
  "sweep-skipped": (r) => gap(text(r.reason).startsWith(FAILED_SWEEP) ? "sweep-failed" : "sweep-skipped", r.reason),
  error: (r) => ({ kind: "error", where: text(r.where, "engine"), message: text(r.message) }),
  start: () => ({ kind: "status", status: "browser-reached" }),
};

const observation: DetailsOf = (r) => ({ kind: "observation", what: text(r.what, r.kind), ...(typeof r.text === "string" && { text: r.text }) });

/**
 * The event that `record` of the engine makes, but for what the stream gives it (`v`, `session`, `seq`, `browser`). `urlOf` gives the address of a page whose record
 * names none.
 */
export function draftOf(record: RuntimeRecord, urlOf: UrlOf): Draft {
  const details = (DETAILS[record.kind] ?? observation)(record);
  const trigger = text(record.trigger) || text(record.cause);
  const prediction = PREDICTED.has(details.kind) ? "predicted" : "none";
  const dated = typeof record.t === "number" ? { t: record.t } : {};
  return { ...details, ...dated, ...(trigger && { trigger }), clock: clockOf(record), page: pageOf(record, urlOf), prediction, source: record };
}

/** Which clock dated `record`: speech and the other things a page did carry the page's time. */
function clockOf(record: RuntimeRecord): "page" | "engine" {
  if (record.kind === "start" || record.kind === "error") return "engine";
  return ENGINE_DATED_CAUSES.has(text(record.cause)) ? "engine" : "page";
}

function pageOf(record: RuntimeRecord, urlOf: UrlOf): EventPage | null {
  return typeof record.page === "number" ? { id: record.page, url: text(record.url) || urlOf(record.page) } : null;
}

/**
 * An event read back from `input`, a line of JSON or an object. Fields this version does not know are kept, and a kind it does not know is handed on marked
 * `unknown`. A higher `v` is refused (`unsupported-schema`): what its fields mean is not known here.
 */
export function parseEvent(input: unknown): SessionEvent {
  const event = object(typeof input === "string" ? parsed(input) : input);
  const version = numberedVersion(event);
  if (version > EVENT_SCHEMA_VERSION) throw new ForesayError("unsupported-schema", `this event is of schema version ${version}, and this package reads up to ${EVENT_SCHEMA_VERSION}`);
  return (KINDS.has(event.kind as string) ? event : { ...event, unknown: true }) as unknown as SessionEvent;
}

function numberedVersion({ v: version, kind, seq }: Fields): number {
  if (typeof version === "number" && typeof kind === "string" && typeof seq === "number") return version;
  throw new ForesayError("invalid-event", "not a session event: it has no numbered `v` and `seq`, or no `kind`");
}

function parsed(line: string): unknown {
  try {
    return JSON.parse(line);
  } catch (error) {
    throw new ForesayError("invalid-event", "not a line of JSON", { cause: error });
  }
}
