import assert from "node:assert/strict";
import { type ChildProcessByStdio, spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import { chmodSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Readable } from "node:stream";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

import { LABEL } from "../label.ts";
import { argumentsOf } from "../open/arguments.ts";
import { parseEvent } from "../session/events.ts";
import type { StandIns } from "../session/stand-ins.types.ts";
import type { Changes, Heard } from "./commands.test.types.ts";
import { replayRecording } from "./replay.ts";
import { END, EVENT, HEADER, onFullDisk, recordingOf, speech, standIns, temporary } from "./stand-ins.ts";
import { NOT_MASKED, NOTHING } from "./told.ts";

const CLI = fileURLToPath(new URL("../cli.ts", import.meta.url));

const foresay = (...given: string[]) => spawnSync(process.execPath, [CLI, ...given], { encoding: "utf8" });

/** What a terminal would obey. */
const ESCAPE = String.fromCodePoint(0x1B), CONTROL = String.fromCodePoint(0x9B);

const words = { ...EVENT, text: `Buy${ESCAPE}[2J, button`, page: { id: 0, url: `http://site/${CONTROL}owned` } };
const OF_ONE = [HEADER, { row: "event", event: words }, { row: "end", end: END }];

/** A recording with the engine's rows, its header changed by `header` and what is said of how whole it is by `end`. */
function withInput({ header, end }: Changes = {}): string {
  const meta = { row: "input", input: { k: "meta", v: 2 } };
  return recordingOf([{ ...HEADER, level: "events+input", inputVersion: 2, ...header }, { row: "event", event: EVENT }, meta, { row: "end", end: { ...END, input: 1, ...end } }]);
}

test("replay prints the predictions under their label, says they are stored, and prints what a terminal would obey as text", () => {
  const ran = foresay("replay", recordingOf(OF_ONE));
  assert.equal(ran.status, 0, ran.stderr);
  assert.match(ran.stdout, /focus {3}Buy\\u001b\[2J, button/);
  assert.deepEqual([ran.stdout.includes(ESCAPE), ran.stdout.includes(CONTROL)], [false, false]);
  assert.ok(ran.stderr.includes(LABEL));
  assert.match(ran.stderr, /^foresay: stored predictions$/m);
  assert.match(ran.stderr, /^foresay: recorded with NVDA release-1, engine c0ffee, browser 161\.0\.1\.2$/m);
});

test("replay --jsonl writes events and nothing else to stdout", () => {
  const { stdout, stderr } = foresay("replay", recordingOf(OF_ONE), "--jsonl");
  assert.deepEqual(stdout.trim().split("\n", Number.MAX_SAFE_INTEGER).map((line) => parseEvent(line).kind), ["speech"]);
  assert.match(stderr, /stored predictions/);
});

test("replay warns first of a recording that is incomplete or may not be masked, and says that silence proves nothing", () => {
  const end = { ...END, events: 0, complete: false, incomplete: ["not-drained"], fullyMasked: false };
  const { stderr, status } = foresay("replay", recordingOf([HEADER, { row: "end", end }]));
  const lines = stderr.split("\n", Number.MAX_SAFE_INTEGER);
  assert.equal(status, 0);
  assert.match(lines[0] ?? "", /^foresay: ! this recording is incomplete: the session was not drained/);
  assert.deepEqual([lines[1], lines.includes(`foresay: ${NOTHING}`)], [`foresay: ${NOT_MASKED}`, true]);
});

test("replay refuses a damaged file with one sentence and 1, and a wrong command line with 2", () => {
  const damaged = foresay("replay", recordingOf([HEADER]));
  assert.deepEqual([damaged.status, damaged.stdout, damaged.stderr.trim().split("\n", Number.MAX_SAFE_INTEGER).length], [1, "", 1]);
  assert.match(damaged.stderr, /is refused: it was cut short/);
  for (const line of [[], ["a", "b"], ["a", "--speed"]]) assert.equal(foresay("replay", ...line).status, 2, line.join(" "));
});

test("--recompute says why a file with no input, of other rows or with rows lost cannot be run again", async () => {
  const cannot = { code: "recording-unsupported" };
  await assert.rejects(replayRecording(recordingOf(OF_ONE), { recompute: true }), { ...cannot, message: /speech cannot be made from speech\. Record it again with .*--with-input/ });
  await assert.rejects(replayRecording(withInput({ header: { inputVersion: 1 } }), { recompute: true }), { ...cannot, message: /of version 1, and this package's engine reads version 2/ });
  await assert.rejects(replayRecording(withInput({ end: { incomplete: ["input-lost"], complete: false } }), { recompute: true }), { ...cannot, message: /not all of what the engine was told/ });
});

/** A bundle whose engine says `body` when it is run over a recording's rows. */
function bundleThat(body: string): string {
  const bundle = standIns().options.bundle ?? "";
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\n${body}`);
  chmodSync(python, 0o755);
  return bundle;
}

const RECORD = { kind: "speech", t: 2000, page: 0, cause: "focus", text: "Sell, button", utterances: ["Sell, button"] };

test("--recompute gives the new engine's words behind its own provenance, each page with the address it had", async () => {
  const output = JSON.stringify(JSON.stringify({ records: [RECORD], stats: {} }));
  const bundle = bundleThat(`require("node:fs").writeFileSync(process.argv.at(-1), ${output});`);
  const { events, predictions, recomputedWith } = await replayRecording(withInput(), { recompute: true, bundle });
  assert.deepEqual([predictions, recomputedWith], ["recomputed", "c0ffee"]);
  assert.deepEqual(events.map((event) => event.kind), ["session", "speech"]);
  assert.deepEqual([events[1]?.page, events[1]?.session], [EVENT.page, EVENT.session]);
});

test("an engine that cannot run the rows says so with the last line it wrote", async () => {
  const bundle = bundleThat(`console.error("first\\nValueError: no drain"); process.exit(1);`);
  await assert.rejects(replayRecording(withInput(), { recompute: true, bundle }), { code: "engine-failed", message: /\(1\): ValueError: no drain$/ });
});

test("an engine run of a recording ends with the command that is stopped", async () => {
  const pidAt = join(temporary(), "pid");
  const bundle = bundleThat(`require("node:fs").writeFileSync(${JSON.stringify(pidAt)}, String(process.pid)); setInterval(() => {}, 1000);`);
  const child = spawn(process.execPath, [CLI, "replay", withInput(), "--recompute"], { env: { ...process.env, ANNOUNCEMENT_EMULATOR_BUNDLE: bundle }, stdio: "ignore" });
  const engine = Number(await written(pidAt));
  child.kill("SIGINT");
  await once(child, "exit");
  await assert.doesNotReject(gone(engine));
});

/** What the file at `path` holds once it holds something. */
async function written(path: string): Promise<string> {
  while (!existsSync(path) || !readFileSync(path, "utf8")) await sleep(20);
  return readFileSync(path, "utf8");
}

async function gone(pid: number): Promise<void> {
  const until = Date.now() + 5000;
  while (isAlive(pid) && Date.now() < until) await sleep(20);
  assert.equal(isAlive(pid), false);
}

function isAlive(pid: number): boolean {
  try { return process.kill(pid, 0); } catch { return false; }
}

test("record says a write that failed although more events followed it than the session keeps, and not that the file it did not replace is complete", async () => {
  const path = join(temporary(), "older.foresay");
  writeFileSync(path, "older");
  const large = speech(randomWords()), later = Array.from({ length: 1100 }, () => speech("later, button"));
  const given = standIns({ engine: { afterReady: [large, speech("written, button")], onDrain: [later] } });
  const child = recordingOnFullDisk(path, given);
  const said = heard(child);
  await said.on("written, button");
  await sleep(500);
  child.kill("SIGINT");
  await once(child, "close");
  assert.match(said.stderr(), /^foresay: the recording was not written: /m);
  assert.doesNotMatch(said.stderr(), /is complete|is incomplete/);
  assert.equal(readFileSync(path, "utf8"), "older");
});

/** Words that do not pack small. */
const randomWords = (): string => wordsOf(20_000).join(" ");

const wordsOf = (length: number): string[] => Array.from({ length }, () => Math.random().toString(36).slice(2));

/** `foresay record` over a session of `given`, replacing `path`, where a file takes no more than 64 blocks. */
function recordingOnFullDisk(path: string, given: StandIns): ChildProcessByStdio<null, Readable, Readable> {
  const paths = { RUN_NODE: process.execPath, RUN_CLI: CLI, RUN_OUTPUT: path, RUN_BROWSER: given.options.executablePath };
  const environment = { ...process.env, ...paths, ANNOUNCEMENT_EMULATOR_BUNDLE: given.options.bundle };
  const command = '"$RUN_NODE" "$RUN_CLI" record http://site/ --output "$RUN_OUTPUT" --force --browser "$RUN_BROWSER"';
  return spawn("sh", onFullDisk(command), { env: environment, stdio: ["ignore", "pipe", "pipe"] });
}

/** What `child` writes, and what waits for `words` on its stdout. */
function heard(child: ChildProcessByStdio<null, Readable, Readable>): Heard {
  const streams = { out: "", err: "" };
  child.stdout.setEncoding("utf8").on("data", (data: string) => { streams.out += data; });
  child.stderr.setEncoding("utf8").on("data", (data: string) => { streams.err += data; });
  const on = async (words: string) => { while (!streams.out.includes(words)) await sleep(20); };
  return { on, stderr: () => streams.err };
}

test("record takes what open takes, a file to write, --with-input and --force, and refuses a line with no file", () => {
  const { asked } = argumentsOf(["http://site/", "--output", "made.foresay", "--with-input", "--force", "--headless"], "record");
  assert.deepEqual([asked?.browsing.recording, asked?.browsing.headless], [{ path: "made.foresay", withInput: true, overwrite: true }, true]);
  assert.deepEqual(argumentsOf(["http://site/", "--output", "x"], "record").asked?.browsing.recording, { path: "x", withInput: false, overwrite: false });
  assert.match(argumentsOf(["http://site/"], "record").problem ?? "", /record needs --output/);
  assert.match(argumentsOf([], "record").problem ?? "", /^record takes one address/);
  assert.match(argumentsOf(["http://site/", "--output", "x"]).problem ?? "", /--output/);
});

test("a record that cannot write its file says what to do and starts nothing", () => {
  const taken = join(temporary(), "taken");
  writeFileSync(taken, "mine");
  const given = standIns();
  const ran = spawnSync(process.execPath, [CLI, "record", "http://site/", "--output", taken, "--browser", given.options.executablePath ?? ""], { encoding: "utf8", env: { ...process.env, ANNOUNCEMENT_EMULATOR_BUNDLE: given.options.bundle } });
  assert.equal(ran.status, 1, ran.stderr);
  assert.match(ran.stderr, /is there already, and a recording cannot be made again/);
  assert.match(ran.stderr, /replace the file with --force/);
});
