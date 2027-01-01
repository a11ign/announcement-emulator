import assert from "node:assert/strict";
import { test } from "node:test";

import type { SessionEvent } from "../session/session.types.ts";
import { cutShortLine, isPrediction, lines, silentLine } from "./lines.ts";

const speech = (t: number, url: string | null, text: string, id = 0) => ({ kind: "speech", cause: "load", t, page: url === null ? null : { id, url }, text }) as SessionEvent;

test("times are counted from the first navigation, never below nothing, and a page is named only where it changes", () => {
  const print = lines({ start: 1000, lists: false });
  assert.deepEqual(print(speech(999, "http://a/", "one")), ["+0.00s  page    http://a/", "+0.00s  load    one"]);
  assert.deepEqual(print(speech(4210, "http://a/", "two")), ["+3.21s  load    two"]);
  assert.deepEqual(print(speech(4300, null, "three")), ["+3.30s  load    three"]);
  assert.deepEqual(print(speech(4400, "http://a/", "four", 1)), ["+3.40s  page    http://a/", "+3.40s  load    four"]);
});

test("what the blank page said before the first navigation, and what prints nothing, give no line", () => {
  const print = lines({ start: 1000, lists: false });
  assert.deepEqual(print(speech(900, "about:blank", "document")), []);
  assert.deepEqual(print(speech(1100, "about:blank", "written by a script")), ["+0.10s  load    written by a script"]);
  assert.deepEqual(print({ kind: "status", status: "engine-ready", t: 1100, page: null } as SessionEvent), []);
  assert.deepEqual(print({ kind: "observation", what: "navigation", t: 1100, page: null } as SessionEvent), []);
});

test("a gap starts with ! and says its reason, detail and count", () => {
  const print = lines({ start: 0, lists: false });
  assert.deepEqual(print({ kind: "gap", reason: "dropped", count: 3, t: 10, page: null } as SessionEvent), ["! +0.01s  not told (dropped): 3 events"]);
  assert.deepEqual(print({ kind: "gap", reason: "lost-event", detail: "same-node", t: 10, page: null } as SessionEvent), ["! +0.01s  not told (lost-event): same-node"]);
});

test("a list with nothing in it is said and is no prediction", () => {
  const empty = { kind: "list", counts: { links: 0 }, lists: {}, t: 0, page: null } as unknown as SessionEvent;
  assert.deepEqual(lines({ start: 0, lists: true })(empty), ["+0.00s  lists: nothing found"]);
  assert.equal(isPrediction(empty), false);
  assert.equal(isPrediction(speech(0, null, "x")), true);
});

test("the lines of the command's own say what is not known", () => {
  assert.equal(silentLine("http://a/\u0007", 10), "nothing predicted for http://a/\\u0007 in the 10 s since it loaded. That is not proof that NVDA would say nothing.");
  assert.equal(cutShortLine(["timeout", "sweeps-failed"]), "! not all was told: the engine did not answer in time, so the last speech and the flags may be missing; some lists could not be read");
});
