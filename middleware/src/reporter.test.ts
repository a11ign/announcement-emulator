import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import AnnouncementsReporter from "./reporter.ts";
import { ATTACH_TEXT } from "./label.ts";

/** Ends a run of one test for each runtime, each runtime answering its drain with `lost` events and, where it failed, why. */
async function endOfRun(workers: { lost: number; failure?: string }[]) {
  const reporter = new AnnouncementsReporter({ bundle: "/no/bundle" });
  const dir = mkdtempSync(join(tmpdir(), "ae-reporter-"));
  const runtimes = workers.map((worker) => ({ bootMs: 1, failure: worker.failure ?? null, records: [], ready: Promise.resolve(1), drain: async () => ({ lostEvents: worker.lost }), stop: async () => {} }));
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

test("the tests of a runtime that did not reach the end of the run say so, and the others do not", async () => {
  const { run, said, texts } = await endOfRun([{ lost: 0, failure: "the runtime exited 1" }, { lost: 0 }]);
  assert.match(texts[0]!, /did not reach the end of the run \(the runtime exited 1\)/);
  assert.doesNotMatch(texts[1]!, /did not reach the end/);
  assert.deepEqual(run.workers.map((x: { failure?: string }) => x.failure), ["the runtime exited 1", undefined]);
  assert.match(said, /runtime 0 did not reach the end of the run \(the runtime exited 1\)/);
});
