import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { ANNOTATION, ATTACH_JSON, ATTACH_TEXT } from "@a11ign/foresay/integration";
import type { FullConfig } from "@playwright/test/reporter";

import AnnouncementsReporter, { NOTHING_ASKED } from "./reporter.ts";
import type { Annotation, Attachment, EndOfRunOptions, Run, WithFailure, WithLostEvents, WithRuntimes, WithSkippedSweeps, Worker } from "./reporter.types.ts";
import { RUN_ENV } from "./run.ts";

/** `n` steps of Playwright's own form of a press. */
const pressSteps = (n: number) => Array.from({ length: n }, () => ({ category: "pw:api", title: 'Press "Tab"', params: { key: "Tab" }, steps: [] }));

/** Ends a run of tests for each runtime (one, unless `tests` says more), each runtime answering its drain with `lost` events and, where it failed, why, and with what it heard where it says. Each test's window is 0 to 1 ms and the next one's after it. */
async function endOfRun(workers: Worker[], options: EndOfRunOptions = {}) {
  const reporter = new AnnouncementsReporter({ bundle: "/no/bundle", ...options });
  const directory = mkdtempSync(join(tmpdir(), "ae-reporter-"));
  const runtimes = workers.map((worker) => ({ bootMs: worker.bootMs ?? 1, failure: worker.failure ?? null, records: worker.records ?? [{ kind: "start", what: "devtools", t: 0 }], ready: Promise.resolve(1), drain: async () => ({ lostEvents: worker.lost, failedSweeps: worker.failedSweeps, skippedSweeps: worker.skippedSweeps, ...(worker.heard && { heard: worker.heard }) }), stop: async () => {} }));
  const seen = workers.flatMap((worker, w) => Array.from({ length: worker.tests ?? 1 }, (_, i) => ({ test: { annotations: [] as Annotation[] }, result: { attachments: [] as Attachment[], workerIndex: w, steps: [...(worker.opened ? [{ category: "pw:api", title: "Create page" }] : []), ...pressSteps(worker.pressed ?? 0), ...(worker.steps ?? [])] }, worker: w, window: { title: `t${w}${i ? `.${i}` : ""}`, start: i * 100_000, end: i * 100_000 + 1 } })));
  Object.assign(reporter, { dir: directory, runtimes, seen });
  const said: string[] = [], log = console.log, error = console.error;
  console.log = console.error = (line: string) => { said.push(line); };
  try { await reporter.onEnd(); } finally { console.log = log; console.error = error; }
  const texts = seen.map((s) => s.result.attachments.find((a) => a.name === ATTACH_TEXT)!.body.toString());
  const jsons = seen.map((s) => JSON.parse(s.result.attachments.find((a) => a.name === ATTACH_JSON)!.body.toString()));
  return { run: JSON.parse(readFileSync(join(directory, "run.json"), "utf8")), said: said.join("\n"), texts, jsons, annotations: seen.map((s) => s.test.annotations) };
}

test("the run's summary and its last line say how many events were not told (A11-591)", async () => {
  const { run, said } = await endOfRun([{ lost: 3 }, { lost: 2 }]);
  assert.deepEqual([run.lostEvents, run.workers.map((x: WithLostEvents) => x.lostEvents)], [5, [3, 2]]);
  assert.match(said, /2 tests, 0 flags, 5 events not told \(see run\.json\); the runtime waited/);
});

test("a run that lost nothing does not speak of loss", async () => {
  const { run, said } = await endOfRun([{ lost: 0 }]);
  assert.equal(run.lostEvents, 0);
  assert.match(said, /0 flags; the runtime waited/);
});

test("a runtime that counts no lost events, as one of an older bundle, leaves the total a number", async () => {
  assert.equal((await endOfRun([{}, { lost: 2 }])).run.lostEvents, 2);
});

test("the run's last line says how many sweeps were not made, with what else is missing (A11-598)", async () => {
  assert.match((await endOfRun([{ lost: 0, failedSweeps: 2 }, { lost: 0, failedSweeps: 1 }])).said, /0 flags, 3 sweeps not made \(see run\.json\); the runtime waited/);
  assert.match((await endOfRun([{ lost: 4, failedSweeps: 1 }])).said, /0 flags, 4 events not told, 1 sweeps not made \(see run\.json\);/);
});

test("the run's last line counts the sweeps the bound refused with those that failed (A11-611)", async () => {
  const { run, said } = await endOfRun([{ lost: 0, skippedSweeps: 2, failedSweeps: 1 }, { lost: 0, skippedSweeps: 1 }]);
  assert.match(said, /0 flags, 4 sweeps not made \(see run\.json\); the runtime waited/);
  assert.deepEqual(run.workers.map((x: WithSkippedSweeps) => x.skippedSweeps), [2, 1]);
});

test("a runtime that never ran is said not to have run", async () => {
  const { said } = await endOfRun([{ lost: 0, bootMs: 0, failure: "the runtime exited 1 before it was ready" }]);
  assert.match(said, /runtime 0 did not run .*No speech is attached for its tests\./);
});

test("the tests of a runtime that did not reach the end of the run say so, and the others do not", async () => {
  const { run, said, texts } = await endOfRun([{ lost: 0, failure: "the runtime exited 1" }, { lost: 0 }]);
  assert.match(texts[0]!, /did not reach the end of the run \(the runtime exited 1\)/);
  assert.doesNotMatch(texts[1]!, /did not reach the end/);
  assert.deepEqual(run.workers.map((x: WithFailure) => x.failure), ["the runtime exited 1", undefined]);
  assert.match(said, /runtime 0 did not reach the end of the run \(the runtime exited 1\)/);
});

const deaf = { heard: [{ page: 1, t: 10, url: "http://x/", keys: 0, focusMoves: 0 }], pressed: 162 };
const SENTENCE = "this prediction is nearly silent. The test pressed 162 keys and Foresay heard 0 of them, so what NVDA would say is mostly missing here. Do not read this as a page with nothing to announce; run the test again.";

test("a test that pressed keys no page heard says so under its name, in its JSON, its annotations, run.json and the closing line (A11-807)", async () => {
  const { run, said, texts, jsons, annotations } = await endOfRun([deaf]);
  assert.deepEqual(texts[0]!.split("\n").slice(1, 3), ["test: t0", `WARNING: ${SENTENCE}`]);
  assert.deepEqual(jsons[0].nearlySilent, { cause: "unheard", keysPressed: 162, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 });
  assert.deepEqual(annotations[0], [{ type: ANNOTATION, description: `nearly-silent: ${SENTENCE}` }]);
  assert.equal(run.nearlySilentTests, 1);
  assert.equal(run.flags, 0);      // a flag is about the page, and this is about Foresay
  assert.match(said, /1 tests, 0 flags, 1 test nearly silent \(see run\.json\); the runtime waited/);
  assert.match(said, /foresay: "t0": this prediction is nearly silent\./);
});

test("a test whose page's focus moves were heard and not told says so in the words of its cause", async () => {
  const records = [{ kind: "start", what: "devtools", t: 0 }, { kind: "speech", t: 5, cause: "focus", page: 1 }, { kind: "speech", t: 6, cause: "focus", page: 1 }];
  const { texts, jsons } = await endOfRun([{ records, heard: [{ page: 1, t: 1, url: "http://x/", keys: 168, focusMoves: 160 }], pressed: 162 }]);
  assert.match(texts[0]!, /WARNING: this prediction is nearly silent\. The page reported 160 focus moves and Foresay predicted speech for 2 of them, so what/);
  assert.equal(jsons[0].nearlySilent.cause, "untold");
});

test("a test is not failed by it: the attachments and annotations are added and the result is left as it is", async () => {
  const { annotations } = await endOfRun([deaf]);
  assert.deepEqual(annotations[0]!.map((a) => a.type), [ANNOTATION]);
});

test("a run that heard what its tests pressed is as it was: no warning, no field, a closing line without the count", async () => {
  const { run, said, texts, jsons, annotations } = await endOfRun([{ heard: [{ page: 1, t: 10, url: "http://x/", keys: 168, focusMoves: 160 }], pressed: 162, records: [{ kind: "start", what: "devtools", t: 0 }, ...Array.from({ length: 160 }, (_, i) => ({ kind: "speech", t: 11 + i, cause: "focus", page: 1 }))] }]);
  assert.doesNotMatch(texts[0]!, /WARNING|nearly silent/);
  assert.equal("nearlySilent" in jsons[0], false);
  assert.deepEqual(annotations[0], []);
  assert.equal(run.nearlySilentTests, 0);
  assert.doesNotMatch(said, /nearly silent/);
  assert.match(said, /1 tests, 0 flags; the runtime waited/);
});

test("a runtime of an older bundle, which says nothing of what it heard, is not judged", async () => {
  const { run, said, texts } = await endOfRun([{ pressed: 162 }]);
  assert.doesNotMatch(texts[0]!, /nearly silent/);
  assert.equal(run.nearlySilentTests, 0);
  assert.doesNotMatch(said, /nearly silent/);
});

test("a runtime that failed is not judged: its own failure is what the report says", async () => {
  const { texts } = await endOfRun([{ ...deaf, failure: "the runtime exited 1" }]);
  assert.doesNotMatch(texts[0]!, /nearly silent/);
});

test("a test the runtime never reached is not judged", async () => {
  const { texts } = await endOfRun([{ ...deaf, heard: [], records: [] }]);
  assert.doesNotMatch(texts[0]!, /nearly silent/);
});

test("the terminal names at most 5 tests that are nearly silent and then counts the rest", async () => {
  const { run, said } = await endOfRun([{ ...deaf, tests: 7, heard: Array.from({ length: 7 }, (_, i) => ({ page: i + 1, t: i * 100_000 + 10, url: "http://x/", keys: 0, focusMoves: 0 })) }]);
  assert.equal(run.nearlySilentTests, 7);
  assert.equal(said.split("\n").filter((line) => line.startsWith('foresay: "t0')).length, 5);
  assert.match(said, /foresay: and 2 more tests are nearly silent/);
  assert.match(said, /7 tests, 0 flags, 7 tests nearly silent \(see run\.json\)/);
});

test("the closing line puts the count beside the events not told", async () => {
  assert.match((await endOfRun([{ ...deaf, lost: 4 }])).said, /0 flags, 4 events not told, 1 test nearly silent \(see run\.json\);/);
});

const NOT_REACHED = "Foresay did not reach this test's browser, so no speech is predicted here. Do not read this as a page with nothing to announce.";

test("a test whose browser was never reached says so under its name, in its JSON, its annotations, run.json, the closing line and the terminal (A11-945)", async () => {
  const { run, said, texts, jsons, annotations } = await endOfRun([{ opened: true, records: [] }, { opened: true, records: [{ kind: "start", what: "tree-source", t: 0 }] }]);
  assert.deepEqual(texts[0]!.split("\n").slice(1, 3), ["test: t0", `WARNING: ${NOT_REACHED}`]);
  assert.equal(jsons[0].browserNotReached, true);
  assert.deepEqual(annotations[0], [{ type: ANNOTATION, description: `browser-not-reached: ${NOT_REACHED}` }]);
  assert.doesNotMatch(texts[1]!, /did not reach/);
  assert.equal("browserNotReached" in jsons[1], false);
  assert.equal(run.browserNotReachedTests, 1);
  assert.match(said, /2 tests, 0 flags, 1 test with no browser reached \(see run\.json\);/);
  assert.match(said, /foresay: "t0": Foresay did not reach this test's browser/);
});

test("a test of a runtime that failed is not said to have an unreached browser: the failure is what the report says", async () => {
  const { run, texts } = await endOfRun([{ opened: true, records: [], failure: "the runtime exited 1" }]);
  assert.doesNotMatch(texts[0]!, /did not reach this test's browser/);
  assert.equal(run.browserNotReachedTests, 0);
});

test("the terminal names at most 5 tests with no browser reached and then counts the rest", async () => {
  const { said } = await endOfRun([{ opened: true, records: [], tests: 7 }]);
  assert.equal(said.split("\n").filter((line) => line.startsWith('foresay: "t0')).length, 5);
  assert.match(said, /foresay: and 2 more tests did not reach their browser/);
});

test("each worker slot of a run has a mark of its own, two runs share none, and no port is published (A11-945)", async () => {
  const bundle = mkdtempSync(join(tmpdir(), "ae-reporter-bundle-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "python", "bin", "python3"), `#!/bin/sh\necho '{"type":"ready","protocol":1,"bootMs":1}'\nread line\n`, { mode: 0o755 });
  const before = process.env[RUN_ENV];
  const published = async () => {
    const reporter = new AnnouncementsReporter({ bundle });
    await reporter.onBegin({ rootDir: mkdtempSync(join(tmpdir(), "ae-reporter-run-")), workers: 2 } as FullConfig);
    const run = JSON.parse(process.env[RUN_ENV]!) as Run;
    await Promise.all((reporter as unknown as WithRuntimes).runtimes.map(async (r) => { await r.ready; await r.stop(); }));
    return run;
  };
  try {
    const first = await published(), second = await published();
    assert.equal(new Set([...first.marks, ...second.marks]).size, 4);
    assert.equal("ports" in first, false);
  } finally {
    if (before === undefined) delete process.env[RUN_ENV]; else process.env[RUN_ENV] = before;
  }
});

test("a run with `scrollAsNvda` on in which no list was asked for says so once, and no other run does (A11-1127)", async () => {
  const count = (said: string) => said.split(NOTHING_ASKED).length - 1;
  assert.equal(count((await endOfRun([{ lost: 0 }, { lost: 0 }], { scrollAsNvda: true })).said), 1);
  assert.equal(count((await endOfRun([{ lost: 0 }])).said), 0);
  for (const kind of ["sweep", "sweep-skipped"]) {
    const asked = { kind, trigger: "asked", t: 0, url: "http://x/", lists: {}, counts: {}, reason: "the page navigated" };
    assert.equal(count((await endOfRun([{ records: [asked] }], { scrollAsNvda: true })).said), 0);
  }
});

test("the run summary says it was read with `scrollAsNvda`, and says nothing of it otherwise: the scoring reads that (A11-1127)", async () => {
  assert.equal((await endOfRun([{ lost: 0 }], { scrollAsNvda: true })).run.scrollAsNvda, true);
  assert.ok(!("scrollAsNvda" in (await endOfRun([{ lost: 0 }])).run));
});

test("a key the test pressed and no page told of is in lostEvents, run.json and the closing line (A11-1162)", async () => {
  const { run, said, texts, jsons, annotations } = await endOfRun([{ lost: 0, pressed: 162, heard: [{ page: 1, t: 0, url: "http://x/", keys: 161, focusMoves: 0, byKey: { Tab: 161 } }] }]);
  assert.deepEqual(jsons[0].lostEvents, [{ cause: "unheard", count: 1, byKind: { keydown: 1 }, atMs: 1, url: "http://x/", byKey: { Tab: 1 } }]);
  assert.match(texts[0]!, /the page never told Foresay of them/);
  assert.deepEqual([run.unheardKeys, run.lostEvents, run.nearlySilentTests], [1, 0, 0]);      // `lostEvents` stays the runtime's own count
  assert.match(said, /0 flags, 1 key pressed and not heard \(see run\.json\); the runtime waited/);
  assert.deepEqual(annotations[0], []);
});

test("a run whose presses were all heard says nothing of unheard keys", async () => {
  const { run, said, jsons } = await endOfRun([{ lost: 0, pressed: 3, heard: [{ page: 1, t: 0, url: "http://x/", keys: 3, focusMoves: 0, byKey: { Tab: 3 } }] }]);
  assert.deepEqual([run.unheardKeys, jsons[0].lostEvents], [0, []]);
  assert.doesNotMatch(said, /not heard/);
});

test("two tests that share a page claim nothing of each other (A11-1162)", async () => {
  const shared = [{ page: 1, t: 0, url: "http://x/", keys: 5, focusMoves: 0, byKey: { Tab: 5 } }];
  const { run, jsons } = await endOfRun([{ lost: 0, tests: 2, pressed: 3, heard: shared }]);
  assert.equal(run.unheardKeys, 0);      // the second test's window holds no page and no start of the runtime: nothing is said of it
  assert.deepEqual(jsons.map((j) => j.lostEvents), [[], []]);
});

test("a key one test heard beyond its own presses is claimed for no test of the worker (A11-1162)", async () => {
  const pages: NonNullable<Worker["heard"]> = [{ page: 1, t: 0, url: "http://x/", keys: 6, focusMoves: 0, byKey: { Tab: 6 } }, { page: 2, t: 100_000, url: "http://y/", keys: 0, focusMoves: 0, byKey: {} }];
  const { run, jsons } = await endOfRun([{ lost: 0, tests: 2, pressed: 3, heard: pages }]);
  assert.equal(run.unheardKeys, 0);
  assert.deepEqual(jsons.map((j) => j.lostEvents), [[], []]);
});

test("a test that reached the runtime with no page heard has its lost keys at no address (A11-1162)", async () => {
  const { jsons } = await endOfRun([{ lost: 0, pressed: 2, heard: [] }]);
  assert.deepEqual(jsons[0].lostEvents, [{ cause: "unheard", count: 2, byKind: { keydown: 2 }, atMs: 1, url: null, byKey: { Tab: 2 } }]);
});

const LATE = "Foresay started listening 0.9 s after this test first pressed a key or opened a page, so what the test did before then is not predicted here.";

test("a test that typed before Foresay was listening says so under its name, in its JSON, its annotations, run.json and the closing line (A11-1233)", async () => {
  const records = [{ kind: "start", what: "devtools", t: 900 }];
  const typed = { category: "pw:api", title: 'Type "Ada"', params: { text: "Ada" }, startTime: new Date(0), steps: [] };
  const { run, said, texts, jsons, annotations } = await endOfRun([{ records, heard: [], steps: [typed] }]);
  const [text = ""] = texts;
  assert.deepEqual(text.split("\n").slice(1, 3), ["test: t0", `WARNING: ${LATE}`]);
  assert.match(text, /WARNING: typed speech is missing here\./);
  assert.deepEqual([jsons[0].startedLate, jsons[0].nearlySilent.cause], [{ lateByMs: 900 }, "untyped"]);
  assert.deepEqual(annotations[0]?.at(-1), { type: ANNOTATION, description: `late-start: ${LATE}` });
  assert.equal(run.startedLateTests, 1);
  assert.match(said, /1 test begun before Foresay was listening \(see run\.json\)/);
  assert.match(said, /foresay: "t0": Foresay started listening/);
});

test("the reporter makes no claim of typing where a worker heard characters that no test of it typed", async () => {
  const heard = [{ page: 1, t: 200_000_000, url: "http://x/", keys: 3, focusMoves: 0, byKey: { character: 3 } }];
  const typed = { category: "pw:api", title: 'Type "Ada"', params: { text: "Ada" }, startTime: new Date(0), steps: [] };
  const { jsons } = await endOfRun([{ heard, steps: [typed] }]);
  assert.equal(jsons[0].nearlySilent, undefined);
});
