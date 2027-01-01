import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { Reading } from "./suite-reports.types.ts";

const SCRIPT = fileURLToPath(new URL("suite-reports.mjs", import.meta.url));

const compared = (before: string, after: string) => spawnSync(process.execPath, [SCRIPT, "compare", before, after], { encoding: "utf8" });

test("two runs that differ in times, ports, random marks, bookkeeping numbers and test order only are the same", () => {
  const done = compared(summary(), summary({ atMs: 950, port: 5111, mark: "7c9e6679-7425-40de-944b-e07fc1f90ae7", titles: ["closes", "opens"] }));
  assert.equal(done.stdout, "no difference\n");
  assert.equal(done.status, 0);
});

test("a changed word is a difference, in the text and in the JSON", () => {
  const done = compared(summary(), summary({ words: ["Buy, link", "Name, edit"] }));
  assert.equal(done.status, 1);
  assert.match(done.stdout, /fixtures > a\.spec\.ts > cart > opens .*attachments \/ 0 \/ content \/ 1: "\+T {2}focus {3}Buy, button" -> "\+T {2}focus {3}Buy, link"/);
  assert.match(done.stdout, /attachments \/ 1 \/ content \/ predictedSpeech \/ 0 \/ text: "Buy, button" -> "Buy, link"/);
});

test("the same words in another order are a difference", () => {
  const done = compared(summary(), summary({ words: ["Name, edit", "Buy, button"] }));
  assert.equal(done.status, 1);
  assert.match(done.stdout, /predictedSpeech \/ 0 \/ text: "Buy, button" -> "Name, edit"/);
});

test("a missing attachment is a difference, and so are the counts it held", () => {
  const done = compared(summary(), summary({ withoutJson: true }));
  assert.equal(done.status, 1);
  assert.match(done.stdout, /attachments \/ 1 \/ name: "predicted-nvda-speech\.json" -> "screenshot"/);
  assert.match(done.stdout, /counts \/ predictedSpeech: 2 -> undefined/);
});

test("a changed annotation, a changed status and a missing test are differences", () => {
  assert.match(compared(summary(), summary({ annotation: "unheard-error" })).stdout, /annotations \/ 0 \/ description: "silent-dialog" -> "unheard-error"/);
  assert.match(compared(summary(), summary({ status: "failed" })).stdout, /status: "passed" -> "failed"/);
  assert.match(compared(summary(), summary({ titles: ["opens"] })).stdout, /fixtures > a\.spec\.ts > cart > closes: \{.* -> undefined/);
});

test("a summary holds each test's counts, and of a test's own attachment only its name and type", () => {
  const held = JSON.parse(readFileSync(summary({ titles: ["opens"], retry: 1 }), "utf8"));
  const result = held["fixtures > a.spec.ts > cart > opens > retry 1"];
  assert.deepEqual(result.counts, { predictedSpeech: 2, sweeps: 1, sweepsNotMade: 0, flags: 0, lostEvents: 0 });
  assert.deepEqual(result.attachments[2], { name: "screenshot", contentType: "image/png" });
});

test("a report with no test, or two tests of one name, is refused", () => {
  const directory = mkdtempSync(join(tmpdir(), "ae-suite-reports-"));
  const report = join(directory, "report.json");
  const refused = (specs: object[]) => {
    writeFileSync(report, JSON.stringify({ suites: [{ title: "a.spec.ts", specs }] }));
    return spawnSync(process.execPath, [SCRIPT, "write", report, join(directory, "out.json")], { encoding: "utf8" });
  };
  const [empty, twice] = [refused([]), refused([spec("opens", {}), spec("opens", {})])];
  assert.match(empty.stderr, /holds no test/);
  assert.match(twice.stderr, /two tests are named/);
  assert.deepEqual([empty.status, twice.status], [1, 1]);
});

test("without a command it knows, it says how it is run", () => {
  const done = spawnSync(process.execPath, [SCRIPT, "diff", "a"], { encoding: "utf8" });
  assert.equal(done.status, 2);
  assert.match(done.stderr, /^usage: suite-reports\.mjs write/);
});

/** Writes the summary of a run read as `reading` says and returns its file. */
function summary(reading: Reading = {}): string {
  const directory = mkdtempSync(join(tmpdir(), "ae-suite-reports-"));
  const report = join(directory, "report.json"), out = join(directory, "summary.json");
  const specs = (reading.titles ?? ["opens", "closes"]).map((title) => spec(title, reading));
  writeFileSync(report, JSON.stringify({ suites: [{ title: "a.spec.ts", specs: [], suites: [{ title: "cart", specs }] }] }));
  const done = spawnSync(process.execPath, [SCRIPT, "write", report, out], { encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  return out;
}

/** The test `title`, read as `reading` says, as Playwright's JSON report has it, with Foresay's two attachments and one of its own. */
function spec(title: string, reading: Reading) {
  const { words = ["Buy, button", "Name, edit"], atMs = 12, port = 4000, mark = "0f8fad5b-d9cb-469f-a165-70867728950e", withoutJson = false, annotation = "silent-dialog", status = "passed", project = "fixtures", retry = 0, dialogOnly = false, pageText = "", lists = [] } = reading;
  const url = `http://127.0.0.1:${port}/a.html?run=${mark}`;
  const json = { test: title, predictedSpeech: words.map((text, i) => ({ atMs: atMs + i, runtimeMs: atMs, text, node: { uid: port, name: "Buy" } })), sweeps: [{ atMs, url, trees: port, tree: { seq: port, why: [mark], nodes: port, dialogOnly }, fullest: { seq: port }, last: { seq: port } }], flags: [], lostEvents: [], lists, pageText };
  const clock = `+${(atMs / 100).toFixed(2)}s`;
  const text = [`test: ${title}`, ...words.map((word) => `${clock}  focus   ${word}`), "Flags:", `  ${clock}  silent-dialog`].join("\n");
  const attachments = [
    attached("predicted NVDA speech", "text/plain", text),
    ...(withoutJson ? [] : [attached("predicted-nvda-speech.json", "application/json", JSON.stringify(json))]),
    attached("screenshot", "image/png", `pixels at ${atMs}`),
  ];
  return { title, tests: [{ projectName: project, annotations: [{ type: "predicted NVDA speech flag", description: annotation }], results: [{ status, retry, attachments }] }] };
}

const attached = (name: string, contentType: string, content: string) => ({ name, contentType, body: Buffer.from(content).toString("base64") });

test("what a sweep's tree says of the page, a port that is the page's own words and a list that became an object are differences", () => {
  assert.match(compared(summary(), summary({ dialogOnly: true })).stdout, /sweeps \/ 0 \/ tree \/ dialogOnly: false -> true/);
  assert.match(compared(summary({ pageText: "localhost:3000" }), summary({ pageText: "localhost:8080" })).stdout, /pageText: "localhost:3000" -> "localhost:8080"/);
  assert.match(compared(summary(), summary({ lists: {} })).stdout, /lists: \[\] -> \{\}/);
});

test("a report in which Foresay attached nothing to any test is refused", () => {
  const directory = mkdtempSync(join(tmpdir(), "ae-suite-reports-"));
  const report = join(directory, "report.json");
  const bare = { title: "opens", tests: [{ projectName: "fixtures", results: [{ status: "passed", retry: 0, attachments: [] }] }] };
  writeFileSync(report, JSON.stringify({ suites: [{ title: "a.spec.ts", specs: [bare] }] }));
  const done = spawnSync(process.execPath, [SCRIPT, "write", report, join(directory, "out.json")], { encoding: "utf8" });
  assert.match(done.stderr, /did not run/);
  assert.equal(done.status, 1);
});
