/**
 * The part of core-check.sh that runs in the user's project, where the packed package is installed and Playwright is not: `foresay open` on the test site, read by keys that a
 * DevTools client of this script's own presses (no person presses one), ended by Ctrl+C, and a start that fails. After each, no process, profile or listening port may be left.
 * It imports the installed package only, and prints what it measured.
 */
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { connect } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

import { parseEvent } from "@a11ign/foresay/core";

import { overMcp } from "./core-check-mcp.mjs";
import { serve } from "./test-site/serve.mjs";

const WAIT_MS = 60_000;
const CLI = join("node_modules", "@a11ign", "foresay", "dist", "cli.mjs");
const SANDBOX = process.env.CORE_CHECK_SANDBOX === "off" ? ["--no-sandbox"] : [];
/** What is read, in the order the keys reach it: the page's load, then one thing for each Tab. */
const ON_LOAD = "heading, level 1, Hello";
const BY_TAB = ["Second page, link", "Name, edit"];

await check(await serve());
console.log("core-check: passed");

/** Every check, over the test `site`, which is closed after them. */
async function check(site) {
  try { await checkOn(site.url); } finally { await site.close(); }
}

async function checkOn(url) {
  await readByKeys(url);
  await recordAndCompare(url);
  await overMcp(url, { processOf, until, waitedFor, below, nothingLeft, sandbox: SANDBOX, onLoad: ON_LOAD });
  await failedStart();
  testSaysWhatToInstall();
}

/** Opens `url`, reads it by keys and ends it with Ctrl+C. */
async function readByKeys(url) {
  const run = open(url);
  await until(() => eventsOf(run).length > 0, () => waitedFor("a first event", run));
  const startMs = msSince(run.started);
  await spoken(run, ON_LOAD);
  const firstPredictionMs = msSince(run.started);
  const port = await pressTabs(run, url, BY_TAB);
  await sleep(2000);
  const ended = await interrupt(run);
  await nothingLeft(ended.started, port);
  report(run, { startMs, firstPredictionMs, ...ended });
}

/** Records `url` twice, read by keys the first time alone, then replays, compares and reports what was recorded. */
async function recordAndCompare(url) {
  await recorded(url, "read.foresay", BY_TAB);
  await recorded(url, "loaded.foresay", []);
  const replay = done(0, "replay", "read.foresay");
  for (const words of [ON_LOAD, ...BY_TAB]) assert.ok(replay.stdout.includes(words), replay.stdout);
  assert.match(done(0, "diff", "read.foresay", "read.foresay").stdout, /no difference/);
  assert.match(done(1, "diff", "read.foresay", "loaded.foresay").stdout, /- focus +Second page, link/);
  done(0, "report", "read.foresay", "--format", "html");
  assert.ok(textOf("read.foresay.html").includes(BY_TAB[0]));
  console.log("core-check: record, replay, diff and report work with no Playwright");
}

/** Records `url` into `file`, pressing Tab once for each of `byTab`, and ends it with Ctrl+C. */
async function recorded(url, file, byTab) {
  const run = open(url, ["record", "--output", file]);
  await spoken(run, ON_LOAD);
  await pressTabs(run, url, byTab);
  await sleep(2000);
  const ended = await interrupt(run);
  await nothingLeft(ended.started);
}

/** Runs the command `arguments_` to its end, which must be with `code`. */
function done(code, ...arguments_) {
  const ran = spawnSync(process.execPath, [CLI, ...arguments_], { encoding: "utf8" });
  assert.equal(ran.status, code, ran.stderr);
  return ran;
}

/** `foresay open`, or the `command` given, on `address` as a process of its own: what it has written, and its exit code when it has ended. */
function open(address, command = ["open"]) {
  return processOf([...command, address, "--headless", "--jsonl", ...SANDBOX]);
}

/** `foresay` with `arguments_` as a process of its own. */
function processOf(arguments_) {
  const child = spawn(process.execPath, [CLI, ...arguments_], { stdio: ["pipe", "pipe", "pipe"] });
  const run = { child, out: "", err: "", started: performance.now() };
  child.stdout.on("data", (data) => { run.out += data; });
  child.stderr.on("data", (data) => { run.err += data; });
  run.ended = new Promise((resolve) => child.on("close", (code, signal) => resolve(signal ?? code)));
  return run;
}

/** What `found` gives, once it gives anything; `waited` says what for, should it not. */
async function until(found, waited) {
  for (const end = Date.now() + WAIT_MS; Date.now() < end; await sleep(20)) {
    const value = found();
    if (value) return value;
  }
  throw new Error(`timed out waiting for ${waited()}`);
}

/** That `what` was waited for, and what the command of `run` had written by then. */
function waitedFor(what, run) {
  return `${what}\nstdout:\n${run.out}\nstderr:\n${run.err}`;
}

/** Every whole line of the stdout of `run` read back as an event: anything else there fails the check. */
function eventsOf(run) {
  return run.out.split("\n", Number.MAX_SAFE_INTEGER).slice(0, -1).map((line) => parseEvent(line));
}

function msSince(start) {
  return Math.round(performance.now() - start);
}

/** Waits for speech of `run` that holds `words`. */
async function spoken(run, words) {
  await until(() => eventsOf(run).some((event) => event.kind === "speech" && event.text.includes(words)), () => waitedFor(`speech with "${words}"`, run));
}

/** Presses Tab in the page at `url` of `run` once for each of `byTab` and waits for what each reaches; gives the browser's debugging port. */
async function pressTabs(run, url, byTab) {
  const { port, address } = await debugging();
  const client = await keyboard(address, url);
  for (const words of byTab) await pressAndHear(client, run, words);
  client.close();
  return port;
}

async function pressAndHear(client, run, words) {
  await client.tab();
  await spoken(run, words);
}

/** The browser's debugging port and address, from the one profile there is. */
async function debugging() {
  const file = await until(() => profiles().map((name) => join(tmpdir(), name, "DevToolsActivePort")).find((path) => textOf(path).includes("\n")), () => "the browser's port");
  const [port, path] = textOf(file).split("\n", 2);
  return { port: Number(port), address: `ws://127.0.0.1:${port}${path}` };
}

function profiles() {
  return readdirSync(tmpdir()).filter((name) => name.startsWith("foresay-profile-"));
}

/** The text of the file at `path`, or nothing where there is none: a process can end between being listed and being read. */
function textOf(path) {
  return existsSync(path) ? readIfStillThere(path) : "";
}

function readIfStillThere(path) {
  try { return readFileSync(path, "utf8"); } catch { return ""; }
}

/** A DevTools client of the browser at `address` that presses Tab in the page whose address starts with `start`, as a person does. */
async function keyboard(address, start) {
  const { send, close } = await connected(address);
  const { targetInfos } = await send("Target.getTargets");
  const { targetId } = targetInfos.find((target) => target.type === "page" && target.url.startsWith(start));
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  await send("Page.bringToFront", {}, sessionId);
  const key = (type) => send("Input.dispatchKeyEvent", { type, key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, sessionId);
  return { tab: async () => { await key("rawKeyDown"); await key("keyUp"); }, close };
}

/** The DevTools connection to `address`: `send` asks the browser, and `close` leaves it. */
async function connected(address) {
  const socket = new WebSocket(address);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  return { send: asker(socket), close: () => socket.close() };
}

/** What asks the browser over `socket` and resolves with its answer. */
function asker(socket) {
  const waiting = new Map();
  socket.addEventListener("message", ({ data }) => deliver(waiting, JSON.parse(data)));
  let id = 0;
  return (method, parameters = {}, sessionId) => new Promise((resolve, reject) => {
    id += 1;
    waiting.set(id, ({ result, error }) => (error ? reject(new Error(`${method}: ${error.message}`)) : resolve(result)));
    socket.send(JSON.stringify({ id, method, params: parameters, sessionId }));
  });
}

/** Gives `answer` to whoever in `waiting` asked under its id. An event has no id, and nobody waits for it. */
function deliver(waiting, answer) {
  const answered = waiting.get(answer.id);
  if (typeof answered === "function") answered(answer);
}

/** Ctrl+C: gives the processes `run` had, the memory they held just before, and how long the command took to exit. */
async function interrupt(run) {
  const started = below(run.child.pid);
  const restingMb = Math.round([run.child.pid, ...started].reduce((sum, pid) => sum + proportionalKb(pid), 0) / 1024);
  const interrupted = performance.now();
  run.child.kill("SIGINT");
  assert.equal(await run.ended, 130, run.err);
  return { started, restingMb, drainMs: msSince(interrupted) };
}

/** Every process under `root`. */
function below(root) {
  const pids = readdirSync("/proc").filter((name) => /^\d+$/.test(name)).map(Number);
  const parents = new Map(pids.map((pid) => [pid, Number(statusOf(pid, "PPid"))]));
  const under = (pid) => [...parents].filter(([, parent]) => parent === pid).flatMap(([child]) => [child, ...under(child)]);
  return under(root);
}

/** The value of `field` in the status of the process `pid`. */
function statusOf(pid, field) {
  return new RegExp(String.raw`^${field}:\s+(\S+)`, "m").exec(textOf(`/proc/${pid}/status`))?.[1];
}

/** The memory of `pid` with each shared page counted once between those that share it, so that a sum over a browser's processes does not count it many times. */
function proportionalKb(pid) {
  return Number(/^Pss:\s+(\d+)/m.exec(textOf(`/proc/${pid}/smaps_rollup`))?.[1] ?? 0);
}

/** Nothing of `started`, no profile and no listener on `port` is left. */
async function nothingLeft(started, port) {
  for (let i = 0; i < 100 && started.some(isRunning); i += 1) await sleep(100);
  assert.deepEqual(started.filter(isRunning).map((pid) => textOf(`/proc/${pid}/cmdline`)), [], "processes were left");
  assert.deepEqual(profiles(), [], "a profile was left");
  if (port) assert.equal(await listening(port), false, "the debugging port still listens");
}

function isRunning(pid) {
  return !["Z", undefined].includes(statusOf(pid, "State"));
}

function listening(port) {
  return new Promise((resolve) => {
    const socket = connect(port, "127.0.0.1", () => { socket.destroy(); resolve(true); });
    socket.on("error", () => resolve(false));
  });
}

/** Prints what the command of `run` told a person, the speech among its events, and its `figures`; the last event must say that the session ended. */
function report(run, figures) {
  const { startMs, firstPredictionMs, restingMb, drainMs } = figures;
  const events = eventsOf(run);
  const last = events.at(-1);
  assert.equal(last.kind === "status" && last.status, "closed", "the last event says the session ended");
  console.log(run.err.trimEnd());
  const speech = events.filter((each) => each.kind === "speech");
  for (const event of speech) console.log(`core-check: speech (${event.cause}): ${event.text}`);
  console.log(`core-check: figures: first event ${startMs} ms, first prediction ${firstPredictionMs} ms, memory at rest ${restingMb} MiB (PSS), Ctrl+C to exit ${drainMs} ms`);
}

/** A page that no server answers for: the command fails, stdout still holds events alone, and nothing is left. */
async function failedStart() {
  const run = open("http://127.0.0.1:9/");
  const started = new Set();
  const look = setInterval(() => { for (const pid of below(run.child.pid)) started.add(pid); }, 20);
  const code = await run.ended;
  clearInterval(look);
  assert.equal(code, 1, run.err);
  assert.ok(eventsOf(run).length > 0, "a failed start told no event");
  await nothingLeft([...started]);
  console.log("core-check: a failed start exits 1 and leaves nothing");
}

/** `foresay test` needs Playwright, and says what to install. */
function testSaysWhatToInstall() {
  const done = spawnSync(process.execPath, [CLI, "test"], { encoding: "utf8" });
  assert.equal(done.status, 1, done.stdout);
  assert.match(done.stderr, /@a11ign\/foresay-playwright is not installed here.*npm i -D @a11ign\/foresay-playwright @playwright\/test/);
  console.log("core-check: foresay test says what to install");
}
