import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { ATTACH_JSON } from "@a11ign/foresay/integration";

import AnnouncementsReporter from "./reporter.ts";
import type { MadeAttachment, MadeReport, MadeWorker } from "./reporter-memory.types.ts";

/** Ends a run of two tests for each of `workers`, at 0 s and 100 s (each runtime with `failure`, where one is given), and gives each test's speech and each worker's records file. */
async function endOfRun(workers: MadeWorker[], failure: string | null = null) {
  const reporter = new AnnouncementsReporter({ bundle: "/no/bundle" });
  const directory = mkdtempSync(join(tmpdir(), "ae-reporter-memory-"));
  const runtimes = workers.map((records) => ({ bootMs: 1, failure, records, ready: Promise.resolve(1), drain: async () => ({ lostEvents: 0 }), stop: async () => {} }));
  const seen = workers.flatMap((_, worker) => [made(worker, 0), made(worker, 100_000)]);
  Object.assign(reporter, { dir: directory, runtimes, seen });
  await quietly(reporter);
  return { heard: seen.map(heardBy), files: workers.map((_, i) => readFileSync(join(directory, `records-${i}.json`), "utf8")) };
}

/** A test of `worker` that ran for a second from `start`. */
function made(worker: number, start: number) {
  const result = { attachments: [] as MadeAttachment[], workerIndex: worker, steps: [] };
  return { test: { annotations: [] }, result, worker, window: { title: `w${worker} at ${start}`, start, end: start + 1000 } };
}

/** The speech the JSON report on a test's `result` holds. */
function heardBy({ result }: ReturnType<typeof made>): string[] {
  const report = result.attachments.find((a) => a.name === ATTACH_JSON);
  assert.ok(report);
  const { predictedSpeech } = JSON.parse(report.body.toString()) as MadeReport;
  return predictedSpeech.map((p) => p.text);
}

/** Ends the run of `reporter` without its closing line in this test's own output. */
async function quietly(reporter: AnnouncementsReporter): Promise<void> {
  const { log } = console;
  try {
    await endSilently(reporter);
  } finally { console.log = log; }
}

/** `reporter`'s end of run, with nothing said. */
async function endSilently(reporter: AnnouncementsReporter): Promise<void> {
  console.log = () => {};
  await reporter.onEnd();
}

const speech = (t: number, page: number, text: string) => ({ kind: "speech", t, page, cause: "focus", text });

test("each worker's records file holds its own records, as they arrived, and its tests hear only them, though both number their pages 1 and 2", async () => {
  const first = [speech(10, 1, "first"), speech(100_010, 2, "second")], other = [speech(100_020, 2, "fourth"), speech(20, 1, "third")];
  const { heard, files } = await endOfRun([first, other]);
  assert.deepEqual(files, [first, other].map((records) => JSON.stringify(records, null, 1)));
  assert.deepEqual(heard, [["first"], ["second"], ["third"], ["fourth"]]);
});

test("a runtime that failed still has its records written, and its test keeps the speech that arrived", async () => {
  const { heard, files } = await endOfRun([[speech(10, 1, "before it stopped")]], "the runtime exited 1");
  assert.deepEqual([heard, files.length], [[["before it stopped"], []], 1]);
});

test("a late record with an early time still moves its whole page to the earlier test", async () => {
  const { heard } = await endOfRun([[speech(100_010, 1, "arrived first"), speech(10, 1, "arrived late")]]);
  assert.deepEqual(heard, [["arrived late", "arrived first"], []]);
});
