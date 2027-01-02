import assert from "node:assert/strict";
import { test } from "node:test";

import type { Figure, RuntimeRecord, SupportedVersions } from "@a11ign/foresay/integration";
import { agreementFor, ANNOTATION, ATTACH_JSON, ATTACH_TEXT, evidenceFieldsIn, LABEL } from "@a11ign/foresay/integration";

import { annotationsFor, assign, attachments, browserBuild, describe, LAG_MS } from "./format.ts";
import type { Window } from "./format.types.ts";
import type { ManifestWithRepository, PassedOptions, WithByKey, WithByResolution, WithByResolutionElements, WithCauseCount, WithCutShort, WithDialogOnly, WithLate, WithLine, WithNearlyEmpty, WithNoticeAfterMs, WithReasons, WithSeq, WithTree, WithTreeAtMs } from "./format.types.ts";

const speech = (t: number, page: number, text: string): RuntimeRecord => ({ kind: "speech", t, page, cause: "focus", text, utterances: [text], shape: ["NAME", "ROLE"], node: { role: "button", name: "Save" }, ms: 1 });
const w = (title: string, start: number, end: number): Window => ({ title, start, end });

test("a tab-differs record is a note at its key that names both elements, adds no stop and no flag", () => {
  const differs: RuntimeRecord = { kind: "tab-differs", t: 1200, page: 1, nvda: { role: "link", name: "Tides" }, browser: { role: "link", name: null } };
  const output = describe(w("t", 1000, 2000), [speech(1100, 1, "Save"), differs, speech(1300, 1, "More")], null);
  const lines = output.text.split("\n");
  const at = lines.findIndex((line) => line.includes("note"));
  assert.equal(lines[at], '+0.20s  note    NVDA\'s Tab lands on link "Tides", the browser\'s own Tab went to link (unnamed). The test\'s focus was not moved.');
  assert.match(lines[at - 1]!, /Save/);
  assert.match(lines[at + 1]!, /More/);
  assert.deepEqual(output.json.tabDifferences, [{ atMs: 200, nvda: { role: "link", name: "Tides" }, browser: { role: "link", name: null } }]);
  assert.equal((output.json.predictedSpeech as unknown[]).length, 2);
  assert.deepEqual(output.flags, []);
  assert.equal(describe(w("t", 1000, 2000), [speech(1100, 1, "Save")], null).json.tabDifferences, undefined);
});

test("a tab-differs record with no browser element says the browser's Tab moved no focus", () => {
  const stayed: RuntimeRecord = { kind: "tab-differs", t: 1200, page: 1, nvda: { role: "link", name: "Tides" }, browser: null };
  const output = describe(w("t", 1000, 2000), [speech(1100, 1, "Save"), stayed], null);
  assert.ok(output.text.includes('+0.20s  note    NVDA\'s Tab lands on link "Tides", the browser\'s own Tab moved no focus. The test\'s focus was not moved.\n'), output.text);
  assert.deepEqual(output.json.tabDifferences, [{ atMs: 200, nvda: { role: "link", name: "Tides" }, browser: null }]);
});

test("a focus-followed record says the option moved the test's focus, at its key, with no stop and no flag (A11-1084)", () => {
  const followed: RuntimeRecord = { kind: "focus-followed", t: 1200, page: 1, node: { role: "link", name: "Tides" } };
  const output = describe(w("t", 1000, 2000), [speech(1100, 1, "Save"), followed], null);
  assert.ok(output.text.includes('+0.20s  note    followNvdaFocus: the test\'s focus was moved to link "Tides", where NVDA\'s Tab goes.\n'), output.text);
  assert.deepEqual(output.json.focusFollowed, [{ atMs: 200, node: { role: "link", name: "Tides" } }]);
  assert.equal((output.json.predictedSpeech as unknown[]).length, 1);
  assert.deepEqual(output.flags, []);
  assert.equal(describe(w("t", 1000, 2000), [speech(1100, 1, "Save")], null).json.focusFollowed, undefined);
});

test("a focus-left record replaces what NVDA+Tab says of the stop it names, keeps the first phrase, and adds no stop", () => {
  const stop = (t: number, page: number, text: string): RuntimeRecord => ({ ...speech(t, page, text), repeatFocus: `${text}, focused`, repeatFocusShape: ["NAME"] });
  const left = (page: number, stopAt: number): RuntimeRecord => ({ kind: "focus-left", t: 1500, page, stopAt, repeatFocus: "document", repeatFocusShape: ["ROLE"] });
  const stops = [stop(1100, 1, "Save"), stop(1200, 1, "More")];
  const predicted = (records: RuntimeRecord[]) => describe(w("t", 1000, 2000), records, null).json.predictedSpeech as Record<string, unknown>[];
  const found = predicted([...stops, left(1, 1100)]);
  assert.deepEqual(found.map((r) => [r.text, r.repeatFocus, r.repeatFocusShape, r.repeatFocusAtMove]), [["Save", "document", ["ROLE"], "Save, focused"], ["More", "More, focused", ["NAME"], undefined]]);
  assert.deepEqual(predicted([...stops, left(2, 1100), left(1, 999)]), predicted(stops));
  assert.equal(describe(w("t", 1000, 2000), [...stops, left(1, 1100)], null).text, describe(w("t", 1000, 2000), stops, null).text);
});

test("a focus the walk did not stop at is marked passed-focus, and no other", () => {
  const passed = (stopAt: number, page: number, { sameMs }: PassedOptions = {}): RuntimeRecord => ({ kind: "focus-passed", t: 1500, page, stopAt, ...(sameMs && { sameMs }) });
  const causes = (records: RuntimeRecord[]) => (describe(w("t", 1000, 2000), records, null).json.predictedSpeech as Record<string, unknown>[]).map((r) => [r.text, r.cause]);
  const stops = [speech(1100, 1, "Group"), speech(1101, 1, "Radio"), { ...speech(1100, 1, "Loaded"), cause: "load" }];
  assert.deepEqual(causes([...stops, passed(1100, 1)]), [["Group", "passed-focus"], ["Loaded", "load"], ["Radio", "focus"]]);
  assert.deepEqual(causes([...stops, passed(1100, 2), passed(999, 1)]), causes(stops));
  const together = [speech(1100, 1, "Group"), speech(1100, 1, "Radio")];
  assert.deepEqual(causes([...together, passed(1100, 1, { sameMs: true })]), [["Group", "passed-focus"], ["Radio", "focus"]]);
});

test("a mark that has the move's number marks that move alone, a stop told before the Tab in the same millisecond staying (A11-1233)", () => {
  const move = (text: string, nth: number, page = 1): RuntimeRecord => ({ ...speech(1100, page, text), nth });
  const moves = [move("Before the Tab", 1), move("Passed over", 3), move("Where it rests", 4), move("Another page", 3, 2)];
  const mark: RuntimeRecord = { kind: "focus-passed", t: 1500, page: 1, stopAt: 1100, nth: 3, sameMs: true };
  const causes = (describe(w("t", 1000, 2000), [...moves, mark], null).json.predictedSpeech as Record<string, unknown>[]).map((r) => [r.text, r.cause]);
  assert.deepEqual(causes, [["Before the Tab", "focus"], ["Passed over", "passed-focus"], ["Where it rests", "focus"], ["Another page", "focus"]]);
});

test("a record that arrives after its test ended is that test's, and not the next one's", () => {
  const first = w("first", 1000, 2000), second = w("second", 2100, 3000);
  const late = speech(2050, 1, "late tail of the first");
  const records = [speech(1100, 1, "in the first"), late, speech(2200, 2, "in the second")];
  const { byWindow, unassigned } = assign(records, [first, second]);
  assert.deepEqual(byWindow.get(first)!.map((r) => r.text), ["in the first", "late tail of the first"]);
  assert.deepEqual(byWindow.get(second)!.map((r) => r.text), ["in the second"]);
  assert.equal(unassigned, 0);
});

test("a page belongs to the test its first record falls in, however late its later records are", () => {
  const first = w("first", 1000, 2000), second = w("second", 2100, 3000);
  const { byWindow } = assign([speech(1500, 7, "a"), speech(2050 + LAG_MS - 100, 7, "b")], [first, second]);
  assert.equal(byWindow.get(first)!.length, 2);
  assert.equal(byWindow.get(second)!.length, 0);
});

test("a record with no page, no time, and a page that began outside every test, belong to none", () => {
  const only = w("only", 1000, 2000);
  const { byWindow, unassigned } = assign([{ kind: "error", where: "idle", message: "x" } as unknown as RuntimeRecord, speech(9000, 3, "outside")], [only]);
  assert.equal(byWindow.get(only)!.length, 0);
  assert.equal(unassigned, 2);
});

test("an error with no page goes by its own time, as a lost event does", () => {
  const first = w("first", 1000, 2000), second = w("second", 3000, 4000);
  const at = (t: number): RuntimeRecord => ({ kind: "error", t, where: "idle", message: String(t) });
  const { byWindow, unassigned } = assign([at(1500), at(2900), at(3500), at(9000)], [first, second]);
  assert.deepEqual(byWindow.get(first)!.map((r) => r.message), ["1500", "2900"]);
  assert.deepEqual(byWindow.get(second)!.map((r) => r.message), ["3500"]);
  assert.equal(unassigned, 1);
});

test("an error with a page goes with that page's test, also inside the lag after the test ended", () => {
  const first = w("first", 1000, 2000), second = w("second", 2100, 3000);
  const error: RuntimeRecord = { kind: "error", t: 2900, page: 1, where: "snapshot", message: "boom" };
  const { byWindow } = assign([speech(1100, 1, "in the first"), error, speech(2200, 2, "in the second")], [first, second]);
  assert.deepEqual(byWindow.get(first)!.map((r) => r.kind), ["speech", "error"]);
  assert.deepEqual(byWindow.get(second)!.map((r) => r.kind), ["speech"]);
});

const failure = (t: number, where: string, extra: Partial<RuntimeRecord> = {}): RuntimeRecord => ({ kind: "error", t, where, message: "TypeError: boom", ...extra });

test("a runtime failure during a test is in its text and its JSON", () => {
  const out = describe(w("t", 1000, 2000), [speech(1100, 1, "Save, button"), failure(2230, "snapshot", { url: "http://x/" })], null);
  assert.match(out.text, /\n\+1\.23s {2}the runtime failed while reading an accessibility tree \(TypeError: boom\): speech for what this test did around then may be missing, and may not be counted among the events not told\.\n/);
  assert.deepEqual(out.json.runtimeErrors, [{ atMs: 1230, where: "snapshot", message: "TypeError: boom", url: "http://x/" }]);
});

test("the failure's place is told in words", () => {
  const said = (where: string) => /failed while (.*) \(TypeError/.exec(describe(w("t", 0, 5000), [failure(10, where)], null).text)![1];
  assert.deepEqual(["page", "page-event", "snapshot", "sweeper", "swept", "idle", "restart", "finish", "verify"].map(said), [
    "handling a page event", "handling a page event", "reading an accessibility tree", "making a sweep", "taking a sweep's results", "in a quiet moment", "starting again after the browser was replaced", "finishing the run", "handling verify"]);
});

test("a test with no speech and no lost events says the runtime failed, and a test with lost events keeps its line", () => {
  assert.match(describe(w("t", 0, 5000), [failure(10, "idle")], null).text, /\(no speech was predicted for this test: the runtime failed while it ran, see below\)/);
  const lost: RuntimeRecord = { kind: "lost", t: 20, url: "http://x/", event: "keydown", cause: "no-tree" };
  assert.match(describe(w("t", 0, 5000), [failure(10, "idle"), lost], null).text, /its events were lost, see below/);
});

test("a test with no failure has no runtimeErrors and no failure line", () => {
  const out = describe(w("t", 1000, 2000), [speech(1100, 1, "Save, button")], null);
  assert.equal("runtimeErrors" in out.json, false);
  assert.doesNotMatch(out.text, /runtime failed/);
});

test("every output says it is a prediction, and none carries an evidence field name", () => {
  const records: RuntimeRecord[] = [speech(1100, 1, "Save, button"), { kind: "sweep", t: 1200, page: 1, trigger: "load", url: "http://x/", lists: { headings: ["Hello, heading, level 1"] }, counts: { headings: 1 }, keys: 3, notDelivered: 3, ms: 30 },
    { kind: "flag", t: 1300, page: 1, flag: "silent-dialog", detail: "d", node: null }];
  const out = describe(w("t", 1000, 2000), records, null);
  assert.match(out.text, /^PREDICTED NVDA SPEECH/);
  assert.equal(out.json.label, LABEL);
  assert.deepEqual(evidenceFieldsIn(out.json), []);
  assert.deepEqual(attachments(out).map((a) => a.name), [ATTACH_TEXT, ATTACH_JSON]);
  assert.deepEqual(out.flags, [{ flag: "silent-dialog", detail: "d" }]);
  assert.deepEqual(annotationsFor(out.flags), [{ type: ANNOTATION, description: "silent-dialog: d" }]);
});

test("the guard finds an evidence field name wherever it is", () => {
  assert.deepEqual(evidenceFieldsIn({ a: [{ transcript: [] }], b: { structure: 1 } }).sort(), [".a[0].transcript", ".b.structure"]);
});

test("a test in which nothing was predicted says so", () => {
  assert.match(describe(w("t", 0, 1), [], null).text, /no speech was predicted/);
});

const listed: SupportedVersions = { builds: [{ chromium: "156.0.8078.4", playwright: ["1.64.0", "1.64.1"], measured: { "devtools-linux": { agreement: 0.912, units: 1131, date: "2026-10-26", figure: "middleware/results/playwright-versions/156.0.8078.4/devtools-linux/" } } }] };

test("a test's report says the agreement measured for the build its browser ran, in the text and in the json", () => {
  const agreement = agreementFor(listed, "156.0.8078.4", "linux", "x64");
  const out = describe(w("t", 0, 1), [], null, { agreement });
  assert.match(out.text, /^agreement measured for Chromium 156\.0\.8078\.4 \(Playwright 1\.64\.0, 1\.64\.1\), devtools: 91\.2% of 1131 units, 2026-10-26/m);
  assert.deepEqual(out.json.agreement, agreement);
});

test("a test run in a build that is not listed says its agreement is not measured, in the text and in the json, and still carries its speech", () => {
  const agreement = agreementFor(listed, "152.0.7999.1", "linux", "x64");
  const out = describe(w("t", 1000, 2000), [speech(1100, 1, "Save, button")], null, { agreement });
  assert.match(out.text, /^agreement not measured for Chromium 152\.0\.7999\.1$/m);
  assert.equal((out.json.agreement as WithLine).line, "agreement not measured for Chromium 152.0.7999.1");
  assert.match(out.text, /Save, button/);
});

test("a report says its tree came through the DevTools port, and carries no reason for a pick, no fallback and no word of lower fidelity", () => {
  const out = describe(w("t", 0, 1), [], null);
  assert.equal(out.json.treeSource, "devtools");
  assert.deepEqual(Object.keys(out.json).filter((k) => /why|fallback|fidelity/i.test(k)), []);
  assert.equal((out.json.notes as string[]).length, 1);
  assert.match((out.json.notes as string[])[0]!, /accessibility tree the browser's DevTools port gives/);
  assert.doesNotMatch(JSON.stringify(out.json) + out.text, /lower fidelity|extension/i);
  assert.doesNotMatch(out.text, /^tree: /m);
});

test("the emulator line names the Chromium the mapping tables were read from, and no browser of the bundle's", () => {
  const manifest = { name: "b", platform: "linux-x64", nvda: { release: "release-2026.3.2", commit: "4bdd1e4cacb85f9c9d04bcfd465341abaa53cd42" }, chromiumTables: "155.0.8059.84", python: "3.13.16", commit: "abc" };
  assert.match(describe(w("t", 0, 1), [], manifest).text, /emulator: NVDA release-2026\.3\.2 \(4bdd1e4c\), Chromium 155\.0\.8059\.84 mapping tables, bundle b/);
});

test("the build a worker ran in is the one its browser named when the runtime reached it", () => {
  const start = (what: string, browser?: string): RuntimeRecord => ({ kind: "start", t: 1, what, ...(browser && { browser }) });
  assert.equal(browserBuild([start("tree-source"), start("devtools", "156.0.8078.4")]), "156.0.8078.4");
  assert.equal(browserBuild([start("devtools")]), null);
  assert.equal(browserBuild([]), null);
});

const byShape = (over: Partial<Figure> = {}): SupportedVersions => ({ builds: [{ chromium: "156.0.8078.4", playwright: ["1.64.1"], measured: { "devtools-linux": {
  agreement: 0.831, units: 249, date: "2026-10-26", figure: "middleware/results/agreement-round-1/held-out/156.0.8078.4/devtools-linux/", population: { pages: 6, heldOut: true, units: 249 }, ceiling: { agreement: 0.952, units: 249 },
  shapes: { "NAME + ROLE": { agreement: 0.86, units: 57, lowConfidence: false }, "NAME": { agreement: 0.682, units: 22, lowConfidence: true } }, ...over } } }] });
const withShape = (shape: string[], text: string): RuntimeRecord => ({ ...speech(1100, 1, text), shape });
const rated = (list: SupportedVersions, shape: string[], build = "156.0.8078.4") =>
  describe(w("t", 1000, 2000), [withShape(shape, "Save, button")], null, { agreement: agreementFor(list, build, "linux", "x64") });

test("an utterance whose shape was measured carries the rate of its shape and the units, in the text and in the json", () => {
  const out = rated(byShape(), ["NAME", "ROLE"]);
  assert.match(out.text, /^\+0\.10s {2}focus {3}Save, button {2}\[NAME \+ ROLE: 86\.0% of 57\]$/m);
  const row = (out.json.predictedSpeech as Record<string, unknown>[])[0]!;
  assert.deepEqual(row.shapeRate, { shape: "NAME + ROLE", measured: true, agreement: 0.86, units: 57 });
  assert.equal("lowConfidence" in row, false);
});

test("an utterance of a shape the list marks low confidence says so, in the text and as lowConfidence: true in the json", () => {
  const out = rated(byShape(), ["NAME"]);
  assert.match(out.text, /\[NAME: 68\.2% of 22, low confidence\]$/m);
  const row = (out.json.predictedSpeech as Record<string, unknown>[])[0]!;
  assert.equal(row.lowConfidence, true);
  assert.deepEqual(row.shapeRate, { shape: "NAME", measured: true, agreement: 0.682, units: 22, lowConfidence: true });
});

test("an utterance of a shape the round never saw says that its shape is not measured", () => {
  const out = rated(byShape(), ["ROLE", "NAME", "LEVEL"]);
  assert.match(out.text, /Save, button {2}\[shape not measured\]$/m);
  const row = (out.json.predictedSpeech as Record<string, unknown>[])[0]!;
  assert.deepEqual(row.shapeRate, { shape: "ROLE + NAME + LEVEL", measured: false });
  assert.equal("lowConfidence" in row, false);
});

test("a listed build whose figure has no shapes (one from before a round measured them) leaves every utterance as it was", () => {
  const out = rated(listed, ["NAME", "ROLE"]);
  assert.match(out.text, /^\+0\.10s {2}focus {3}Save, button$/m);
  assert.equal("shapeRate" in (out.json.predictedSpeech as Record<string, unknown>[])[0]!, false);
});

test("a build that is not listed says its agreement is not measured and no utterance carries a rate", () => {
  const out = rated(byShape(), ["NAME", "ROLE"], "152.0.7999.1");
  assert.match(out.text, /^agreement not measured for Chromium 152\.0\.7999\.1$/m);
  assert.doesNotMatch(out.text, /shape not measured|% of /);
  assert.equal("shapeRate" in (out.json.predictedSpeech as Record<string, unknown>[])[0]!, false);
});

test("the report's sentence carries the population, the date and the ceiling the figure gives", () => {
  const out = rated(byShape(), ["NAME", "ROLE"]);
  assert.match(out.text, /^agreement measured for Chromium 156\.0\.8078\.4 \(Playwright 1\.64\.1\), devtools: 83\.1% of 249 units on 6 held-out pages, 2026-10-26; two NVDA readings of the same pages agree on 95\.2% \(middleware\/results\/agreement-round-1\/held-out\/156\.0\.8078\.4\/devtools-linux\/\)$/m);
});

test("a report names no decision record, ticket or team word that a user could not look up", () => {
  const out = rated(byShape(), ["NAME", "ROLE"]);
  for (const text of [out.text, JSON.stringify(out.json)]) assert.doesNotMatch(text, /\bADR\b|a11ign|\bA11-\d+|\bfleet\b/i);
});

const lost = (t: number, extra: Record<string, unknown> = {}): RuntimeRecord => ({ kind: "lost", t, url: "http://x/", event: "keydown", cause: "no-tree", ...extra });

test("lost events are the test's in whose window they happened", () => {
  const first = w("first", 1000, 2000), second = w("second", 4000, 5000);
  const { byWindow, unassigned } = assign([lost(1500), lost(4500), lost(9000)], [first, second]);
  assert.deepEqual([byWindow.get(first)!.map((r) => r.t), byWindow.get(second)!.map((r) => r.t)], [[1500], [4500]]);
  assert.equal(unassigned, 1);
});

test("a report says which events were not told, and why, one line for each cause", () => {
  const records = [speech(1100, 1, "Save, button"), lost(1200), lost(1210, { event: "focusin" }), lost(1220), lost(1300, { url: "http://y/" }), lost(1400, { cause: "undelivered", event: "live" })];
  const out = describe(w("t", 1000, 2000), records, null);
  assert.deepEqual(out.json.lostEvents, [
    { cause: "no-tree", count: 3, byKind: { keydown: 2, focusin: 1 }, atMs: 200, url: "http://x/", byResolution: { none: 1 } },
    { cause: "no-tree", count: 1, byKind: { keydown: 1 }, atMs: 300, url: "http://y/" },
    { cause: "undelivered", count: 1, byKind: { live: 1 }, atMs: 400, url: "http://x/" },
  ]);
  assert.match(out.text, /Save, button\n\n4 events of this test were not told \(3 keys, 1 focus move\): its page was closed or left before it had loaded and its accessibility tree had been read\. The predicted speech above is missing what came after them\.\n1 event of this test was not told \(1 live-region change\): the browser's side had not delivered them when the run ended\. The predicted speech above is missing what came after it\.\n/);
  assert.deepEqual(evidenceFieldsIn(out.json), []);
});

test("lost key presses are added up by name too, and a focus move has none", () => {
  const out = describe(w("t", 1000, 2000), [lost(1200, { key: "Tab" }), lost(1210, { key: "Tab" }), lost(1220, { key: "Shift+Tab" }), lost(1230, { key: "character" }), lost(1240, { event: "focusin" })], null);
  assert.deepEqual((out.json.lostEvents as WithByKey[]).map((l) => l.byKey), [{ Tab: 2, "Shift+Tab": 1, character: 1 }]);
  const moved = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin" })], null);
  assert.equal("byKey" in (moved.json.lostEvents as object[])[0]!, false);
});

test("a test with no speech whose events were lost says so, and not that nothing was predicted while it ran", () => {
  const { text } = describe(w("t", 1000, 2000), [lost(1200)], null);
  assert.match(text, /\(no speech was predicted for this test: its events were lost, see below\)/);
  assert.doesNotMatch(text, /while this test ran/);
});

test("a focus move that no tree held an element for is said to be that", () => {
  const { text } = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin", cause: "no-node" })], null);
  assert.match(text, /1 event of this test was not told \(1 focus move\): no accessibility tree of its page held the element that took the focus\./);
});

test("a focus move the browser never explained says it was too busy, and is one move that is no stop", () => {
  const { text } = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin", cause: "unanswered", resolution: "timeout" })], null);
  assert.match(text, /1 event of this test was not told \(1 focus move\): the browser was too busy to say which element took the focus \(the browser's answer: timeout 1\)\. It is not among the predicted stops\./);
});

test("a key that was not echoed takes its echo alone, and the speech after it stands", () => {
  const { text } = describe(w("t", 1000, 2000), [lost(1200, { key: "character", cause: "not-echoed" })], null);
  assert.match(text, /1 event of this test was not told \(1 key\): the keys were typed into a field where Foresay has NVDA in browse mode, so it predicts no echo of them\. The predicted speech above has no echo of it\./);
});

test("a focus move lost to a reload says the document was replaced, and is not among the one-move causes", () => {
  const { text } = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin", cause: "replaced" })], null);
  assert.match(text, /1 event of this test was not told \(1 focus move\): its page's document was replaced \(a reload\) before the move could be told, and the new document is not where it happened\./);
  assert.match(text, /The predicted speech above is missing what came after it\./);
});

test("lost focus moves add up how the browser answered and name at most five distinct elements", () => {
  const move = (t: number, resolution: string, id: string | null, name = "Go") => lost(t, { event: "focusin", cause: "no-node", resolution, element: { tag: "a", id, name } });
  const records = [move(1100, "timeout", "a"), move(1110, "timeout", "a"), move(1120, "node", null), ...["b", "c", "d", "e", "f"].map((id, i) => move(1130 + i, "no-element", id))];
  const out = describe(w("t", 1000, 2000), records, null);
  const loss = (out.json.lostEvents as WithByResolutionElements[])[0];
  assert.deepEqual(loss.byResolution, { timeout: 2, node: 1, "no-element": 5 });
  assert.deepEqual(loss.elements, ['`a#a "Go"`', '`a "Go"`', '`a#b "Go"`', '`a#c "Go"`', '`a#d "Go"`']);
  assert.match(out.text, /\(the browser's answer: timeout 2, node 1, no-element 5; elements: `a#a "Go"`, `a "Go"`/);
});

test("a lost focus move recorded without a resolution is counted as none, and says so", () => {
  const out = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin", cause: "no-node" }), lost(1210, { event: "focusin", cause: "no-node", resolution: "node" })], null);
  assert.deepEqual((out.json.lostEvents as WithByResolution[])[0].byResolution, { none: 1, node: 1 });
  assert.match(out.text, /\(the browser's answer: node 1\)\./);
});

test("a lost key has neither the browser's answer nor an element", () => {
  const loss = (describe(w("t", 1000, 2000), [lost(1200)], null).json.lostEvents as ManifestWithRepository[])[0];
  assert.deepEqual([loss.byResolution, loss.elements], [undefined, undefined]);
});

test("a focus move that is no stop of the predicted walk says which one, and not that what came after it is missing (A11-623)", () => {
  const out = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin", cause: "silent" }), lost(1210, { event: "focusin", cause: "same-node" }), lost(1220, { event: "focusin", cause: "same-node" })], null);
  assert.deepEqual((out.json.lostEvents as WithCauseCount[]).map((l) => [l.cause, l.count]), [["silent", 1], ["same-node", 2]]);
  assert.match(out.text, /1 event of this test was not told \(1 focus move\): NVDA said nothing when the focus moved to it\. It is not among the predicted stops\.\n/);
  assert.match(out.text, /2 events of this test were not told \(2 focus moves\): the element that took the focus was the one that already had it\. They are not among the predicted stops\.\n/);
  assert.doesNotMatch(out.text, /missing what came after/);
});

test("a focus move on an element the browser leaves out of its tree is said to be that, with each of the browser's reasons once", () => {
  const hidden = (t: number, url: string, reasons: string[]) => lost(t, { event: "focusin", cause: "ignored", url, reasons });
  const records = [hidden(1200, "http://x/", ["notRendered"]), hidden(1210, "http://x/", ["notRendered", "uninteresting"]), hidden(1300, "http://y/", ["inertElement", "notRendered"])];
  const out = describe(w("t", 1000, 2000), records, null);
  assert.deepEqual((out.json.lostEvents as WithReasons[]).map((l) => l.reasons), [["notRendered", "uninteresting"], ["inertElement", "notRendered"]]);
  assert.match(out.text, /3 events of this test were not told \(3 focus moves\): the browser leaves the element that took the focus out of the accessibility tree \(notRendered, uninteresting, inertElement\)\./);
});

test("a hidden element with no reason given is said with no brackets", () => {
  const { text } = describe(w("t", 1000, 2000), [lost(1200, { event: "focusin", cause: "ignored", reasons: [] })], null);
  assert.match(text, /out of the accessibility tree\. The predicted speech/);
});

test("speech told from an earlier tree says which, and speech told from the newest says nothing of it", () => {
  const out = describe(w("t", 1000, 2000), [{ ...speech(1100, 1, "Save, button"), treeAt: 1050 }, speech(1200, 1, "Open, button")], null);
  assert.deepEqual((out.json.predictedSpeech as WithTreeAtMs[]).map((s) => s.treeAtMs), [50, undefined]);
});

test("a test that lost nothing says nothing of loss", () => {
  const out = describe(w("t", 1000, 2000), [speech(1100, 1, "Save, button")], null);
  assert.deepEqual(out.json.lostEvents, []);
  assert.doesNotMatch(out.text, /not told|were lost|did not reach the end/);
  assert.ok(!("runtimeFailure" in out.json));
});

test("a test of a runtime that did not reach the end of the run says its events may be missing", () => {
  const out = describe(w("t", 0, 1), [], null, { runtimeFailure: "the runtime exited 1" });
  assert.match(out.text, /^The runtime did not reach the end of the run \(the runtime exited 1\): events of this test may be missing/m);
  assert.equal(out.json.runtimeFailure, "the runtime exited 1");
});

const notMade = (t: number, page: number, url: string): RuntimeRecord => ({ kind: "sweep-skipped", t, treeAt: t, page, url, trigger: "route", reason: "the sweep failed: boom" });
const swept = (t: number, stops: Record<string, string[]> = {}): RuntimeRecord => ({ kind: "sweep", t, page: 1, trigger: "load", url: "http://x/", lists: {}, counts: {}, stops, keys: 3, notDelivered: 0, ms: 30 });

test("a sweep that was not made is told in the report of the test whose page it was, with why (A11-611)", () => {
  const first = w("first", 1000, 2000), second = w("second", 4000, 5000);
  const { byWindow } = assign([notMade(1500, 1, "http://x/a"), notMade(4500, 2, "http://x/b")], [first, second]);
  const out = describe(first, byWindow.get(first)!, null);
  assert.deepEqual(out.json.sweepsNotMade, [{ atMs: 500, trigger: "route", url: "http://x/a", reason: "the sweep failed: boom" }]);
  assert.match(out.text, /^\+0\.50s {2}sweep \(route\) http:\/\/x\/a: not made: the sweep failed: boom$/m);
  assert.doesNotMatch(out.text, /x\/b/);
  assert.deepEqual(out.json.sweeps, []);
  assert.deepEqual(evidenceFieldsIn(out.json), []);
});

test("a sweep that was not made stands among the sweeps in time order", () => {
  const out = describe(w("t", 1000, 2000), [swept(1600), notMade(1300, 1, "http://x/a"), swept(1100)], null);
  assert.deepEqual(out.text.match(/^\+\S+ {2}sweep \(\w+\) \S+: (not made|nothing found)/gm), ["+0.10s  sweep (load) http://x/: nothing found", "+0.30s  sweep (route) http://x/a: not made", "+0.60s  sweep (load) http://x/: nothing found"]);
});

test("a sweep that was cut short says which kinds may be incomplete, and why (A11-611)", () => {
  const stops = { heading: ["exhausted", "silent"], link: ["exhausted", "deadline"], list: ["deadline", "deadline"], frame: ["error", "exhausted"] };
  const out = describe(w("t", 1000, 2000), [swept(1100, stops)], null);
  assert.deepEqual((out.json.sweeps as WithCutShort[])[0]!.cutShort, [{ reason: "the sweep's time ran out", kinds: ["links", "lists"] }, { reason: "a key of the sweep failed", kinds: ["frames"] }]);
  assert.match(out.text, /^ {4}cut short, so these may be incomplete: links, lists \(the sweep's time ran out\)$/m);
  assert.match(out.text, /^ {4}cut short, so these may be incomplete: frames \(a key of the sweep failed\)$/m);
});

test("a sweep that came to the end of its lists is not said to be cut short", () => {
  const out = describe(w("t", 1000, 2000), [swept(1100, { heading: ["exhausted", "silent"], link: ["repeat", "cap"] })], null);
  assert.ok(!("cutShort" in (out.json.sweeps as object[])[0]!));
  assert.doesNotMatch(out.text, /cut short/);
});

test("a test of a runtime that did not reach the end of the run says its sweeps may be missing too (A11-611)", () => {
  assert.match(describe(w("t", 0, 1), [], null, { runtimeFailure: "the runtime exited 1" }).text, /Sweeps of its pages may be missing too\./);
});

// ---- a sweep that found next to nothing, and the trees a sweep was made from (A11-606)

const tree = (nodes: number, seq: number, t: number) => ({ nodes, content: nodes - 2, seq, t, docLoaded: true, why: ["mutation"] });

test("a sweep that found next to nothing on a page with content says so under its line, and its row in the JSON report carries it", () => {
  const record = { ...swept(1100), nearlyEmpty: { treeNodes: 412 } };
  const out = describe(w("t", 1000, 2000), [record], null);
  assert.match(out.text, /^\+0\.10s {2}sweep \(load\) http:\/\/x\/: nothing found\n {4}almost nothing found on a page whose tree had 412 nodes: this page's lists are not a prediction of it$/m);
  assert.deepEqual((out.json.sweeps as WithNearlyEmpty[])[0]!.nearlyEmpty, { treeNodes: 412 });
});

test("a load of a page that was only a modal dialog says so, neutrally, and is not told to be nearly empty (A11-614)", () => {
  const record = { ...swept(1100), tree: { ...tree(20, 1, 1050), dialogOnly: true } };
  const out = describe(w("t", 1000, 2000), [record], null);
  assert.match(out.text, /^ {4}the page was behind a modal dialog when NVDA would read it: like NVDA, only the dialog is listed$/m);
  assert.doesNotMatch(out.text, /almost nothing found|not a prediction/);
  const row = (out.json.sweeps as Record<string, unknown>[])[0]!;
  assert.equal((row.tree as WithDialogOnly).dialogOnly, true);
  assert.ok(!("nearlyEmpty" in row));
});

test("a load of a page whose notice opened after it says how long after, to a tenth of a second, and its row carries the time (A11-686)", () => {
  const record = { ...swept(1100), tree: { ...tree(20, 1, 1050), dialogOnly: true }, noticeAfterMs: 2349 };
  const out = describe(w("t", 1000, 2000), [record], null);
  assert.match(out.text, /^ {4}the page was behind a modal dialog when NVDA would read it: like NVDA, only the dialog is listed \(it opened 2\.3 s after the page\)$/m);
  assert.equal((out.json.sweeps as WithNoticeAfterMs[])[0]!.noticeAfterMs, 2349);
});

test("the note of a modal dialog is of a load only, and a tree that is not a dialog alone has none", () => {
  const dialog = { ...swept(1100), trigger: "dialog", tree: { ...tree(20, 1, 1050), dialogOnly: true } };
  assert.doesNotMatch(describe(w("t", 1000, 2000), [dialog], null).text, /modal dialog/);
  assert.doesNotMatch(describe(w("t", 1000, 2000), [{ ...swept(1100), tree: tree(80, 1, 1050) }], null).text, /modal dialog/);
});

test("a sweep made under the fleet's step plan carries it in its row, and one with none carries no `planned` (A11-805)", () => {
  const planned = { plan: { caps: { link: 30 }, forward: { link: "fromHere" } }, lists: { links: ["One, link"] }, walks: { link: { forward: "fromHere", prevStop: "budget", nextStop: "exhausted" } } };
  const rows = describe(w("t", 1000, 2000), [{ ...swept(1100), planned }, swept(1200)], null).json.sweeps as Record<string, unknown>[];
  assert.deepEqual(rows[0]!.planned, planned);
  assert.ok(!("planned" in rows[1]!));
});

test("a sweep that did not find next to nothing says nothing of it", () => {
  const out = describe(w("t", 1000, 2000), [swept(1100)], null);
  assert.doesNotMatch(out.text, /almost nothing found/);
  assert.ok(!("nearlyEmpty" in (out.json.sweeps as object[])[0]!));
});

test("the row of a sweep says which trees it was made from, with the times of the test's own clock, and what ended its state", () => {
  const record = { ...swept(1100), tree: tree(80, 1, 1050), fullest: tree(80, 1, 1050), last: tree(17, 3, 1900), trees: 3, endedBy: "quiet", retried: { sweptNodes: 15, treeNodes: 78 } };
  const row = (describe(w("t", 1000, 2000), [record], null).json.sweeps as Record<string, unknown>[])[0]!;
  assert.deepEqual(row.tree, { nodes: 80, content: 78, seq: 1, docLoaded: true, why: ["mutation"], atMs: 50 });
  assert.deepEqual(row.last, { nodes: 17, content: 15, seq: 3, docLoaded: true, why: ["mutation"], atMs: 900 });
  assert.deepEqual([row.trees, row.endedBy, row.retried], [3, "quiet", { sweptNodes: 15, treeNodes: 78 }]);
  assert.equal((row.fullest as WithSeq).seq, 1);
});

test("the row of a sweep with no such fields has none", () => {
  const row = (describe(w("t", 1000, 2000), [swept(1100)], null).json.sweeps as Record<string, unknown>[])[0]!;
  for (const field of ["tree", "fullest", "last", "trees", "endedBy", "retried", "nearlyEmpty", "late"]) assert.ok(!(field in row), field);
});

test("a load that was swept again after its page changed says so, in the text and in its row (A11-609)", () => {
  const record = { ...swept(1100), late: { quietNodes: 612 } };
  const out = describe(w("t", 1000, 2000), [record], null);
  assert.match(out.text, /^ {4}the page changed after its load went quiet \(it had 612 nodes then\): this is its load swept again, and the one before it is of the page as it was$/m);
  assert.deepEqual((out.json.sweeps as WithLate[])[0]!.late, { quietNodes: 612 });
});

test("a sweep that was not made again says nothing of it", () => {
  assert.doesNotMatch(describe(w("t", 1000, 2000), [swept(1100)], null).text, /changed after its load went quiet/);
});

// A11-645: agreement mode's diagnostics of a focus move and of a page
test("a focus move's geometry and a page's facts are reported with the test's own times", () => {
  const moved = { ...speech(1100, 1, "Fees, link"), focusGeometry: { before: { offscreen: true, treeAt: 1050 }, after: null, staysOffScreen: false } };
  const facts: RuntimeRecord = { kind: "page-facts", t: 1200, page: 1, url: "http://x/", scrollBehavior: "smooth" };
  const { json } = describe(w("t", 1000, 2000), [moved, facts], null);
  assert.deepEqual((json.predictedSpeech as Record<string, unknown>[])[0].focusGeometry, { before: { offscreen: true, treeAtMs: 50 }, after: null, staysOffScreen: false });
  assert.deepEqual((json as Record<string, unknown>).pageFacts, [{ atMs: 200, url: "http://x/", scrollBehavior: "smooth" }]);
});

test("a focus move's geometry says how the page's reading ended, or that there was none (A11-1082)", () => {
  for (const reading of [{ ended: "still", waitedMs: 112, costMs: 1.5 }, null]) {
    const moved = { ...speech(1100, 1, "Fees, link"), focusGeometry: { before: null, after: null, staysOffScreen: true, reading, answeredBy: "tree" } };
    const { json } = describe(w("t", 1000, 2000), [moved], null);
    assert.deepEqual((json.predictedSpeech as Record<string, unknown>[])[0].focusGeometry, { before: null, after: null, staysOffScreen: true, reading, answeredBy: "tree" });
  }
});

test("a run that records neither has a report without them", () => {
  const { json } = describe(w("t", 1000, 2000), [speech(1100, 1, "Fees, link")], null);
  assert.equal("focusGeometry" in (json.predictedSpeech as object[])[0], false);
  assert.equal("pageFacts" in json, false);
});

test("a sweep's row says how the reading of the page before it ended, and a record with none gives no `readThrough` (A11-816)", () => {
  const readThrough = { stop: "deadline", steps: 90 };
  const rows = describe(w("t", 1000, 2000), [{ ...swept(1100), readThrough }, swept(1200)], null).json.sweeps as Record<string, unknown>[];
  assert.deepEqual(rows[0]!.readThrough, readThrough);
  assert.ok(!("readThrough" in rows[1]!));
});

test("what a load swept from a dialog says of the choice reaches its row (A11-1064)", () => {
  const rooted = { seenBeforeKeys: false, outside: { headings: 2, landmarks: 1, links: 3, formFields: 0, lists: 1, graphics: 4 } };
  const sweep: RuntimeRecord = { kind: "sweep", t: 1100, page: 1, url: "http://x/", trigger: "load", lists: {}, counts: {}, census: {}, keys: 0, notDelivered: 0, ms: 1, tree: { t: 1100, dialogOnly: true, rooted } };
  const [row] = describe(w("t", 1000, 2000), [sweep], null).json.sweeps as WithTree[];
  assert.deepEqual(row!.tree, { dialogOnly: true, rooted, atMs: 100 });
});

test("a press Foresay never heard has a line of its own and its key by name (A11-1162)", () => {
  const out = describe(w("t", 1000, 2000), [{ kind: "lost", t: 2000, url: "http://x/", event: "keydown", cause: "unheard", key: "Tab" }], null);
  assert.deepEqual(out.json.lostEvents, [{ cause: "unheard", count: 1, byKind: { keydown: 1 }, atMs: 1000, url: "http://x/", byKey: { Tab: 1 } }]);
  assert.match(out.text, /1 event of this test was not told \(1 key\): the test pressed the keys, and the page never told Foresay of them\./);
});
