/**
 * The end of a run of a thousand tests, through the side's own reporter and with no browser (A11-1202): made records stand in for the runtimes', so that only the reporting is measured.
 *
 *     node report-load.mjs <the side's built reporter.mjs> <its bundle> <a folder to write into> <tests> <workers>
 *
 * It prints one line of JSON: the seconds `onEnd` took, the memory held at its end, and how many reports held a prediction.
 */
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [reporterFile, bundle, folder, tests, workers] = process.argv.slice(2);
const SPOKEN_A_TEST = 20, TEST_MS = 1000, BEGAN = 1_800_000_000_000;

const { default: Reporter } = await import(pathToFileURL(reporterFile).href);
const reporter = new Reporter({ bundle });
reporter.dir = join(folder, "announcement-emulator");
reporter.started = Date.now();
const { mkdirSync } = await import("node:fs");
mkdirSync(reporter.dir, { recursive: true });

/** The records a runtime made for the `nth` test of its worker, on a page of its own numbered `page`. */
function recordsOf(page, nth) {
  const at = BEGAN + nth * TEST_MS;
  return Array.from({ length: SPOKEN_A_TEST }, (_, n) => ({ kind: "speech", cause: "focus", t: at + 10 + n * 10, page, url: `http://made/${page}`, text: `Field ${n + 1}  edit  blank`, utterances: [`Field ${n + 1}  edit  blank`], shape: ["name", "role"], node: { role: "textbox", name: `Field ${n + 1}` }, ms: 1 }));
}

const each = Math.ceil(Number(tests) / Number(workers));
reporter.runtimes = Array.from({ length: Number(workers) }, (_, worker) => {
  const records = Array.from({ length: each }, (_unused, nth) => recordsOf(worker * each + nth + 1, nth)).flat();
  return { records, failure: null, bootMs: 1, ready: Promise.resolve(1), drain: async () => ({ snapshots: 0, speechMs: 0, sweepMs: [], keys: 0, skippedSweeps: 0, failedSweeps: 0, lostSnapshots: 0, lostEvents: 0 }), stop: async () => {} };
});

/** The result of the test numbered `number` of the run, which the reporter is told has ended. */
function ended(number) {
  const result = { parallelIndex: Math.floor(number / each), startTime: new Date(BEGAN + (number % each) * TEST_MS), duration: TEST_MS - 100, attachments: [], steps: [], status: "passed" };
  reporter.onTestEnd({ titlePath: () => ["made", `test ${number}`], annotations: [] }, result);
  return result;
}

const attached = Array.from({ length: Number(tests) }, (_, number) => ended(number));
const said = console.log;
console.log = () => {};
const began = process.hrtime.bigint();
await reporter.onEnd();
const seconds = Number(process.hrtime.bigint() - began) / 1e9;
console.log = said;
const reported = attached.filter((result) => result.attachments.some((one) => String(one.body ?? "").includes("Field 1"))).length;
console.log(JSON.stringify({ seconds, peakBytes: process.resourceUsage().maxRSS * 1024, reported }));
