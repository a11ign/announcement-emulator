import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

import { EVIDENCE_FIELDS } from "../format.ts";
import { LABEL } from "../label.ts";
import { parseEvent } from "../session/events.ts";
import type { Behaviours } from "../session/stand-ins.types.ts";
import type { CommandRun, Given } from "./open.test.types.ts";

const CLI = fileURLToPath(new URL("../cli.ts", import.meta.url));
const PAGE = "http://site/";

const said = (rec: Record<string, unknown>) => ({ type: "record", rec: { t: Date.now() + 60_000, page: 0, url: PAGE, ...rec } });
const speech = (text: string) => said({ kind: "speech", cause: "focus", text, utterances: [text] });
const sweep = said({ kind: "sweep", trigger: "load", lists: { headings: ["Hello, heading"], links: [] }, counts: { headings: 1, links: 0 } });
const flag = said({ kind: "flag", flag: "unnamed-control", detail: "a button\u001b[2J" });

/** A bundle whose Python is the stand-in engine and a stand-in browser, behaving as `behaviours` say. */
function standIns({ engine = {}, browser = {} }: Behaviours = {}): Given {
  const bundle = mkdtempSync(join(tmpdir(), "ae-open-bundle-")), folder = mkdtempSync(join(tmpdir(), "ae-open-browser-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify(engine));
  writeFileSync(join(folder, "behaviour.json"), JSON.stringify(browser));
  executable(join(bundle, "python", "bin", "python3"), "stand-in-engine.mjs");
  const browserAt = executable(join(folder, "chromium"), "stand-in-browser.mjs");
  const read = (path: string) => (JSON.parse(readFileSync(path, "utf8")) as { args: string[]; pid: number; });
  return { bundle, browser: browserAt, engineStarted: () => read(join(bundle, "engine.json")), browserStarted: () => read(join(folder, "browser.json")) };
}

function executable(path: string, script: string): string {
  writeFileSync(path, `#!${process.execPath}\nimport(${JSON.stringify(new URL(`../session/${script}`, import.meta.url).href)});\n`);
  chmodSync(path, 0o755);
  return path;
}

/** `foresay open` with `commandLine` over the stand-ins `given`, as a process of its own with a temporary folder of its own. */
function command(given: Given, commandLine: string[]): CommandRun {
  const temporary = mkdtempSync(join(tmpdir(), "ae-open-tmp-"));
  const env = { ...process.env, TMPDIR: temporary, ANNOUNCEMENT_EMULATOR_BUNDLE: given.bundle, FORESAY_BROWSER: given.browser };
  const child = spawn(process.execPath, [CLI, "open", ...commandLine], { env, stdio: "pipe" });
  const run = { child, out: "", err: "", profiles: () => readdirSync(temporary).filter((name) => name.startsWith("foresay-profile-")) } as CommandRun;
  child.stdout.on("data", (data: Buffer) => { run.out += data.toString(); });
  child.stderr.on("data", (data: Buffer) => { run.err += data.toString(); });
  run.ended = once(child, "close").then(([code]) => code as number);
  return run;
}

/** Waits until `found` holds of `run`, and fails with what it wrote where it does not. */
async function until(run: CommandRun, found: () => boolean): Promise<void> {
  for (const end = Date.now() + 20_000; !found(); await sleep(20)) assert.ok(Date.now() < end, `not in time:\n${run.out}\n${run.err}`);
}

/** Sends `signals` once `run` has written `words`, and gives its exit code. */
async function interrupted(run: CommandRun, words: string, ...signals: NodeJS.Signals[]): Promise<number> {
  await until(run, () => run.out.includes(words));
  for (const signal of signals.length > 0 ? signals : ["SIGINT" as const]) {
    run.child.kill(signal);
    await sleep(100);
  }
  return await run.ended;
}

const alive = (pid: number): boolean => { try { return process.kill(pid, 0); } catch { return false; } };

function assertNothingLeft(given: Given, run: CommandRun): void {
  assert.deepEqual(run.profiles(), []);
  assert.deepEqual([given.engineStarted().pid, given.browserStarted().pid].filter(alive), []);
}

/** The lines of stdout with each time as `+T`. */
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
  const text = "a\u009b2Jb";
  const given = standIns({ engine: { afterReady: [speech(text)] } });
  const run = command(given, [PAGE, "--jsonl"]);
  assert.equal(await interrupted(run, "speech"), 130);
  const events = run.out.split("\n").filter(Boolean).map((line) => parseEvent(line));
  assert.deepEqual(events.flatMap((event) => (event.kind === "speech" ? [event.text] : [])), [text]);
  assert.ok(!run.out.includes("\u009b"), "a control character went to the terminal");
  assert.deepEqual(events.flatMap((event) => Object.keys(event)).filter((key) => (EVIDENCE_FIELDS as readonly string[]).includes(key)), []);
  assert.deepEqual([events.at(-1)!.kind, events.filter((event) => event.kind === "session").length], ["status", 1]);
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
  for (const [signal, code] of [["SIGTERM", 143], ["SIGHUP", 129]] as const) {
    const given = standIns({ engine: { afterReady: [speech("here")] } });
    const run = command(given, [PAGE]);
    assert.equal(await interrupted(run, "here", signal), code);
    assertNothingLeft(given, run);
  }
});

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
  run.out.split("\n").filter(Boolean).forEach((line) => parseEvent(line));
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
  run.out.split("\n").filter(Boolean).forEach((line) => parseEvent(line));
  assertNothingLeft(given, run);
});

test("a start that fails says what to do, writes no event and leaves nothing", async () => {
  const failures: [Behaviours, RegExp][] = [
    [{ browser: { dies: "No usable sandbox!" } }, /sandbox on this machine.*\nforesay: Set up the sandbox, or run with --no-sandbox/],
    [{ browser: { diesSilently: true } }, /did not start.*\nforesay: Name another browser with --browser\./],
    [{ engine: { dies: "no NVDA" } }, /no NVDA.*\nforesay: Run `npx foresay install`\./],
  ];
  for (const [behaviours, message] of failures) {
    const given = standIns(behaviours);
    const run = command(given, [PAGE, "--jsonl"]);
    assert.equal(await run.ended, 1);
    assert.match(run.err, message);
    assert.deepEqual([run.out, run.profiles()], ["", []]);
  }
});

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
  for (const [commandLine, message] of wrong) {
    const run = command(given, commandLine);
    assert.equal(await run.ended, 2, commandLine.join(" "));
    assert.match(run.err, message);
    assert.equal(run.out, "");
  }
});
