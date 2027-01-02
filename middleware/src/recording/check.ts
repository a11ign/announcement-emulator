/**
 * The shape of each line of a recording. A file is untrusted, so the reader refuses what does not fit, and the writer asks the same before it writes a line, so that it
 * never makes a file its reader refuses. A reason never quotes the file.
 */
import { evidenceFieldsIn } from "../evidence-fields.ts";
import { EVENT_KINDS } from "../session/events.ts";
import type { Check, Checks, Problem } from "./check.types.ts";
import { FORMAT, FORMAT_VERSION, LIMITS } from "./format.ts";

const REFUSED_KEYS = new Set(["__proto__", "constructor", "prototype"]);

const isObject: Check = (value) => !!value && typeof value === "object" && !Array.isArray(value);
const isText: Check = (value) => typeof value === "string";
const isNumber: Check = (value) => typeof value === "number" && Number.isFinite(value);
const isCount: Check = (value) => Number.isSafeInteger(value) && (value as number) >= 0;
const isFlag: Check = (value) => typeof value === "boolean";
const orNull = (check: Check): Check => (value) => value === null || check(value);
const orAbsent = (check: Check): Check => (value) => value === undefined || check(value);
const listOf = (check: Check): Check => (value) => Array.isArray(value) && value.every((item) => check(item));
const oneOf = (...allowed: unknown[]): Check => (value) => allowed.includes(value);
const shaped = (checks: Checks): Check => (value) => isObject(value) && Object.entries(checks).every(([key, check]) => check((value as Record<string, unknown>)[key]));

const isHeader = shaped({
  format: oneOf(FORMAT), v: oneOf(FORMAT_VERSION), eventSchema: isCount, package: isText, engine: orNull(isText), nvda: orNull(isText), browserBuild: orNull(isText),
  viewport: orNull(shaped({ width: isCount, height: isCount, measured: isFlag })), options: shaped({ sweeps: isFlag, headless: isFlag }),
  level: oneOf("events", "events+input"), inputVersion: orNull(isCount), typedTextMasked: oneOf(true), label: isText,
});

const isPage = shaped({ id: isCount, url: orNull(isText) });

const isEvent = shaped({
  v: oneOf(1), session: isText, seq: isCount, t: isNumber, clock: oneOf("page", "engine"), page: orNull(isPage), prediction: oneOf("predicted", "none"),
  browser: orNull(isText), trigger: orAbsent(isText), late: orAbsent(oneOf(true)), source: orAbsent(isObject),
});

/** What the events of each kind carry beside what every event does. */
const DETAILS: Record<string, Check> = {
  session: shaped({ package: isText, engine: orNull(isText), nvda: orNull(isText), browserBuild: orNull(isText), flags: listOf(isText), agreement: isText, label: isText }),
  status: shaped({ status: isText, reason: orAbsent(isText), incomplete: orAbsent(listOf(isText)) }),
  speech: shaped({ text: isText, utterances: listOf(isText), cause: isText }),
  list: shaped({ lists: isObject, counts: isObject }),
  flag: shaped({ flag: isText, detail: isText }),
  observation: shaped({ what: isText, text: orAbsent(isText) }),
  gap: shaped({ reason: oneOf("lost-event", "sweep-skipped", "sweep-failed", "dropped", "engine-exited", "window-opened", "reconnected"), detail: orAbsent(isText), count: orAbsent(isCount) }),
  error: shaped({ where: isText, message: isText }),
};

/** The kinds of row that the engine keeps (runtime/main.py `Recording`), which is all that `replay.py` is handed. */
const isInput = shaped({
  k: oneOf("meta", "snap", "page", "ready", "attached", "error", "verify", "facts", "swept", "tick", "drained"),
  arrived: orAbsent(isNumber), body: orAbsent(isObject), clock: orAbsent(listOf(isNumber)), predict: orAbsent(listOf(isNumber)), taken: orAbsent(isCount),
});

const isEnd = shaped({ events: isCount, input: isCount, complete: isFlag, incomplete: listOf(oneOf("timeout", "engine-exited", "lost-events", "sweeps-skipped", "sweeps-failed", "not-drained", "limit-reached", "event-refused", "input-lost")), ended: isText, fullyMasked: isFlag });

/** What is wrong with `header`, the first line, or null. */
export function headerProblem(header: unknown): string | null {
  const found = unsafe(header) ?? versionProblem(header);
  if (found) return found;
  if (!isHeader(header)) return "its first line is not the header of a recording";
  return evidenceFieldsIn(header).length > 0 ? "its header holds an evidence field" : null;
}

/** How many values `value` holds, itself and all inside it: what it takes in memory goes by these, and not by its bytes. */
export function valuesIn(value: unknown): number {
  if (!value || typeof value !== "object") return 1;
  return Object.values(value).reduce<number>((sum, inner) => sum + valuesIn(inner), 1);
}

/** What is wrong with the keys or the depth of `value`, which is `depth` levels down, or null. */
function unsafe(value: unknown, depth = 0): string | null {
  if (!value || typeof value !== "object") return null;
  if (depth >= LIMITS.depth) return "a value is nested too deeply";
  if (Object.keys(value).some((key) => REFUSED_KEYS.has(key))) return "it holds a key that is not allowed";
  for (const inner of Object.values(value)) {
    const found = unsafe(inner, depth + 1);
    if (found) return found;
  }
  return null;
}

/** A later version of the format is named as such, and not called damaged, by what `header` says. */
function versionProblem(header: unknown): string | null {
  const { format, v: version } = (isObject(header) ? header : {}) as Record<string, unknown>;
  if (format !== FORMAT) return "it is not a Foresay recording";
  return typeof version === "number" && version > FORMAT_VERSION ? `it is of a later format version than ${FORMAT_VERSION}, which this package reads` : null;
}

function eventProblem(event: unknown): string | null {
  const { kind } = (isObject(event) ? event : {}) as Record<string, unknown>;
  const details = EVENT_KINDS.find((known) => known === kind);
  if (!details || !isEvent(event) || !DETAILS[details]?.(event)) return "it holds an event of the wrong shape";
  return evidenceFieldsIn(event).length > 0 ? "an event holds an evidence field" : null;
}

const inputProblem = (input: unknown): string | null => (isInput(input) ? null : "it holds an engine row of the wrong shape");

function endProblem(end: unknown): string | null {
  if (!isEnd(end)) return "its end line is of the wrong shape";
  return evidenceFieldsIn(end).length > 0 ? "its end line holds an evidence field" : null;
}

const PROBLEMS: Partial<Record<string, Problem>> = { event: eventProblem, input: inputProblem, end: endProblem };

/** What is wrong with `row`, a line after the header, or null. */
export function rowProblem(row: unknown): string | null {
  const found = unsafe(row);
  if (found) return found;
  const name = (isObject(row) ? row : {}) as Record<string, unknown>;
  const problem = typeof name.row === "string" && Object.hasOwn(PROBLEMS, name.row) ? PROBLEMS[name.row] : undefined;
  return problem ? problem(name[name.row as string]) : "it holds a line of no kind a recording has";
}
