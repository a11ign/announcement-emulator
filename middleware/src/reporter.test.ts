import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import AnnouncementsReporter from "./reporter.ts";
import { ATTACH_TEXT } from "./label.ts";

/** Ends a run of one test for each runtime, each runtime answering its drain with `lost` events and, where it failed, why. */
async function endOfRun(workers: { lost?: number; failedSweeps?: number; skippedSweeps?: number; failure?: string; bootMs?: number }[]) {
  const reporter = new AnnouncementsReporter({ bundle: "/no/bundle" });
  const dir = mkdtempSync(join(tmpdir(), "ae-reporter-"));
  const runtimes = workers.map((worker) => ({ bootMs: worker.bootMs ?? 1, failure: worker.failure ?? null, records: [], ready: Promise.resolve(1), drain: async () => ({ lostEvents: worker.lost, failedSweeps: worker.failedSweeps, skippedSweeps: worker.skippedSweeps }), stop: async () => {} }));
  const results = workers.map(() => ({ attachments: [] as { name: string; body: Buffer }[] }));
  const seen = results.map((result, worker) => ({ test: { annotations: [] }, result, worker, window: { title: `t${worker}`, start: 0, end: 1 } }));
  Object.assign(reporter, { dir, runtimes, seen });
  const said: string[] = [], log = console.log, error = console.error;
  console.log = console.error = (line: string) => { said.push(line); };
  try { await reporter.onEnd(); } finally { console.log = log; console.error = error; }
  const texts = results.map((r) => r.attachments.find((a) => a.name === ATTACH_TEXT)!.body.toString());
  return { run: JSON.parse(readFileSync(join(dir, "run.json"), "utf8")), said: said.join("\n"), texts };
}

test("the run's summary and its last line say how many events were not told (A11-591)", async () => {
  const { run, said } = await endOfRun([{ lost: 3 }, { lost: 2 }]);
  assert.deepEqual([run.lostEvents, run.workers.map((x: { lostEvents: number }) => x.lostEvents)], [5, [3, 2]]);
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
  assert.deepEqual(run.workers.map((x: { skippedSweeps: number }) => x.skippedSweeps), [2, 1]);
});

test("a runtime that never ran is said not to have run", async () => {
  const { said } = await endOfRun([{ lost: 0, bootMs: 0, failure: "the runtime exited 1 before it was ready" }]);
  assert.match(said, /runtime 0 did not run .*No speech is attached for its tests\./);
});

test("the tests of a runtime that did not reach the end of the run say so, and the others do not", async () => {
  const { run, said, texts } = await endOfRun([{ lost: 0, failure: "the runtime exited 1" }, { lost: 0 }]);
  assert.match(texts[0]!, /did not reach the end of the run \(the runtime exited 1\)/);
  assert.doesNotMatch(texts[1]!, /did not reach the end/);
  assert.deepEqual(run.workers.map((x: { failure?: string }) => x.failure), ["the runtime exited 1", undefined]);
  assert.match(said, /runtime 0 did not reach the end of the run \(the runtime exited 1\)/);
});
