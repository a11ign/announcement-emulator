import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { setImmediate } from "node:timers/promises";

import { EVIDENCE_FIELDS } from "../evidence-fields.ts";
import type { Taken, Work } from "./events.test.types.ts";
import { draftOf, parseEvent } from "./events.ts";
import type { SessionEvent } from "./session.types.ts";
import { EventStream } from "./stream.ts";

const draft = (record: Record<string, unknown>) => draftOf({ kind: "speech", t: 1, ...record }, () => "http://known/");

function told(record: Record<string, unknown>) {
  const { kind, prediction, clock, ...rest } = draft(record);
  return [kind, prediction, clock, "reason" in rest ? rest.reason : ("what" in rest ? rest.what : "")];
}

test("each kind of the engine's records is told as its kind of event, and predictions are told apart from the rest", () => {
  assert.deepEqual(told({ kind: "speech", cause: "load" }), ["speech", "predicted", "engine", ""]);
  assert.deepEqual(told({ kind: "speech", cause: "live" }), ["speech", "predicted", "page", ""]);
  assert.deepEqual(told({ kind: "sweep", trigger: "load" }), ["list", "predicted", "page", ""]);
  assert.deepEqual(told({ kind: "flag" }), ["flag", "predicted", "page", ""]);
  assert.deepEqual(told({ kind: "lost" }), ["gap", "none", "page", "lost-event"]);
  assert.deepEqual(told({ kind: "sweep-skipped", reason: "this page already had 30 sweeps" }), ["gap", "none", "page", "sweep-skipped"]);
  assert.deepEqual(told({ kind: "sweep-skipped", reason: "the sweep failed: boom" }), ["gap", "none", "page", "sweep-failed"]);
  assert.deepEqual(told({ kind: "error" }), ["error", "none", "engine", ""]);
  assert.deepEqual(told({ kind: "start" }), ["status", "none", "engine", ""]);
  assert.deepEqual(told({ kind: "observe", what: "dialog" }), ["observation", "none", "page", "dialog"]);
  assert.deepEqual(told({ kind: "dialogs" }), ["observation", "none", "page", "dialogs"]);
});

test("an event names its page by number and address, its trigger where one is known, and none for a record of no page", () => {
  assert.deepEqual(draft({ page: 2 }).page, { id: 2, url: "http://known/" });
  assert.deepEqual(draft({ page: 2, url: "http://own/" }).page, { id: 2, url: "http://own/" });
  assert.equal(draft({}).page, null);
  assert.equal(draft({ trigger: "dialog", cause: "focus" }).trigger, "dialog");
  assert.ok(!("trigger" in draft({})));
  assert.ok(!("t" in draftOf({ kind: "error" } as never, () => null)));
});

test("an event holds no key of an evidence field, its record's included", () => {
  const surface = readFileSync(new URL("../public-surface.test.ts", import.meta.url), "utf8");
  assert.ok(surface.includes("EVERY_RECORD"));
  const records = ["speech", "sweep", "flag", "lost", "error", "start", "observe", "dialogs"].map((kind) => draftOf({ kind, t: 1, page: 1, lists: {}, counts: {}, what: "x" }, () => null));
  const keys = (value: unknown): string[] => (value && typeof value === "object" ? Object.entries(value).flatMap(([key, inner]) => [key, ...keys(inner)]) : []);
  for (const field of EVIDENCE_FIELDS) assert.ok(!keys(records).includes(field), field);
});

test("an event read back keeps what this version does not know, marks an unknown kind, and refuses a later schema", () => {
  const event = { v: 1, seq: 3, kind: "speech", text: "Buy, button", extra: { kept: true } };
  assert.deepEqual(parseEvent(JSON.stringify(event)), event);
  assert.deepEqual(parseEvent(event), event);
  assert.deepEqual(parseEvent({ ...event, kind: "braille" }), { ...event, kind: "braille", unknown: true });
  assert.throws(() => parseEvent({ ...event, v: 2 }), { code: "unsupported-schema" });
  for (const bad of ["{", "null", "[]", { kind: "speech" }, { v: 1, seq: 1 }, { v: "1", seq: 1, kind: "speech" }]) assert.throws(() => parseEvent(bad), { code: "invalid-event" }, JSON.stringify(bad));
});

const speech = (words: string, t?: number) => ({ kind: "speech" as const, text: words, utterances: [words], cause: "focus", ...(t !== undefined && { t }) });
const words = (event: SessionEvent) => (event.kind === "speech" ? event.text : (event.kind === "gap" ? [event.reason, event.count, event.from, event.to, event.seq] : event.kind));

async function taken(events: AsyncIterableIterator<SessionEvent>, count: number): Promise<unknown[]> {
  const found = [];
  for (let taking = 0; taking < count; taking += 1) {
    const { value } = await events.next();
    found.push(words(value as SessionEvent));
  }
  return found;
}

test("the history keeps the last events, and a replay says what it no longer holds", async () => {
  const stream = new EventStream("s", { history: 2, queue: 10 });
  for (const word of ["a", "b", "c", "d"]) stream.emit(speech(word));
  assert.deepEqual(stream.history().map((event) => event.seq), [3, 4]);
  assert.deepEqual(await taken(stream.events({ since: 0 }), 3), [["dropped", 2, 1, 2, 2], "c", "d"]);
  assert.deepEqual(await taken(stream.events({ since: 3 }), 1), ["d"]);
});

test("a full queue drops its oldest and says so once, with the range, to its own consumer only", async () => {
  const stream = new EventStream("s", { history: 100, queue: 2 });
  const slow = stream.events();
  const heard: unknown[] = [];
  stream.on("speech", (event) => { heard.push(words(event)); });
  for (const word of ["a", "b", "c", "d", "e"]) stream.emit(speech(word));
  assert.deepEqual(await taken(slow, 3), [["dropped", 3, 1, 3, 3], "d", "e"]);
  assert.deepEqual(heard, ["a", "b", "c", "d", "e"]);
  assert.equal(stream.history().filter((event) => event.kind === "gap").length, 0);
});

async function isOver(events: AsyncIterableIterator<SessionEvent>): Promise<boolean> {
  const result = await events.next();
  return result.done === true;
}

test("an event made by the session itself is no prediction, and a line that is not JSON says why it is refused", () => {
  const stream = new EventStream("s", { history: 10, queue: 10 });
  assert.equal(stream.emit({ kind: "status", status: "engine-ready" }).prediction, "none");
  assert.throws(() => parseEvent("{"), (error: Error) => error.cause instanceof SyntaxError);
});

test("an iterator is ended by the stream's end, by its signal and by its consumer, and holds nothing on", async () => {
  const stream = new EventStream("s", { history: 10, queue: 10 });
  const gone = AbortSignal.abort();
  const ended = stream.events(), controller = new AbortController(), aborted = stream.events({ signal: controller.signal }), left = stream.events();
  const waiting = aborted.next();
  stream.emit(speech("a"));
  await waiting;
  const next = aborted.next();
  controller.abort();
  const result = await next;
  assert.equal(result.done, true);
  await left.return?.();
  assert.equal(stream.subscribers, 1);
  stream.endIterators();
  assert.deepEqual([await taken(ended, 1), await isOver(ended), stream.subscribers], [["a"], true, 0]);
  assert.ok(await isOver(stream.events()));
  const afterAbort = stream.events({ signal: gone });
  assert.ok(await isOver(afterAbort));
});

/** What `console.error` is given while `work` runs, and for the turn after it. */
async function saidWhile(work: Work): Promise<unknown[]> {
  const heard = takeConsole();
  try {
    await settled(work);
    return heard.said;
  } finally {
    heard.restore();
  }
}

/** Takes `console.error` until `restore` is called, keeping what it is given. */
function takeConsole(): Taken {
  const said: unknown[] = [];
  const { error } = console;
  console.error = (...given: unknown[]) => { said.push(given[0]); };
  return { said, restore: () => { console.error = error; } };
}

async function settled(work: Work): Promise<void> {
  work();
  await setImmediate();
}

test("a listener that is taken off hears no more, and one that throws keeps no other from hearing", async () => {
  const stream = new EventStream("s", { history: 10, queue: 10 });
  const heard: unknown[] = [];
  const said = await saidWhile(() => {
    stream.on("speech", () => { throw new Error("mine"); });
    const off = stream.on("speech", (event) => { heard.push(words(event)); });
    stream.emit(speech("a"));
    off();
    stream.emit(speech("b"));
  });
  assert.deepEqual([heard, said.length], [["a"], 2]);
});

test("only an event with a time of its own is late", () => {
  const stream = new EventStream("s", { history: 10, queue: 10 });
  stream.emit(speech("ahead", Date.now() + 60_000));
  assert.equal(stream.emit(speech("own")).late, undefined);
  const ahead = Date.now() + 60_000;
  assert.equal(stream.emit(speech("as late as the first", ahead)).late, undefined);
  assert.equal(stream.emit(speech("behind", 1)).late, true);
});
