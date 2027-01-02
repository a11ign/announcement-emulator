/**
 * A11-646: replay_report.mjs makes the report of a batch again from the records of a replay, with the package's own format.ts: the same report when the records are the ones the run wrote, and a report in which only the
 * middleware's output of each test (its attachments and flag annotations) and the runtimes' predictor totals have changed when they are not.
 */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { annotationsFor, assign, attachments, describe } from "../../foresay-playwright/src/format.ts";
import type { Window } from "../../foresay-playwright/src/format.types.ts";
import type { RuntimeRecord } from "../src/runtime.types.ts";
import type { WithName, WithType } from "./replay_report.types.ts";

const script = join(import.meta.dirname, "replay_report.mjs");
const OTHER = { name: "test-walk.json", contentType: "application/json", body: Buffer.from('{"stops":3}').toString("base64") };
const base = Date.parse("2026-12-17T00:00:00.000Z");

/** What the runtime of a worker wrote: one page for each test, with the speech it predicted (and the flag for a test that was said nothing for). */
const records = (worker: number, says: string[]): RuntimeRecord[] => says.flatMap((text, n) => {
  const page = worker * 10 + n, t = base + worker * 100_000 + n * 5000 + 200;
  return [
    { kind: "speech", cause: "focus", t, page, text, utterances: [text], shape: ["NAME"], node: null, ms: 1.5 },
    { kind: "sweep", t: t + 10, page, trigger: "load", url: `http://capture-host/${page}`, lists: { links: [text] }, counts: { links: 1 }, census: {}, keys: 1, notDelivered: 0, ms: 40 },
    ...(text === "silent" ? [{ kind: "flag", t: t + 20, page, flag: "focus-without-name", detail: "an unnamed control", node: null }] : []),
  ];
});

const windowOf = (worker: number, n: number): Window => ({ title: `walk ${worker}.${n}`, start: base + worker * 100_000 + n * 5000, end: base + worker * 100_000 + n * 5000 + 4000 + 50 });

/** A Playwright JSON report of two workers with two tests each, as the reporter left it: the browser's own fields, an attachment of the suite's, and the middleware's two. */
function report(says: string[][]) {
  const specs = says.flatMap((texts, worker) => texts.map((_, n) => {
    const w = windowOf(worker, n);
    const output = describe(w, assign(records(worker, texts).filter((r) => r.kind !== "start"), [w]).byWindow.get(w) ?? [], null, {});
    const result = {
      workerIndex: worker, parallelIndex: worker, status: "passed", duration: 4000, errors: [], stdout: [], stderr: [], retry: 0, startTime: new Date(w.start).toISOString(),
      annotations: [], attachments: [OTHER, ...attachments(output).map((a) => ({ name: a.name, contentType: a.contentType, body: a.body.toString("base64") }))],
    };
    return { title: w.title, ok: true, tags: [], id: `${worker}${n}`, tests: [{ timeout: 30_000, annotations: [{ type: "note", description: "the test's own" }, ...annotationsFor(output.flags)], expectedStatus: "passed", status: "expected", results: [result] }] };
  }));
  return { config: { workers: 2 }, suites: [{ title: "corpus", specs }], errors: [] };
}

const run = { label: "run", wallMs: 9000, drainMs: 100, workers: [0, 1].map((i) => ({ bootMs: 800 + i, startup: { chromium: "160" }, snapshots: 10, speechMs: 99, sweepMs: [1], keys: 1, focusEvents: 1, unresolvedFocus: 0, earlierTreeFocus: 0, skippedSweeps: 0, lostSnapshots: 0, lostEvents: 0, failedSweeps: 0, drawnUnread: 0, treeReads: 77 })), tests: 4, flags: 0, lostEvents: 0, recordsOutsideAnyTest: 0 };

function made(live: unknown, replayed: Record<number, RuntimeRecord[]>, stats: Record<number, object> = {}) {
  const directory = mkdtempSync(join(tmpdir(), "ae-replay-report-"));
  try {
    for (const folder of ["batch", "replay"]) mkdirSync(join(directory, folder));
    writeFileSync(join(directory, "batch", "report.json"), JSON.stringify(live)); writeFileSync(join(directory, "batch", "run.json"), JSON.stringify(run));
    for (const [worker, rows] of Object.entries(replayed)) writeFileSync(join(directory, "replay", `records-${worker}.json`), JSON.stringify(rows, null, 1));
    for (const [worker, totals] of Object.entries(stats)) writeFileSync(join(directory, "replay", `stats-${worker}.json`), JSON.stringify(totals));
    const done = spawnSync(process.execPath, [script, join(directory, "batch"), join(directory, "replay"), join(directory, "out")], { encoding: "utf8" });
    assert.equal(done.status, 0, done.stderr);
    return { report: JSON.parse(readFileSync(join(directory, "out", "report.json"), "utf8")), run: JSON.parse(readFileSync(join(directory, "out", "run.json"), "utf8")) };
  } finally { rmSync(directory, { recursive: true, force: true }); }
}

const says = [["Home", "silent"], ["Basket", "Pay"]];
const live = report(says);
const recordsOfRun = { 0: records(0, says[0]!), 1: records(1, says[1]!) };

test("a report made again from the records it was made from is the report", () => {
  assert.deepEqual(made(live, recordsOfRun).report, live);
});

test("the flag a test was told is an annotation of its test, beside the test's own", () => {
  const flagged = live.suites[0]!.specs[1]!.tests[0]!.annotations;
  assert.deepEqual(flagged.map((a) => a.type), ["note", "predicted NVDA speech flag"]);
});

test("records that say other things change the attachments and the flags of the tests they belong to, and nothing else of the report", () => {
  const other = { ...recordsOfRun, 0: records(0, ["Start", "Next"]) };
  const again = made(live, other).report;
  const [was, now] = [live, again].map((r) => r.suites[0]!.specs);
  assert.notDeepEqual(now[0]!.tests[0]!.results[0]!.attachments, was[0]!.tests[0]!.results[0]!.attachments);
  assert.deepEqual(now[2]!.tests[0]!.results[0]!.attachments, was[2]!.tests[0]!.results[0]!.attachments, "the other worker's tests are as they were");
  assert.deepEqual(now[1]!.tests[0]!.annotations.map((a: WithType) => a.type), ["note"], "the flag is gone with the record that raised it");
  const text = Buffer.from(now[0]!.tests[0]!.results[0]!.attachments.find((a: WithName) => a.name === "predicted NVDA speech")!.body, "base64").toString();
  assert.match(text, /Start/);
  for (const field of ["startTime", "duration", "status", "errors", "workerIndex", "parallelIndex"] as const) assert.deepEqual(now[0]!.tests[0]!.results[0]![field], was[0]!.tests[0]!.results[0]![field], field);
  assert.deepEqual(now[0]!.tests[0]!.results[0]!.attachments[0], OTHER, "an attachment of the suite's own stays");
});

test("a record belongs to the test whose window holds its page's first record, as the reporter assigns it", () => {
  const stray = [...recordsOfRun[0], { kind: "speech", cause: "state", t: base + 2_000_000, page: 99, text: "nobody's", utterances: ["nobody's"], shape: ["NAME"], node: null }];
  const again = made(live, { ...recordsOfRun, 0: stray });
  assert.equal(again.run.recordsOutsideAnyTest, 1);
  assert.deepEqual(again.report, live);
});

test("the run summary takes the predictor's totals from the replay and keeps what the browser's side counted", () => {
  const totals = { snapshots: 12, speechMs: 5, sweepMs: [2, 3], keys: 4, focusEvents: 5, unresolvedFocus: 1, earlierTreeFocus: 0, skippedSweeps: 0, lostSnapshots: 2, lostEvents: 3, failedSweeps: 0, drawnUnread: 0, untoldTabs: 1 };
  const summary = made(live, recordsOfRun, { 0: totals }).run;
  assert.deepEqual({ ...summary.workers[0] }, { ...run.workers[0], ...totals });
  assert.deepEqual(summary.workers[1], run.workers[1], "a worker with no totals is as it was");
  assert.equal(summary.workers[0]!.treeReads, 77);
  assert.deepEqual([summary.lostEvents, summary.flags, summary.wallMs, summary.tests], [3, 1, 9000, 4]);
});

test("a replay keeps the keys the live report said were never heard, which no record of the runtime holds (A11-1162)", () => {
  const unheard: RuntimeRecord = { kind: "lost", t: windowOf(0, 0).end, url: "http://capture-host/0", event: "keydown", cause: "unheard", key: "Tab" };
  const withLoss = structuredClone(live), w = windowOf(0, 0);
  const output = describe(w, [...assign(records(0, says[0]!), [w]).byWindow.get(w)!, unheard], null, {});
  const result = withLoss.suites[0]!.specs[0]!.tests[0]!.results[0]!;
  result.attachments = [OTHER, ...attachments(output).map((a) => ({ name: a.name, contentType: a.contentType, body: a.body.toString("base64") }))];
  assert.deepEqual(made(withLoss, recordsOfRun).report, withLoss);
});
