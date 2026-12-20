import { test } from "node:test";
import assert from "node:assert/strict";
import { describe, dialogLine, dialogMarksIn, evidenceFieldsIn, type Window } from "./format.ts";
import type { RuntimeRecord } from "./runtime.ts";

const w: Window = { title: "late dialog", start: 10_000, end: 20_000 };
const speech = (t: number, text: string): RuntimeRecord => ({ kind: "speech", t, page: 1, cause: "focus", text, utterances: [text], shape: ["NAME", "ROLE"], node: { role: "button", name: "Save" }, ms: 1 });
const event = (over: Record<string, unknown>) => ({ event: "dialogOpened", step: 3, atMs: 1500, role: "dialog", name: "Join our list", modal: true, focusMovedIn: true, trigger: "timer", ...over });
const dialogs = (events: Record<string, unknown>[], originT = 10_000): RuntimeRecord => ({ kind: "dialogs", t: originT + 1500, page: 1, url: "http://x/", originT, events });

test("a dialog that opened mid-walk is a line at its step, in time order among the speech", () => {
  const out = describe(w, [speech(10_900, "Save button"), dialogs([event({})]), speech(12_000, "Close button")], null);
  const lines = out.text.split("\n").filter((l) => /^\+/.test(l));
  assert.deepEqual(lines, ["+0.90s  focus   Save button", "+1.50s  dialog opened at step 3: Join our list", "+2.00s  focus   Close button"]);
});

test("a dialog before the first Tab says so, and a closed one is the counterpart", () => {
  const marks = dialogMarksIn([dialogs([event({ step: null, atMs: 0 }), event({ event: "dialogClosed", step: 5, atMs: 4000 })])]);
  assert.deepEqual(marks.map(dialogLine), ["dialog opened before the first Tab: Join our list", "dialog closed at step 5: Join our list"]);
});

test("a dialog that does not hold Tab says so", () => {
  assert.equal(dialogLine(dialogMarksIn([dialogs([event({ modal: false })])])[0]), "dialog opened at step 3: Join our list (not modal)");
});

test("a dialog in a frame says so, and a native box is its own mark with its step", () => {
  const records: RuntimeRecord[] = [
    { kind: "observe", what: "frame-dialog", t: 11_000, page: 1, step: 2, role: "dialog", name: "Sign Up", modal: true },
    { kind: "observe", what: "native-dialog", t: 12_000, page: 1, step: 4, type: "confirm" },
  ];
  assert.deepEqual(dialogMarksIn(records).map(dialogLine), ["dialog opened at step 2: Sign Up (in a frame)", "native confirm box opened at step 4"]);
});

test("the JSON report carries the marks at the test's own time, and no evidence field", () => {
  const out = describe(w, [dialogs([event({})])], null);
  const rows = out.json.dialogs as { atMs: number; scope: string; event: string; step: number }[];
  assert.deepEqual(rows.map((r) => [r.atMs, r.scope, r.event, r.step]), [[1500, "page", "opened", 3]]);
  assert.deepEqual(evidenceFieldsIn(out.json), []);
});

test("a test with no dialog has no dialogs in its JSON", () => {
  assert.equal("dialogs" in describe(w, [speech(10_900, "Save button")], null).json, false);
});
