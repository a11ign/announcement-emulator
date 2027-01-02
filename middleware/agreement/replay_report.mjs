// A11-646: the report of one batch of a reading (Playwright's report.json and the runtimes' run.json) made again from the records a replay of its recordings made. Everything of the report stays as the browser's run
// left it but what the middleware's reporter wrote after the run, from the runtime's records: each test's `predicted NVDA speech` attachments and `predicted NVDA speech flag` annotations. They are made by the package's
// own `assign`, `describe` and `attachments` (foresay-playwright/src/format.ts), so that a replayed report is written by the code a live one is.
//
//     node replay_report.mjs <batch dir> <replay dir> <out dir>
//
// <batch dir> holds the live batch's report.json and run.json; <replay dir> holds records-<i>.json (and stats-<i>.json, the totals of the replay's `drained`) for each worker i; the new report.json and run.json are
// written to <out dir>. Given the live records as <replay dir>, the report is the batch's own: that is the check that this makes a report as the reporter does (`replay_pass.py rebuild-check`).
import "../test-setup/core-from-source.mjs";

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { ANNOTATION, ATTACH_JSON } from "../src/label.ts";

const { annotationsFor, assign, attachments, describe } = await import("../../foresay-playwright/src/format.ts");
const { unheardRecords } = await import("../../foresay-playwright/src/silence.ts");
const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));
/** What of a runtime's totals is the predictor's: the replay's answer replaces them, and what the browser's side counted (`treeReads`, `bootMs`, `startup`) stays. */
export const PREDICTOR_STATS = ["snapshots", "speechMs", "sweepMs", "keys", "focusEvents", "unresolvedFocus", "earlierTreeFocus", "skippedSweeps", "lostEvents", "failedSweeps", "drawnUnread", "untoldTabs", "lostSnapshots"];

const bodyOf = (result, name) => result.attachments?.find((a) => a.name === name)?.body;
const jsonOf = (result) => { const body = bodyOf(result, ATTACH_JSON); return body === undefined ? null : JSON.parse(Buffer.from(body, "base64").toString("utf8")); };
const asAttachment = (made) => ({ name: made.name, contentType: made.contentType, body: made.body.toString("base64") });

function main([batch, replayed, out]) {
  const records = (i) => { const path = join(replayed, `records-${i}.json`); return existsSync(path) ? readJson(path) : []; };
  const stats = (i) => { const path = join(replayed, `stats-${i}.json`); return existsSync(path) ? readJson(path) : null; };
  const { report, flagged, unassigned } = rebuildReport(readJson(join(batch, "report.json")), records);
  mkdirSync(out, { recursive: true });
  writeFileSync(join(out, "report.json"), JSON.stringify(report));
  writeFileSync(join(out, "run.json"), JSON.stringify(rebuildRun(readJson(join(batch, "run.json")), flagged, unassigned, stats), null, 2));
}

/** The run summary with each worker's predictor totals from the replay, and the sums the reporter makes of them (`write`). */
export function rebuildRun(run, flagged, unassigned, statsOf) {
  const workers = run.workers.map((worker, i) => {
    const stats = statsOf(i);
    return stats ? { ...worker, ...Object.fromEntries(PREDICTOR_STATS.filter((key) => key in stats).map((key) => [key, stats[key]])) } : worker;
  });
  const lostEvents = workers.reduce((sum, w) => sum + (w.lostEvents ?? 0), 0);
  return { ...run, workers, flags: flagged, lostEvents, recordsOutsideAnyTest: unassigned };
}

/**
 * The report with the middleware's output of each test made from `recordsOf(worker)`. A test is the reporter's: its window is its start, its duration and 50 ms (`onTestEnd`), on the worker (`parallelIndex`) that ran
 * it; its title, the emulator, the agreement and the runtime's failure are what its live attachment says, which the reporter wrote from the same worker's run.
 */
export function rebuildReport(report, recordsOf) {
  const out = structuredClone(report), found = [...resultsOf(out)].map((entry) => ({ ...entry, was: jsonOf(entry.result) })).filter((entry) => entry.was);
  const byWorker = Map.groupBy(found, (entry) => entry.result.parallelIndex);
  let flagged = 0, unassigned = 0;
  for (const [worker, entries] of byWorker) {
    const windows = entries.map(({ result, was }) => { const start = Date.parse(result.startTime); return { title: was.test, start, end: start + result.duration + 50 }; });
    const owned = assign(recordsOf(worker).filter((rec) => rec.kind !== "start"), windows);
    unassigned += owned.unassigned;
    entries.forEach(({ test, result, was }, n) => {
      const note = { ...(was.agreement && { agreement: was.agreement }), ...(was.runtimeFailure && { runtimeFailure: was.runtimeFailure }) };
      // a replay has no steps of the test to count its presses by, and the runtime's records hold nothing of a key that never came: the live report's own entries are made records again (A11-1162)
      const unheard = (was.lostEvents ?? []).filter((loss) => loss.cause === "unheard").flatMap((loss) => unheardRecords(loss.byKey, windows[n].start + loss.atMs, loss.url));
      const output = describe(windows[n], [...(owned.byWindow.get(windows[n]) ?? []), ...unheard], was.emulator, note);
      const made = attachments(output).map(asAttachment);
      result.attachments = result.attachments.map((a) => made.find((m) => m.name === a.name) ?? a);
      test.annotations = [...(test.annotations ?? []).filter((a) => a.type !== ANNOTATION), ...annotationsFor(output.flags)];
      flagged += output.flags.length;
    });
  }
  return { report: out, flagged, unassigned };
}

/** Every test result of a Playwright report, with the test it belongs to. */
export function* resultsOf(report) {
  function* inSuite(suite) {
    for (const spec of suite.specs ?? []) for (const test of spec.tests ?? []) for (const result of test.results ?? []) yield { test, result };
    for (const child of suite.suites ?? []) yield* inSuite(child);
  }
  for (const suite of report.suites ?? []) yield* inSuite(suite);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main(process.argv.slice(2));
