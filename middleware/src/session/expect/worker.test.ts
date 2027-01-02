import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { setTimeout } from "node:timers/promises";

import { rs } from "@rstest/core";

import { foresay } from "../../core.ts";
import { EVENT_KINDS } from "../events.ts";
import { LiveSession } from "../session.ts";
import type { SessionEvent } from "../session.types.ts";
import type { Behaviour, Invocation, Restore, Unnamed } from "../stand-ins.types.ts";
import type { Said, Timed } from "./worker.test.types.ts";
import { observeWorker } from "./worker.ts";
import type { WorkerOptions, WorkerSession } from "./worker.types.ts";

const AN_HOUR = 3_600_000;

const line = (kind: string, fields: object = {}) => JSON.stringify({ type: "record", rec: { kind, t: Date.now(), ...fields } });

const isAlive = (pid: number): boolean => { try { process.kill(pid, 0); return true; } catch { return false; } };

const worker = (bundle: string, options: Partial<WorkerOptions> = {}): WorkerSession => observeWorker({ bundle, mark: "a-mark", profiles: "/the/profiles", ...options });

function everyEvent(session: WorkerSession): SessionEvent[] {
  const events: SessionEvent[] = [];
  for (const kind of EVENT_KINDS) session.on(kind, (event) => { events.push(event); });
  return events;
}

const recordsOf = (events: SessionEvent[]) => events.flatMap((event) => (event.source ? [event.source] : []));

/** Whether the engine started with `options` is given `flag`. */
async function isGiven(flag: string, options: Partial<WorkerOptions>): Promise<boolean> {
  const given = await argumentsOf(options);
  return given.includes(flag);
}

/** The command line of an engine started with `options`. */
async function argumentsOf(options: Partial<WorkerOptions>): Promise<string[]> {
  const given = standIn();
  const session = worker(given.bundle, options);
  await session.ready.engine;
  await session.close();
  return given.engine().args;
}

/** A bundle whose Python is the stand-in engine, which behaves as `behaviour` says and by default reaches no browser. */
function standIn(behaviour: Behaviour = {}) {
  const bundle = mkdtempSync(join(tmpdir(), "ae-worker-bundle-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify({ neverReaches: true, neverListens: true, ...behaviour }));
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\nimport(${JSON.stringify(new URL("../stand-in-engine.mjs", import.meta.url).href)});\n`);
  chmodSync(python, 0o755);
  return { bundle, engine: () => JSON.parse(readFileSync(join(bundle, "engine.json"), "utf8")) as Invocation };
}

test("the engine is told the mark of its browser and where the profiles are, and is given no port and no tree source (A11-945)", async () => {
  const given = await argumentsOf({});
  const at = given.indexOf("--browser-mark");
  assert.deepEqual(given.slice(at, at + 4), ["--browser-mark", "a-mark", "--profiles", "/the/profiles"]);
  for (const flag of ["--port", "--cdp", "--tree", "--fallback-after"]) assert.ok(!given.includes(flag), flag);
  const unnamed = await argumentsOf({ profiles: undefined });
  assert.equal(unnamed[unnamed.indexOf("--profiles") + 1], tmpdir());
});

for (const [option, flag] of [["verify", "--verify"], ["followNvdaFocus", "--follow-nvda-focus"], ["scrollAsNvda", "--scroll-as-nvda"]] as const) {
  test(`the engine is given ${flag} only when the config asks for it (A11-229, A11-1084, A11-1127)`, async () => {
    const answers = [await isGiven(flag, { [option]: true }), await isGiven(flag, {}), await isGiven(flag, { [option]: false })];
    assert.deepEqual(answers, [true, false, false]);
  });
}

test("the engine is told to leave the lists out only for `sweeps: false`", async () => {
  const answers = [await isGiven("--no-sweeps", { sweeps: false }), await isGiven("--no-sweeps", {})];
  assert.deepEqual(answers, [true, false]);
});

test("the session is handed out before the engine has booted, and its records are the engine's own, in order", async () => {
  const lines = [line("start", { what: "tree-source" }), line("start", { what: "devtools", browser: "Chrome/161.0.1.2" }), line("speech", { page: 1, cause: "focus", text: "one" }), line("dialogs", { page: 1 }), line("start", { what: "tree-source" }), line("start", { what: "devtools", browser: "Chrome/162.0.0.1" }), line("speech", { page: 2, cause: "focus", text: "in the browser that replaced it" })];
  const session = worker(standIn({ afterReady: lines }).bundle);
  assert.equal(session.bootMs, 0);
  const events = everyEvent(session);
  await session.ready.engine;
  await session.drain();
  assert.deepEqual([session.bootMs, session.failure], [1, null]);
  assert.deepEqual(recordsOf(events), lines.map((said) => (JSON.parse(said) as Said).rec));
  assert.deepEqual(events.filter((event) => event.kind === "session").map((event) => event.browser), ["Chrome/161.0.1.2", "Chrome/162.0.0.1"]);
  await session.close();
});

test("the session keeps no history of what it hears: the reporter holds the records, and nothing holds them twice", async () => {
  const heard = rs.spyOn(LiveSession.prototype, "watch");
  const session = worker(standIn({ afterReady: [line("start", { what: "tree-source" }), line("speech", { page: 1, text: "one" })] }).bundle);
  const events = everyEvent(session);
  await session.drain();
  const [kept] = heard.mock.contexts as LiveSession[];
  assert.equal(recordsOf(events).length, 2);
  assert.deepEqual(kept?.history(), []);
  heard.mockRestore();
  await session.close();
});

test("a drain gives the engine's own totals", async () => {
  const session = worker(standIn({ drains: [{ lostEvents: 4 }] }).bundle);
  const { source } = await session.drain();
  assert.equal(source?.lostEvents, 4);
  await session.close();
});

/** What `work` does on a made clock, which `setTimeout` then follows. */
async function onAMadeClock(work: Timed): Promise<void> {
  try {
    await startedOnAMadeClock(work);
  } finally {
    rs.useRealTimers();
  }
}

function startedOnAMadeClock(work: Timed): Promise<void> {
  rs.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  return work(advance);
}

const advance = (ms: number) => rs.advanceTimersByTimeAsync(ms);

test("a drain longer than a session's 60 s is waited for", async () => {
  const session = worker(standIn({ drainDelayMs: 300, drains: [{ lostEvents: 7 }] }).bundle);
  await session.ready.engine;
  await onAMadeClock(async (advance) => {
    const draining = session.drain();
    await advance(AN_HOUR);
    const { source } = await draining;
    assert.equal(source?.lostEvents, 7);
  });
  await session.close();
});

test("a browser that comes after an hour is still heard: there is no limit for the engine, the browser or a page", async () => {
  const given = standIn({ onDrain: [[line("start", { what: "tree-source" })]] });
  await onAMadeClock(async (advance) => {
    const session = worker(given.bundle);
    const events = everyEvent(session);
    await advance(AN_HOUR);
    await session.ready.engine;
    await advance(AN_HOUR);
    const { source } = await session.drain();
    assert.ok(source, "the session ended");
    await session.ready.browser;
    assert.equal(recordsOf(events).length, 1);
    await session.close();
  });
});

test("with a log, all the engine writes to stderr and what it sends that is no message go there, and none of it into the records or the terminal", async () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-worker-log-"));
  const log = join(folder, "deeper", "runtime-0.log");
  const given = standIn({ diagnostics: ["foresay: a notice", "noise of NVDA's"], afterReady: ["not json", JSON.stringify({ type: "nonsense" })] });
  const terminal = await stderrOf(async () => {
    const session = worker(given.bundle, { log });
    const events = everyEvent(session);
    await session.drain();
    assert.deepEqual(recordsOf(events), []);
    await session.close();
  });
  assert.equal(terminal, "");
  const written = readFileSync(log, "utf8");
  for (const expected of [/^foresay: a notice$/m, /^noise of NVDA's$/m, /the engine sent a line that is not a message: not json/, /the engine sent a message of a wrong shape/]) assert.match(written, expected);
});

test("a log that cannot be written loses the line and fails nothing", { skip: !existsSync("/dev/full") }, async () => {
  const session = worker(standIn({ afterReady: ["not json", line("start", { what: "tree-source" })] }).bundle, { log: "/dev/full" });
  const events = everyEvent(session);
  await session.drain();
  assert.equal(recordsOf(events).length, 1);
  await session.close();
});

/** Everything this process writes to its stderr while `work` runs. */
async function stderrOf(work: Unnamed): Promise<string> {
  const heard: string[] = [], restore = takeStderr(heard);
  try {
    await work();
    return heard.join("");
  } finally {
    restore();
  }
}

function takeStderr(heard: string[]): Restore {
  const { write } = process.stderr;
  process.stderr.write = (chunk: string | Uint8Array) => { heard.push(String(chunk)); return true; };
  return () => { process.stderr.write = write; };
}

const FAILURES: [string, Behaviour, string][] = [
  ["ends before it boots", { dies: "no" }, "the runtime exited 3 before it was ready"],
  ["dies before it answers a drain", { diesOnDrain: true }, "the runtime exited 4"],
  ["speaks another protocol", { protocol: 0, afterReady: [line("speech", { page: 1 })] }, "the engine speaks protocol 0 and this package needs 1. Install the runtime this package pins: npx foresay install"],
];

for (const [what, behaviour, failure] of FAILURES) {
  test(`an engine that ${what} rejects no call, gives no totals, and \`failure\` says why`, async () => {
    const session = worker(standIn(behaviour).bundle);
    const events = everyEvent(session);
    await Promise.allSettled([session.ready.engine]);
    const { source } = await session.drain();
    assert.deepEqual([source, session.failure], [undefined, failure]);
    assert.deepEqual(recordsOf(events), []);
    await session.close();
  });
}

/** A bundle whose Python is a shell script that says it is ready and then does `script`. */
function shellStandIn(script: string): string {
  const bundle = mkdtempSync(join(tmpdir(), "ae-worker-shell-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!/bin/sh\necho '{"type":"ready","protocol":1,"bootMs":1}'\n${script}\n`);
  chmodSync(python, 0o755);
  return bundle;
}

const ENDINGS = [["read line; exit 3", "the runtime exited 3"], ["read line; exit 0", "the runtime exited 0"], ["read line; kill -9 $$", "the runtime exited SIGKILL"], ["exit 2", "the runtime exited 2"]] as const;

for (const [script, failure] of ENDINGS) {
  test(`a drain of an engine that ends before it answers (${script}) is over, and says how it ended (A11-591)`, async () => {
    const session = worker(shellStandIn(script));
    await session.ready.engine;
    const { source } = await session.drain();
    assert.deepEqual([source, session.failure], [undefined, failure]);
    await session.close();
  });
}

test("an engine that ends when told to has not failed", async () => {
  const session = worker(standIn().bundle);
  await session.drain();
  await session.close();
  assert.equal(session.failure, null);
});

test("an engine that has not ended 3 s after it is told to is killed", async () => {
  const given = standIn({ ignoresQuit: true });
  const session = worker(given.bundle);
  await session.ready.engine;
  const { pid } = given.engine();
  const asked = Date.now();
  await session.close();
  const took = Date.now() - asked;
  assert.ok(took >= 2900 && took < 4500, `${took} ms`);
  assert.ok(!isAlive(pid));
});

test("an engine whose Python is not there rejects nothing, and `failure` says so", async () => {
  const session = worker("/no/bundle");
  await Promise.allSettled([session.ready.engine]);
  await session.drain();
  assert.match(session.failure ?? "", /ENOENT/);
  await session.close();
});

test("an engine that cannot be started at all gives a session that says why and hears nothing", async () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-worker-file-"));
  writeFileSync(join(folder, "bundle"), "");
  const session = worker(join(folder, "bundle"), { log: join(folder, "bundle", "runtime-0.log") });
  session.on("speech", () => assert.fail("heard"));
  await assert.rejects(session.ready.engine);
  const { source } = await session.drain();
  assert.deepEqual([session.bootMs, source, existsSync(join(folder, "bundle", "runtime-0.log"))], [0, undefined, false]);
  assert.match(session.failure ?? "", /^the engine could not be started: Error: (ENOTDIR|EEXIST)/);
  await session.close();
});

test("an engine that cannot be started leaves no rejection behind for a caller that never asks whether it is ready", async () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-worker-unasked-"));
  writeFileSync(join(folder, "bundle"), "");
  const unhandled: unknown[] = [], note = (reason: unknown) => { unhandled.push(reason); };
  process.on("unhandledRejection", note);
  worker(join(folder, "bundle"), { log: join(folder, "bundle", "runtime-0.log") });
  await setTimeout(50);
  process.off("unhandledRejection", note);
  assert.deepEqual(unhandled, []);
});

test("an engine that ends by itself with no drain asked has failed, and says how", async () => {
  const session = worker(shellStandIn("exit 2"));
  await session.ready.engine;
  while (session.failure === null) await setTimeout(10);
  assert.equal(session.failure, "the runtime exited 2");
  await session.close();
});

test("an engine of another protocol is refused to whoever waits for it, with the same words", async () => {
  const session = worker(standIn({ protocol: 0 }).bundle);
  await assert.rejects(session.ready.engine, /speaks protocol 0 and this package needs 1/);
  await session.close();
});

test("a bundle whose manifest cannot be read still gives the records, and the session says that", async () => {
  const lines = [line("start", { what: "tree-source" }), line("start", { what: "devtools", browser: "Chrome/161.0.1.2" })];
  const given = standIn({ afterReady: lines });
  writeFileSync(join(given.bundle, "bundle.json"), "not json");
  const session = worker(given.bundle);
  const events = everyEvent(session);
  await session.drain();
  assert.equal(recordsOf(events).length, 2);
  const errors = events.flatMap((event) => (event.kind === "error" ? [event] : []));
  assert.deepEqual(errors.map((event) => event.where), ["bundle"]);
  assert.match(errors[0]?.message ?? "", /^the runtime bundle cannot be read: /);
  await session.close();
});

test("a time limit of `Infinity` on a session is no limit, not one that has gone at once: not for a start, a drain or a close", async () => {
  const given = standIn({ neverReaches: false, neverListens: false, drainDelayMs: 100, pages: 1 });
  const timeouts = { engine: Infinity, browser: Infinity, page: Infinity, drain: Infinity, close: Infinity };
  const session = await foresay.expectBrowser({ bundle: given.bundle, timeouts });
  await session.ready.engine;
  const { complete } = await session.drain();
  assert.equal(complete, true);
  await session.close();
});
