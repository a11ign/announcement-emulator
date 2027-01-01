/**
 * A finished sample-suite run in a form two runs can be compared in (A11-1206): A11-1208 shows with it that a team sees no change.
 * Kept of each test: its status, annotations, attachments and counts. Left out: times, a page server's port, random marks and the run's own bookkeeping.
 */
import { readFileSync, writeFileSync } from "node:fs";

const SPEECH_TEXT = "predicted NVDA speech";
const SPEECH_JSON = "predicted-nvda-speech.json";
/** The engine's and the browser's own bookkeeping, which two runs of one tree number or order differently: a node's id, and of the trees a sweep was made from their number, sizes and why they were read. */
const BOOKKEEPING = new Set(["seq", "why", "uid", "trees", "nodes"]);
const COUNTED = ["predictedSpeech", "sweeps", "sweepsNotMade", "flags", "lostEvents"];
const USAGE = "usage: suite-reports.mjs write <report.json> <out.json> | compare <before.json> <after.json>";
/** No limit on a split: every part. */
const EVERY = Number.MAX_SAFE_INTEGER;

/** Runs `argv`, a command and its two files, and returns the exit code. */
function main(argv) {
  const [command, first, second] = argv;
  if (command === "write" && second) return summarise(first, second);
  if (command === "compare" && second) return compare(first, second);
  console.error(USAGE);
  return 2;
}

/** Writes to `to` what the Playwright JSON report `from` says of each test, under a name that does not depend on which worker ran it or when. */
function summarise(from, to) {
  const tests = readJson(from).suites.flatMap((suite) => testsIn(suite, [suite.title]));
  const names = tests.map(([name]) => name);
  const repeated = names.find((name, at) => names.indexOf(name) !== at);
  if (repeated) throw new Error(`two tests are named "${repeated}": they cannot be told apart`);
  if (tests.length === 0) throw new Error("the report holds no test");
  if (tests.every(([, held]) => held.attachments.every((a) => a.content === undefined))) throw new Error("no test of the report has Foresay's attachments: it did not run");
  const summary = Object.fromEntries(tests.toSorted(byName));
  writeFileSync(to, `${JSON.stringify(summary, null, 1)}\n`);
  return 0;
}

const byName = ([a], [b]) => a.localeCompare(b);

/** Every test of `suite` and of the suites in it, named by its project, the titles in `path` and its own. */
function testsIn(suite, path) {
  const own = (suite.specs ?? []).flatMap((spec) => resultsOf(spec, path));
  return [...own, ...(suite.suites ?? []).flatMap((inner) => testsIn(inner, [...path, inner.title]))];
}

/** One entry for each result of the tests of `spec`, which lies under the titles in `path`. */
function resultsOf(spec, path) {
  return spec.tests.flatMap((test) => test.results.map((result) => {
    const retried = result.retry ? [`retry ${result.retry}`] : [];
    return [[test.projectName, ...path, spec.title, ...retried].join(" > "), heldOf(test, result)];
  }));
}

/** What is kept of the `result` of a `test`: the annotations are the test's, everything else the result's. */
function heldOf(test, result) {
  const attachments = result.attachments.map((found) => heldAttachment(found));
  return { status: result.status, annotations: steady(test.annotations ?? []), attachments, counts: countsIn(attachments) };
}

/** Foresay's two attachments are kept whole, read from `found`. A test's own (a screenshot, a trace) is kept by name and type: it is not what is compared. */
function heldAttachment(found) {
  const { name, contentType, body } = found;
  if (name !== SPEECH_TEXT && name !== SPEECH_JSON) return { name, contentType };
  const content = Buffer.from(body ?? "", "base64").toString();
  return { name, contentType, content: steady(name === SPEECH_JSON ? JSON.parse(content) : content) };
}

/** `value` without what differs between two runs of one tree: a field named for milliseconds (`atMs`, `runtimeMs`), `BOOKKEEPING`, a timeline line's clock, a port, a random mark. */
function steady(value) {
  if (typeof value === "string") return steadyText(value);
  if (Array.isArray(value)) return value.map((item) => steady(item));
  if (!isRecord(value)) return value;
  const kept = Object.entries(value).filter(([key]) => !key.endsWith("Ms") && !BOOKKEEPING.has(key));
  return Object.fromEntries(kept.map(([key, inner]) => [key, steady(inner)]));
}

const steadyText = (text) => text
  .replaceAll(/^( *)\+\d+\.\d\ds/gm, "$1+T")
  .replaceAll(/(https?:\/\/(?:127\.0\.0\.1|localhost)):\d+/g, "$1:PORT")
  .replaceAll(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g, "MARK");

const isRecord = (value) => value !== null && typeof value === "object";

/** How many rows of each counted list the JSON report among `attachments` holds. */
function countsIn(attachments) {
  const json = attachments.find((a) => a.name === SPEECH_JSON)?.content;
  return json ? Object.fromEntries(COUNTED.map((key) => [key, json[key]?.length ?? 0])) : {};
}

/** Prints each difference between the summaries `beforeFile` and `afterFile`, and returns 1 where there is one. */
function compare(beforeFile, afterFile) {
  const found = differences(inLines(readJson(beforeFile)), inLines(readJson(afterFile)), "");
  for (const line of found) console.log(line);
  console.log(found.length > 0 ? `${found.length} differences` : "no difference");
  return found.length > 0 ? 1 : 0;
}

const readJson = (file) => JSON.parse(readFileSync(file, "utf8"));

/** A multi-line text in `value` is compared line by line, so that one changed word names its line. */
function inLines(value) {
  if (typeof value === "string") return linesOf(value);
  if (Array.isArray(value)) return value.map((item) => inLines(item));
  if (!isRecord(value)) return value;
  return Object.fromEntries(Object.entries(value).map(([key, inner]) => [key, inLines(inner)]));
}

const linesOf = (text) => (text.includes("\n") ? text.split("\n", EVERY) : text);

/** Each place under `path` where `before` and `after` differ, as `path: before -> after`. A list is compared in its order. */
function differences(before, after, path) {
  if (before === after) return [];
  if (!isRecord(before) || !isRecord(after) || Array.isArray(before) !== Array.isArray(after)) return [`${path}: ${JSON.stringify(before)} -> ${JSON.stringify(after)}`];
  const keys = new Set([...Object.keys(before), ...Object.keys(after)]);
  return [...keys].flatMap((key) => differences(before[key], after[key], path ? `${path} / ${key}` : key));
}

process.exitCode = main(process.argv.slice(2));
