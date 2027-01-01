import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { chmodSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

import { EVIDENCE_FIELDS } from "../evidence-fields.ts";
import { LABEL } from "../label.ts";
import { parseEvent } from "../session/events.ts";
import type { Behaviours, Invocation } from "../session/stand-ins.types.ts";
import { argumentsOf } from "./arguments.ts";
import type { Check, CommandRun, Given, Holds } from "./open.test.types.ts";

const CLI = fileURLToPath(new URL("../cli.ts", import.meta.url));
const PAGE = "http://site/";
const ESCAPE = "\u{1B}", C1_ESCAPE = "\u{9B}";

const said = (rec: Record<string, unknown>) => ({ type: "record", rec: { t: Date.now() + 60_000, page: 0, url: PAGE, ...rec } });
const speech = (text: string) => said({ kind: "speech", cause: "focus", text, utterances: [text] });
const sweep = said({ kind: "sweep", trigger: "load", lists: { headings: ["Hello, heading"], links: [] }, counts: { headings: 1, links: 0 } });
const flag = said({ kind: "flag", flag: "unnamed-control", detail: `a button${ESCAPE}[2J` });

/** Every line of `out` read back as an event. */
const eventsIn = (out: string) => out.split("\n").filter(Boolean).map((line) => parseEvent(line));

const isAlive = (pid: number): boolean => { try { return process.kill(pid, 0); } catch { return false; } };

/** The lines of `out` with each time as `+T`. */
const timeless = (out: string): string[] => out.replaceAll(/\+\d+\.\d\ds/g, "+T").split("\n").filter(Boolean);

test("each announcement is a line in the report's form, under its page's own line; flags come at the end and Ctrl+C exits 130", async () => {
  const failed = said({ kind: "error", where: "sweeper", message: "no tree" });
  const given = standIns({ engine: { afterReady: [speech("Create account, button"), sweep, failed], onDrain: [[flag]] } });
  const run = command(given, [PAGE]);
  assert.equal(await interrupted(run, "no tree"), 130);
  assert.deepEqual(timeless(run.out), [
    `+T  page    ${PAGE}`,
    "+T  focus   Create account, button",
    "+T  lists: 1 headings",
    "! +T  error (sweeper): no tree",
    "+T  flag    unnamed-control: a button\\u001b[2J",
  ]);
  assert.ok(run.err.includes(LABEL), run.err);
  assert.match(run.err, /^foresay: browser Chromium 161\.0\.0\.0 at |^foresay: browser Chromium 161\.0\.1\.2 at .* \(chosen by FORESAY_BROWSER\)$/m);
  assert.match(run.err, /^foresay: runtime with NVDA release-1, engine c0ffee$/m);
  assert.match(run.err, /agreement/);
  assertNothingLeft(given, run);
});

test("`--lists` prints the lists in full, and the browsing options reach the browser and the engine", async () => {
  const given = standIns({ engine: { afterReady: [sweep] } });
  const run = command(given, [PAGE, "--lists", "--headless", "--no-sandbox", "--no-sweeps"]);
  assert.equal(await interrupted(run, "Hello, heading"), 130);
  assert.deepEqual(timeless(run.out).slice(1), ["+T  lists: 1 headings", "    headings: Hello, heading"]);
  assert.match(run.err, /warning: the browser runs without its sandbox/);
  assert.deepEqual(["--headless", "--no-sandbox"].filter((wanted) => !given.browserStarted().args.includes(wanted)), []);
  assert.ok(given.engineStarted().args.includes("--no-sweeps"), given.engineStarted().args.join(" "));
});

test("`--jsonl` writes nothing but events on stdout, safe for a terminal and with no evidence field", async () => {
  const text = `a${C1_ESCAPE}2Jb`;
  const given = standIns({ engine: { afterReady: [speech(text)] } });
  const run = command(given, [PAGE, "--jsonl"]);
  assert.equal(await interrupted(run, "speech"), 130);
  const events = eventsIn(run.out);
  assert.deepEqual(events.flatMap((event) => (event.kind === "speech" ? event.text : [])), [text]);
  assert.ok(!run.out.includes(C1_ESCAPE), "a control character went to the terminal");
  assert.deepEqual(events.flatMap((event) => Object.keys(event)).filter((key) => (EVIDENCE_FIELDS as readonly string[]).includes(key)), []);
  assert.deepEqual([events.at(-1)?.kind, events.filter((event) => event.kind === "session").length], ["status", 1]);
  assert.ok(run.err.includes(LABEL), run.err);
});

test("a browser that is closed ends the command with 0", async () => {
  const given = standIns();
  const run = command(given, [`${PAGE}browser-goes`]);
  assert.equal(await run.ended, 0);
  assert.equal(run.out, "");
  assertNothingLeft(given, run);
});

test("SIGTERM and SIGHUP end the session as Ctrl+C does, each with its own code", async () => {
  await assertEndsBy("SIGTERM", 143);
  await assertEndsBy("SIGHUP", 129);
});

async function assertEndsBy(signal: NodeJS.Signals, code: number): Promise<void> {
  const given = standIns({ engine: { afterReady: [speech("here")] } });
  const run = command(given, [PAGE]);
  assert.equal(await interrupted(run, "here", signal), code);
  assertNothingLeft(given, run);
}

function assertNothingLeft(given: Given, run: CommandRun): void {
  assert.deepEqual(run.profiles(), []);
  assert.deepEqual([given.engineStarted().pid, given.browserStarted().pid].filter(isAlive), []);
}

/** Sends `signals` once `run` has written `words`, and gives its exit code. */
async function interrupted(run: CommandRun, words: string, ...signals: NodeJS.Signals[]): Promise<number> {
  await until(run, () => run.out.includes(words));
  const sent: NodeJS.Signals[] = signals.length > 0 ? signals : ["SIGINT"];
  for (const signal of sent) await send(run, signal);
  return await run.ended;
}

async function send(run: CommandRun, signal: NodeJS.Signals): Promise<void> {
  run.child.kill(signal);
  await sleep(700);
}

/** Waits until `holds` does of `run`, and fails with what it wrote where it does not. */
async function until(run: CommandRun, holds: Holds): Promise<void> {
  for (const end = Date.now() + 20_000; !holds(); await sleep(20)) assert.ok(Date.now() < end, `not in time:\n${run.out}\n${run.err}`);
}

/** `foresay open` with `commandLine` over the stand-ins `given`, as a process of its own with a temporary folder of its own; `named` is what its environment says of the browser. */
function command(given: Given, commandLine: string[], named?: NodeJS.ProcessEnv): CommandRun {
  const temporary = mkdtempSync(join(tmpdir(), "ae-open-tmp-"));
  const environment = { ...process.env, TMPDIR: temporary, ANNOUNCEMENT_EMULATOR_BUNDLE: given.bundle, FORESAY_BROWSER: undefined, ...(named ?? { FORESAY_BROWSER: given.browser }) };
  const child = spawn(process.execPath, [CLI, "open", ...commandLine], { env: environment, stdio: "pipe" });
  const run = { child, out: "", err: "", profiles: () => readdirSync(temporary).filter((name) => name.startsWith("foresay-profile-")) } as CommandRun;
  child.stdout.on("data", (data: Buffer) => { run.out += data.toString(); });
  child.stderr.on("data", (data: Buffer) => { run.err += data.toString(); });
  run.ended = exitCode(run.child);
  return run;
}

async function exitCode(child: CommandRun["child"]): Promise<number> {
  const [code] = (await once(child, "close")) as [number];
  return code;
}

/** A bundle whose Python is the stand-in engine, behaving as `engine` says, and a stand-in browser that does as `browser` says. */
function standIns({ engine = {}, browser = {} }: Behaviours = {}): Given {
  const bundle = mkdtempSync(join(tmpdir(), "ae-open-bundle-")), folder = mkdtempSync(join(tmpdir(), "ae-open-browser-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify(engine));
  writeFileSync(join(folder, "behaviour.json"), JSON.stringify(browser));
  executable(join(bundle, "python", "bin", "python3"), "stand-in-engine.mjs");
  const browserAt = executable(join(folder, "chromium"), "stand-in-browser.mjs");
  const read = (path: string): Invocation => JSON.parse(readFileSync(path, "utf8")) as Invocation;
  return { bundle, browser: browserAt, engineStarted: () => read(join(bundle, "engine.json")), browserStarted: () => read(join(folder, "browser.json")) };
}

function executable(path: string, script: string): string {
  writeFileSync(path, `#!${process.execPath}\nimport(${JSON.stringify(new URL(`../session/${script}`, import.meta.url).href)});\n`);
  chmodSync(path, 0o755);
  return path;
}

test("a second Ctrl+C skips a drain that is not answered, and the last line says what is missing", async () => {
  const given = standIns({ engine: { afterReady: [speech("here")], neverDrains: true } });
  const run = command(given, [PAGE]);
  await until(run, () => run.out.includes("here"));
  const started = Date.now();
  assert.equal(await interrupted(run, "here", "SIGINT", "SIGINT"), 130);
  assert.ok(Date.now() - started < 4000, "the drain was waited for");
  assert.equal(timeless(run.out).at(-1), "! the drain was skipped, so the last speech and the flags may be missing");
  assertNothingLeft(given, run);
});

test("a drain cut short says what is missing in the last line, on stderr where stdout is events", async () => {
  const given = standIns({ engine: { afterReady: [speech("here")], diesOnDrain: true } });
  const run = command(given, [PAGE, "--jsonl"]);
  assert.equal(await interrupted(run, "here"), 130);
  assert.match(run.err, /^! not all was told: the engine had ended, so the last speech and the flags may be missing$/m);
  assert.ok(eventsIn(run.out).length > 0, run.out);
});

test("an engine that dies ends the command with 1 and says what to do", async () => {
  const given = standIns({ engine: { afterReady: [speech("here")] } });
  const run = command(given, [PAGE]);
  await until(run, () => run.out.includes("here"));
  process.kill(given.engineStarted().pid, "SIGKILL");
  assert.equal(await run.ended, 1);
  assert.match(run.err, /^foresay: the engine ended, so nothing more is predicted\nforesay: `npx foresay doctor`/m);
  assertNothingLeft(given, run);
});

test("a reader of stdout that has gone ends the session", async () => {
  const given = standIns({ engine: { afterReady: [speech("here")] } });
  const run = command(given, [PAGE]);
  run.child.stdout.destroy();
  assert.equal(await run.ended, 0, run.err);
  assertNothingLeft(given, run);
});

test("a navigation that is refused is a failure, and what stdout holds is still events only", async () => {
  const given = standIns();
  const run = command(given, [`${PAGE}refused`, "--jsonl"]);
  assert.equal(await run.ended, 1);
  assert.match(run.err, /ERR_CONNECTION_REFUSED\nforesay: Check the address, and that its server is running\./);
  assert.ok(eventsIn(run.out).length > 0, run.out);
  assertNothingLeft(given, run);
});

test("a start that fails says what to do, writes no event and leaves nothing", async () => {
  const failures: [Behaviours, RegExp][] = [
    [{ browser: { dies: "No usable sandbox!" } }, /sandbox on this machine.*\nforesay: Set up the sandbox, or run with --no-sandbox/],
    [{ browser: { diesSilently: true } }, /did not start.*\nforesay: Name another browser with --browser\./],
    [{ engine: { dies: "no NVDA" } }, /no NVDA.*\nforesay: Run `npx foresay install`\./],
  ];
  for (const [behaviours, message] of failures) await assertStartFails(behaviours, message);
});

async function assertStartFails(behaviours: Behaviours, message: RegExp): Promise<void> {
  const given = standIns(behaviours);
  const run = command(given, [PAGE, "--jsonl"]);
  assert.equal(await run.ended, 1);
  assert.match(run.err, message);
  assert.deepEqual([run.out, run.profiles()], ["", []]);
}

test("no browser to use is said before anything is started", async () => {
  const given = standIns();
  const run = command(given, [PAGE, "--browser", "/nowhere/chrome"]);
  assert.equal(await run.ended, 1);
  assert.match(run.err, /^foresay: \/nowhere\/chrome \(from --browser\) is not a file: .*--browser.*\nforesay: `npx foresay doctor`/m);
  assert.deepEqual([run.out, existsSync(join(given.bundle, "engine.json"))], ["", false]);
});

test("Ctrl+C while the session starts cancels it and leaves nothing", async () => {
  const given = standIns({ engine: { isSilent: true } });
  const run = command(given, [PAGE]);
  await until(run, () => existsSync(join(given.bundle, "engine.json")) && run.profiles().length === 1);
  await sleep(300);
  run.child.kill("SIGINT");
  assert.equal(await run.ended, 130);
  assert.equal(run.out, "");
  assertNothingLeft(given, run);
});

test("a wrong command line exits 2 and says the form to write", async () => {
  const given = standIns();
  const wrong: [string[], RegExp][] = [
    [[], /open takes one address/],
    [[PAGE, PAGE], /open takes one address/],
    [["example.com"], /"example\.com" is not an http:, https: or file: address\. Write it in full, such as https:\/\/example\.com/],
    [["localhost:3000"], /is not an http:/],
    [["javascript:alert(1)"], /is not an http:/],
    [[PAGE, "--nope"], /--nope/],
    [[PAGE, "--viewport", "wide"], /is not a window size/],
  ];
  for (const [commandLine, message] of wrong) await assertRefused(command(given, commandLine), message);
});

async function assertRefused(run: CommandRun, message: RegExp): Promise<void> {
  assert.equal(await run.ended, 2, run.err);
  assert.match(run.err, message);
  assert.equal(run.out, "");
}

test("with no browser named, the installed one that `foresay doctor` would say is started", { skip: process.platform !== "linux" }, async () => {
  const given = standIns({ engine: { afterReady: [speech("here")] } });
  const folder = mkdtempSync(join(tmpdir(), "ae-installed-")), installed = join(folder, "google-chrome-stable");
  copyFileSync(given.browser, installed);
  chmodSync(installed, 0o755);
  writeFileSync(join(folder, "behaviour.json"), "{}");
  const run = command(given, [PAGE], { PATH: folder });
  assert.equal(await interrupted(run, "here"), 130);
  assert.match(run.err, /google-chrome-stable \(chosen by search\)$/m);
  assert.ok(existsSync(join(folder, "browser.json")), "the browser on the PATH was not the one started");
});

test("a profile is gone at the end though a process of the browser was still to write in it", async () => {
  const given = standIns({ browser: { leavesWriter: true } });
  const run = command(given, [`${PAGE}browser-goes`]);
  assert.equal(await run.ended, 0);
  await sleep(600);
  assert.deepEqual(run.profiles(), []);
});

test("a browser that closes is followed by one last drain, and the flags it gives are printed", async () => {
  const given = standIns({ engine: { onDrain: [[flag]] } });
  const run = command(given, [`${PAGE}browser-goes`]);
  assert.equal(await run.ended, 0);
  assert.deepEqual(timeless(run.out).slice(1), ["+T  flag    unnamed-control: a button\\u001b[2J"]);
});

test("a last drain that loses something says so as the session ends", async () => {
  const given = standIns({ engine: { drains: [{ skippedSweeps: 1 }] } });
  const run = command(given, [`${PAGE}browser-goes`]);
  assert.equal(await run.ended, 0);
  assert.deepEqual(timeless(run.out), ["! not all was told: some lists were not read"]);
});

test("a close while the last drain of a closed browser runs leaves the browser as why it ended", async () => {
  const given = standIns({ engine: { neverDrains: true } });
  const run = command(given, [`${PAGE}browser-goes`, "--jsonl"]);
  await until(run, () => run.out.includes('"page-ready"'));
  await sleep(500);
  assert.equal(await interrupted(run, "", "SIGINT", "SIGINT"), 130);
  const closed = eventsIn(run.out).at(-1);
  assert.deepEqual(closed?.kind === "status" && [closed.status, closed.reason], ["closed", "browser-closed"]);
});

test("a reader that takes nothing does not keep two Ctrl+C from ending the command", async () => {
  const given = standIns({ engine: { afterReady: Array.from({ length: 2000 }, () => speech("long ".repeat(200))) } });
  const run = command(given, [PAGE]);
  run.child.stdout.pause();
  await until(run, () => run.err.includes("press Ctrl+C"));
  await sleep(1000);
  const exited = once(run.child, "exit");
  await send(run, "SIGINT");
  await send(run, "SIGINT");
  const [code] = (await Promise.race([exited, sleep(20_000, ["still running"], { ref: false })])) as [number | string];
  run.child.kill("SIGKILL");
  assert.equal(code, 130);
  assertNothingLeft(given, run);
});

test("a runtime that names no NVDA release is said to be of an unknown one", async () => {
  const given = standIns();
  writeFileSync(join(given.bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee" }));
  const run = command(given, [`${PAGE}browser-goes`]);
  assert.equal(await run.ended, 0);
  assert.match(run.err, /^foresay: runtime with NVDA unknown, engine c0ffee$/m);
});

test("the address is read on a Node 20 that has no `URL.parse`, as those before 20.18 have not", () => {
  withoutUrlParse(() => {
    assert.equal(argumentsOf(["https://example.com"]).asked?.url, "https://example.com");
    assert.match(argumentsOf(["example.com"]).problem ?? "", /^"example.com" is not an http:, https: or file: address/);
  });
});

/** Runs `check` with `URL.parse` taken away, and puts it back whatever `check` does. */
function withoutUrlParse(check: Check): void {
  const { parse } = URL;
  try {
    Reflect.deleteProperty(URL, "parse");
    check();
  } finally {
    URL.parse = parse;
  }
}
