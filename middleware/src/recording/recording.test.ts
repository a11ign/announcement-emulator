import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { gunzipSync } from "node:zlib";

import { foresay } from "../core.ts";
import { evidenceFieldsIn } from "../evidence-fields.ts";
import type { LiveSession } from "../session/session.ts";
import type { Behaviour, StandIns } from "../session/stand-ins.types.ts";
import { FOLDER_PREFIX, privateFolder } from "./private-folder.ts";
import { readRecording } from "./reader.ts";
import type { RecordingOptions } from "./recording.types.ts";
import { onFullDisk, PAGE, speech, standIns, temporary } from "./stand-ins.ts";
import type { Work } from "./stand-ins.types.ts";

const INPUT = [{ k: "meta", v: 2, sweeps: true }, { k: "page", arrived: 1, body: { e: "focusin", page: 0, url: PAGE } }, { k: "drained" }];
const SECRETS = /hunter22|SECRETTOKEN|SECRETPART/;

const target = (): string => join(temporary(), "made.foresay");
const unpacked = (path: string): string => gunzipSync(readFileSync(path)).toString();
const folders = (): string[] => readdirSync(tmpdir()).filter((name) => name.startsWith(FOLDER_PREFIX));

test("a recording is readable by its owner alone, holds the events under its header, and keeps no secret of an address", async () => {
  const path = target(), given = standIns({ engine: { afterReady: [speech(`Shop ${PAGE}, link`)] } });
  await recorded(given, { path });
  assert.equal(statSync(path).mode & 0o777, 0o600);
  assert.ok(!existsSync(`${path}.part`));
  const { header, events, end } = await readRecording(path);
  assert.deepEqual([header.level, header.engine, header.nvda, header.browserBuild, header.typedTextMasked], ["events", "c0ffee", "release-1", "161.0.1.2", true]);
  assert.deepEqual([end.complete, end.incomplete, end.fullyMasked, end.ended, end.input], [true, [], true, "closed", 0]);
  assert.equal(events.length, end.events);
  assert.ok(events.some((event) => event.kind === "speech" && event.page?.url?.startsWith("http://site/shop?token=")));
  assert.doesNotMatch(unpacked(path), SECRETS);
  const lines = unpacked(path).trim().split("\n", Number.MAX_SAFE_INTEGER);
  assert.deepEqual(lines.flatMap((line) => fieldsIn(line)), []);
});

const fieldsIn = (line: string): string[] => evidenceFieldsIn(JSON.parse(line));

test("a recorded session starts the engine with the mask, and keeps its rows only where asked, whatever AE_RECORD says", async () => {
  const plain = standIns();
  await underRecording(() => recorded(plain, { path: target() }));
  assert.ok(plain.engine().args.includes("--mask-typed"));
  assert.deepEqual([plain.engine().kept, plain.engine().meta], [undefined, undefined]);
});

/** Runs `work` where the environment asks the engine for a recording of its own, and leaves the environment as it was. */
async function underRecording(work: Work): Promise<void> {
  const before = setRecording();
  try {
    await work();
  } finally {
    restore(before);
  }
}

/** Asks the engine for a recording of its own in the environment; gives what was there. */
function setRecording(): Record<string, string | undefined> {
  const before = { record: process.env.AE_RECORD, meta: process.env.AE_RECORD_META };
  Object.assign(process.env, { AE_RECORD: "/somewhere/else.jsonl", AE_RECORD_META: "{}" });
  return before;
}

function restore({ record, meta }: Record<string, string | undefined>): void {
  delete process.env.AE_RECORD;
  delete process.env.AE_RECORD_META;
  if (record !== undefined) process.env.AE_RECORD = record;
  if (meta !== undefined) process.env.AE_RECORD_META = meta;
}

test("a session that is not recorded starts the engine as before", async () => {
  const given = standIns();
  const session = await foresay.launch(given.options);
  await session.close();
  assert.ok(!given.engine().args.includes("--mask-typed"));
});

test("with input the engine's rows are in the file, their addresses coded as the events', and no folder is left", async () => {
  const path = target(), had = folders(), given = standIns({ engine: { input: INPUT, afterReady: [speech("Buy, button")] } });
  await recorded(given, { path, withInput: true });
  const { header, end } = await readRecording(path);
  assert.deepEqual([header.level, header.inputVersion, end.input, end.complete], ["events+input", 2, 3, true]);
  assert.doesNotMatch(unpacked(path), SECRETS);
  const urls = new Set(unpacked(path).match(/http:\/\/site\/shop[^"]*/g));
  assert.equal(urls.size, 1, "one address is one address in the events and in the rows");
  assert.ok(given.engine().kept?.includes(FOLDER_PREFIX));
  assert.deepEqual(folders(), had);
});

test("rows that cannot all be copied leave the recording incomplete, and it says the input is lost", async () => {
  const cut = await endWithInput([INPUT[0], "{\"k\": \"tick", INPUT[2]]);
  assert.deepEqual([cut.complete, cut.incomplete, cut.input], [false, ["input-lost"], 1]);
  const none = await endWithInput([]);
  assert.deepEqual([none.incomplete, none.input], [["input-lost"], 0]);
});

async function endWithInput(input: unknown[]) {
  const path = target();
  await recorded(standIns({ engine: { input } }), { path, withInput: true });
  return await endIn(path);
}

/** A session of `given` that is recorded as `recording` says, drained and closed. */
async function recorded(given: StandIns, recording: RecordingOptions): Promise<void> {
  const session = await foresay.launch({ ...given.options, recording });
  await session.drain();
  await session.close();
}

async function endIn(path: string) {
  const { end } = await readRecording(path);
  return end;
}

/** The end of the recording of a session whose engine does as `engine` says. */
async function endOf(engine: Behaviour) {
  const path = target();
  await recorded(standIns({ engine }), { path });
  return await endIn(path);
}

test("a recording says why it is not all of the session", async () => {
  const path = target(), session = await foresay.launch({ ...standIns().options, recording: { path } });
  await session.close();
  const undrained = await endIn(path);
  assert.deepEqual(undrained.incomplete, ["not-drained"]);
  const lossy = await endOf({ drains: [{ lostEvents: 1 }] });
  assert.deepEqual(lossy.incomplete, ["lost-events"]);
  const died = await endOf({ diesOnDrain: true });
  assert.deepEqual([died.complete, died.incomplete.includes("engine-exited"), died.ended], [false, true, "engine-exited"]);
  const large = await endOf({ afterReady: [speech("a".repeat(17 * 2 ** 20))] });
  assert.deepEqual([large.complete, large.incomplete], [false, ["limit-reached"]]);
});

test("something predicted after the drain is not covered by it", async () => {
  const path = target(), given = standIns({ engine: { onDrain: [[], [speech("late, button")]] } });
  const session = await foresay.launch({ ...given.options, recording: { path } });
  await session.drain();
  await session.drain();
  await session.close();
  const covered = await endIn(path);
  assert.equal(covered.complete, true, "a drain after it covers it again");
  const other = target(), second = await foresay.launch({ ...standIns().options, recording: { path: other } }) as LiveSession;
  await second.drain();
  second.record({ kind: "speech", t: Date.now() + 60_000, page: 0, cause: "focus", text: "after", utterances: ["after"] });
  await second.close();
  const uncovered = await endIn(other);
  assert.deepEqual(uncovered.incomplete, ["not-drained"]);
});

test("a navigation after the drain, or a gap, is not covered by it", async () => {
  const path = target(), session = await foresay.launch({ ...standIns().options, recording: { path } });
  await session.drain();
  await session.navigate("http://site/");
  await session.close();
  const moved = await endIn(path);
  assert.deepEqual(moved.incomplete, ["not-drained"]);
});

test("a row the engine could not keep, which it says, leaves the recording with its input lost", async () => {
  const lost = { type: "record", rec: { kind: "error", t: Date.now(), page: 0, where: "input", message: "OSError: no space" } };
  const path = target();
  await recorded(standIns({ engine: { input: INPUT, afterReady: [lost] } }), { path, withInput: true });
  const end = await endIn(path);
  assert.deepEqual(end.incomplete, ["input-lost"]);
});

test("something of a shape a recording does not hold is left out and said as that, not as the file's size", async () => {
  const odd = { type: "record", rec: { kind: "speech", t: Date.now(), page: 0, cause: "focus", text: "x", utterances: ["x"], constructor: 1 } };
  const end = await endOf({ afterReady: [odd] });
  assert.deepEqual(end.incomplete, ["event-refused"]);
});

test("where no private folder can be made the launch is refused and no .part file is left", async () => {
  const path = target(), given = standIns(), before = process.env.TMPDIR;
  const absent = join(temporary(), "none");
  process.env.TMPDIR = absent;
  await assert.rejects(foresay.launch({ ...given.options, recording: { path, withInput: true } }), /no private folder could be made/);
  restoreTemporary(before);
  assert.equal(existsSync(`${path}.part`), false);
});

function restoreTemporary(before: string | undefined): void {
  delete process.env.TMPDIR;
  if (before !== undefined) process.env.TMPDIR = before;
}

test("an end that cannot be written is an error and leaves no .part file", async () => {
  const path = target(), session = await foresay.launch({ ...standIns().options, recording: { path, overwrite: true } });
  mkdirSync(path);
  await session.close();
  assert.equal(existsSync(`${path}.part`), false);
  const errors = session.history().filter((event) => event.kind === "error" && event.where === "recording");
  assert.equal(errors.length, 1);
});

test("a second recording that takes over the .part file is not given the first one's name, nor removed by it", async () => {
  const path = target(), first = await foresay.launch({ ...standIns().options, recording: { path, overwrite: true } });
  const second = await foresay.launch({ ...standIns().options, recording: { path, overwrite: true } });
  await first.close();
  assert.deepEqual([existsSync(path), existsSync(`${path}.part`)], [false, true]);
  assert.ok(first.history().some((event) => event.kind === "error" && /taken over/.test(event.message)));
  await second.drain();
  await second.close();
  const end = await endIn(path);
  assert.equal(end.complete, true);
});

test("a field the engine could not read makes the recording say that it may not be fully masked", async () => {
  const unread = { type: "record", rec: { kind: "error", t: Date.now(), page: 0, where: "mask", message: "a field could not be read" } };
  const end = await endOf({ afterReady: [unread] });
  assert.equal(end.fullyMasked, false);
});

test("a file that is there, a folder or a runtime that cannot mask refuses the launch before a browser starts", async () => {
  const given = standIns(), taken = target(), folder = temporary(), left = target();
  writeFileSync(taken, "mine");
  writeFileSync(`${left}.part`, "left");
  await refused(given, { path: taken }, "recording-exists");
  await refused(given, { path: left }, "recording-exists");
  await refused(given, { path: folder }, "recording-failed");
  await refused(given, { path: join(folder, "no", "such.foresay") }, "recording-failed");
  assert.equal(readFileSync(taken, "utf8"), "mine");
  assert.throws(given.browser, /ENOENT/, "no browser was started");
  await assert.rejects(foresay.launch({ ...given.options, bundle: unmaskable(), recording: { path: target() } }), { code: "engine-missing" });
});

const refused = (given: StandIns, recording: RecordingOptions, code: string) => assert.rejects(foresay.launch({ ...given.options, recording }), { code });

/** A bundle from before typed text could be masked. */
function unmaskable(): string {
  const bundle = temporary();
  writeFileSync(join(bundle, "bundle.json"), "{}");
  return bundle;
}

test("a file that may be replaced is replaced, and a .part file left behind with it", async () => {
  const path = target();
  writeFileSync(path, "old");
  writeFileSync(`${path}.part`, "left");
  await recorded(standIns(), { path, overwrite: true });
  const end = await endIn(path);
  assert.equal(end.complete, true);
  assert.equal(statSync(path).mode & 0o777, 0o600);
});

test("a name taken while the session ran is not written over: the session says so and the recording is kept as .part", async () => {
  const path = target(), session = await foresay.launch({ ...standIns().options, recording: { path } });
  writeFileSync(path, "theirs");
  await session.close();
  assert.equal(readFileSync(path, "utf8"), "theirs");
  const errors = session.history().filter((event) => event.kind === "error" && event.where === "recording");
  assert.equal(errors.length, 1);
  const { header } = await readRecording(`${path}.part`);
  assert.equal(header.package, "0.0.0");
});

test("a start that fails leaves no file, no .part file and no folder", async () => {
  const path = target(), had = folders();
  await assert.rejects(foresay.launch({ ...standIns({ engine: { dies: "boom" } }).options, recording: { path, withInput: true } }), { code: "engine-failed" });
  assert.deepEqual([existsSync(path), existsSync(`${path}.part`), folders()], [false, false, had]);
});

test("a killed program leaves a .part file that is refused, and the next recording removes its folder", async () => {
  const path = target(), given = standIns();
  const host = fileURLToPath(new URL("../session/stand-in-host.mjs", import.meta.url));
  const child = spawn(process.execPath, [host, JSON.stringify({ ...given.options, recording: { path, withInput: true } })], { stdio: ["ignore", "pipe", "inherit"] });
  await once(child.stdout, "data");
  const left = folders().filter((name) => name.startsWith(`${FOLDER_PREFIX}${child.pid}-`));
  child.kill("SIGKILL");
  await once(child, "exit");
  assert.deepEqual([left.length, existsSync(path), existsSync(`${path}.part`)], [1, false, true]);
  await assert.rejects(readRecording(`${path}.part`), { code: "recording-invalid" });
  privateFolder().remove();
  assert.deepEqual(folders().filter((name) => left.includes(name)), []);
});

test("a disk that takes no more ends the recording with an error and not the session", () => {
  const path = target(), script = join(temporary(), "full.mjs");
  const words = speech(randomWords()), given = standIns({ engine: { onDrain: [[words]] } });
  const program = fullDisk(given, path);
  writeFileSync(script, program);
  const environment = { ...process.env, RUN_NODE: process.execPath, RUN_SCRIPT: script };
  const ran = spawnSync("sh", onFullDisk('"$RUN_NODE" "$RUN_SCRIPT"'), { encoding: "utf8", env: environment });
  assert.equal(ran.status, 0, ran.stderr);
  assert.match(ran.stdout, /^closed recording: the recording was not written: /);
  assert.deepEqual([existsSync(path), existsSync(`${path}.part`)], [false, false]);
});

/** Words that do not pack small. */
const randomWords = (): string => wordsOf(20_000).join(" ");

const wordsOf = (length: number): string[] => Array.from({ length }, word);

const word = (): string => Math.random().toString(36).slice(2);

/** A program that records a session of `given` to `path` and says what its recording error was. */
function fullDisk(given: StandIns, path: string): string {
  const core = JSON.stringify(new URL("../core.ts", import.meta.url).href);
  return `const { foresay } = await import(${core});
const session = await foresay.launch(${JSON.stringify({ ...given.options, recording: { path } })});
const errors = [];
session.on("error", (event) => errors.push(event.where + ": " + event.message));
await session.drain();
await session.close();
console.log("closed " + errors.join(" | "));
`;
}
