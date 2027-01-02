import assert from "node:assert/strict";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { setTimeout } from "node:timers/promises";

import { ATTACH_JSON } from "@a11ign/foresay/integration";
import type { FullConfig, TestCase, TestResult } from "@playwright/test/reporter";

import type { Behaviour, Invocation, Restore, Unnamed as Work } from "../../middleware/src/session/stand-ins.types.ts";
import AnnouncementsReporter from "./reporter.ts";
import type { Held, MadeTest, Ran, Said, Seen } from "./reporter-session.test.types.ts";
import { RUN_ENV } from "./run.ts";

/** The reporter as Playwright calls it, over the session and a stand-in engine (A11-1208). */

const ONE: MadeTest[] = [{ title: "a", worker: 0, at: 0 }];

/** A record of `kind` with `fields` as the stand-in engine writes it, `at` ms after now; `$MARK` in it is the mark of the engine that says it. */
const said = (kind: string, at: number, fields: object = {}) => JSON.stringify({ type: "record", rec: { kind, t: Date.now() + at, ...fields } });
const words = (at: number, text: string, page = 1) => said("speech", at, { page, cause: "focus", text, utterances: [text] });
const reached = (what: string, at: number) => said("start", at, { what, browser: "Chrome/161.0.1.2" });

test("two workers have an engine each, and the records of each are its own, as the engine wrote them", async () => {
  const { records, run } = await runOver({ afterReady: [words(100, "$MARK")] }, [...ONE, { title: "b", worker: 1, at: 0 }]);
  const texts = records.map((mine) => mine.map((record) => record.text));
  assert.deepEqual(texts.map((mine) => mine.length), [1, 1]);
  assert.equal(new Set(texts.flat()).size, 2);
  assert.deepEqual(run.workers.map((worker) => [worker.bootMs, worker.lostEvents]), [[1, 0], [1, 0]]);
});

test("a retry, a browser that is replaced and a late event each reach the test whose window holds their time", async () => {
  const afterReady = [reached("tree-source", 0), reached("devtools", 0), words(100, "first try"), reached("tree-source", 1500), reached("devtools", 1500), words(2100, "retry", 2), words(200, "told late")];
  const { speech, records } = await runOver({ afterReady }, [{ title: "t", worker: 0, at: 0 }, { title: "t", worker: 0, at: 2000 }]);
  assert.deepEqual(speech, [["first try", "told late"], ["retry"]]);
  assert.deepEqual(records[0], afterReady.map((line) => (JSON.parse(line) as Said).rec));
});

const REFUSALS: [Behaviour, RegExp][] = [[{ dies: "no" }, /^the runtime exited 3 before it was ready$/], [{ protocol: 0 }, /^the engine speaks protocol 0 and this package needs 1/]];

for (const [behaviour, failure] of REFUSALS) {
  test(`an engine that does not come up (${failure.source}) fails no run, and the report and the terminal say why`, async () => {
    const { run, terminal, records } = await runOver(behaviour, ONE);
    assert.match(run.workers[0]?.failure ?? "", failure);
    assert.equal(run.workers[0]?.bootMs, 0);
    assert.match(terminal, /runtime 0 did not run .*No speech is attached for its tests\./);
    assert.deepEqual(records, [[]]);
  });
}

test("an engine that never boots is waited for, and the report says so once it has ended", async () => {
  const bundle = standInBundle({ isSilent: true });
  const running = runOver(bundle, ONE);
  const first = await Promise.race([running, setTimeout(1000, "still waiting")]);
  assert.equal(first, "still waiting");
  process.kill(startedEngine(bundle), "SIGKILL");
  const { run } = await running;
  assert.equal(run.workers[0]?.failure, "the runtime exited SIGKILL before it was ready");
});

test("a browser that comes only as the run ends is heard", async () => {
  const { speech, run } = await runOver({ onDrain: [[reached("devtools", 0), words(100, "late browser")]] }, ONE);
  assert.deepEqual([speech, run.browserNotReachedTests, run.workers[0]?.failure], [[["late browser"]], 0, undefined]);
});

test("a browser that never comes is no failure of the engine, and its test has no speech", async () => {
  const { speech, run, records } = await runOver({}, ONE);
  assert.deepEqual([speech, run.workers[0]?.failure, records], [[[]], undefined, [[]]]);
});

test("a line of the engine's that is no message is in its log and not in the report", async () => {
  const { records, directory } = await runOver({ afterReady: ["not json"] }, ONE);
  assert.deepEqual(records, [[]]);
  assert.match(readFileSync(join(directory, "runtime-0.log"), "utf8"), /a line that is not a message: not json/);
});

/** A run of `tests` through the reporter, each engine the session's stand-in, which does as `behaviour` says, or that of the bundle whose folder it is. */
async function runOver(behaviour: Behaviour | string, tests: MadeTest[]): Promise<Ran> {
  const project = mkdtempSync(join(tmpdir(), "ae-reporter-project-"));
  const reporter = new AnnouncementsReporter({ bundle: typeof behaviour === "string" ? behaviour : standInBundle(behaviour) });
  const workers = new Set(tests.map(({ worker }) => worker)).size;
  const seen = tests.map((made) => seenOf(made));
  const terminal = await terminalOf(async () => {
    await reporter.onBegin({ configFile: join(project, "playwright.config.ts"), workers } as FullConfig);
    for (const one of seen) reporter.onTestEnd(one.test as unknown as TestCase, one.result as unknown as TestResult);
    await reporter.onEnd();
  });
  return { ...written(join(project, "test-results", "announcement-emulator"), workers), speech: seen.map((one) => heardBy(one)), terminal };
}

/** The process number of the stand-in engine of `bundle`, which has started. */
function startedEngine(bundle: string): number {
  return (JSON.parse(readFileSync(join(bundle, "engine.json"), "utf8")) as Invocation).pid;
}

function standInBundle(behaviour: Behaviour): string {
  const bundle = mkdtempSync(join(tmpdir(), "ae-reporter-engine-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify({ neverReaches: true, neverListens: true, ...behaviour }));
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\nimport(${JSON.stringify(new URL("../../middleware/src/session/stand-in-engine.mjs", import.meta.url).href)});\n`);
  chmodSync(python, 0o755);
  return bundle;
}

function seenOf({ title, worker, at }: MadeTest): Seen {
  return { test: { titlePath: () => [title], annotations: [] }, result: { startTime: new Date(Date.now() + at), duration: 900, parallelIndex: worker, attachments: [], steps: [] } };
}

/** What `work` says on the terminal, which it does not reach, with the run it publishes taken out of the environment after. */
async function terminalOf(work: Work): Promise<string> {
  const lines: string[] = [], restore = takeTerminal(lines);
  try {
    await work();
    return lines.join("\n");
  } finally {
    restore();
  }
}

/** Takes the console, gathering what it says in `lines`, until what it returns is called, which puts the published run back too. */
function takeTerminal(lines: string[]): Restore {
  const { log, error } = console, published = process.env[RUN_ENV];
  console.log = console.error = (line: string) => { lines.push(line); };
  return () => {
    Object.assign(console, { log, error });
    if (published === undefined) Reflect.deleteProperty(process.env, RUN_ENV);
    else process.env[RUN_ENV] = published;
  };
}

function written(directory: string, workers: number): Pick<Ran, "run" | "records" | "directory"> {
  const held = (name: string) => JSON.parse(readFileSync(join(directory, name), "utf8"));
  return { directory, run: held("run.json") as Ran["run"], records: Array.from({ length: workers }, (_, i) => held(`records-${i}.json`) as Ran["records"][number]) };
}

function heardBy({ result }: Seen): string[] {
  const report = result.attachments.find((attachment) => attachment.name === ATTACH_JSON);
  assert.ok(report);
  return (JSON.parse(report.body.toString()) as Held).predictedSpeech.map(({ text }) => text);
}
