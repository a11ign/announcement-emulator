#!/usr/bin/env node
/**
 * A Chromium's side of `--remote-debugging-pipe`, as far as a session asks of it: one blank page, more when asked, and a load for each navigation.
 * What it does otherwise comes from `behaviour.json` beside the executable that loaded it.
 */
import { spawn } from "node:child_process";
import { readFileSync, renameSync, writeFileSync, writeSync } from "node:fs";
import { Socket } from "node:net";
import { dirname, join } from "node:path";

const folder = dirname(process.argv[1]);
const behaviour = JSON.parse(readFileSync(join(folder, "behaviour.json"), "utf8"));
const state = { asked: [], pages: new Map([["T1", "about:blank"]]), loader: 0, buffer: "" };

const say = (message) => writeSync(4, `${JSON.stringify(message)}\0`);
const attach = (targetId) => say({ method: "Target.attachedToTarget", params: { sessionId: `S-${targetId}`, targetInfo: { targetId, type: "page", url: state.pages.get(targetId) } } });

function navigate({ url }, sessionId) {
  if (url.includes("refused")) return { errorText: "net::ERR_CONNECTION_REFUSED" };
  state.loader += 1;
  const loaderId = `L${state.loader}`, targetId = sessionId.slice(2);
  state.pages.set(targetId, url);
  if (url.includes("half-loads")) setTimeout(() => say({ method: "Page.frameNavigated", params: { frame: { loaderId } }, sessionId }), 10);
  else if (!url.includes("never-loads")) setTimeout(() => load({ targetId, url, loaderId, sessionId }), 10);
  return { loaderId };
}

function load({ targetId, url, loaderId, sessionId }) {
  say({ method: "Target.targetInfoChanged", params: { targetInfo: { targetId, url } } });
  say({ method: "Page.frameNavigated", params: { frame: { loaderId } }, sessionId });
  say({ method: "Page.loadEventFired", params: {}, sessionId });
}

function createTarget() {
  const targetId = `T${state.pages.size + 1}`;
  state.pages.set(targetId, "about:blank");
  attach(targetId);
  return { targetId };
}

function autoAttach() {
  setTimeout(() => { for (const targetId of state.pages.keys()) attach(targetId); }, 0);
  return {};
}

const ANSWERS = {
  "Browser.getVersion": () => ({ product: "HeadlessChrome/161.0.1.2" }),
  "Target.getTargets": () => ({ targetInfos: Array.from(state.pages, ([targetId, url]) => ({ targetId, url, type: "page" })) }),
  "Target.setAutoAttach": autoAttach,
  "Target.createTarget": createTarget,
  "Page.navigate": navigate,
  "Page.getLayoutMetrics": () => ({ cssLayoutViewport: { clientWidth: 800, clientHeight: 600 } }),
};

/** Reads the session's pipe. By a socket and not a file stream, whose read waits in a thread that keeps `process.exit` from ending the process. */
function serve() {
  new Socket({ fd: 3, readable: true, writable: false }).setEncoding("utf8").on("data", read).on("end", () => process.exit(0));
}

function read(data) {
  const parts = (state.buffer + data).split("\0");
  state.buffer = parts.pop();
  for (const part of parts) answer(JSON.parse(part));
}

function answer({ id, method, params, sessionId }) {
  state.asked.push({ method, params, sessionId });
  keepAsked();
  if (method === "Browser.close") process.exit(0);
  say({ id, result: ANSWERS[method]?.(params, sessionId) ?? {} });
  if (method === "Page.navigate" && params.url.includes("browser-goes")) setTimeout(() => process.exit(0), 20);
}

/** Replaces `asked.json` as a whole: a test reads it while the browser still answers. */
function keepAsked() {
  const next = join(folder, "asked.json.next");
  writeFileSync(next, JSON.stringify(state.asked));
  renameSync(next, join(folder, "asked.json"));
}

if (process.argv.includes("--version")) {
  console.log("Chromium 161.0.1.2");
  process.exit(0);
}
/** As a process of Chromium's own that is slower to end than the browser: in the browser's group, it makes a folder in the profile a moment after the browser ended. */
function lateWriter() {
  const profile = process.argv.find((given) => given.startsWith("--user-data-dir=")).split("=", 2)[1];
  const write = `const { mkdirSync } = require("node:fs"); const parent = process.ppid; const wait = setInterval(() => { try { process.kill(parent, 0); } catch { clearInterval(wait); setTimeout(() => mkdirSync(process.argv[1], { recursive: true }), 200); } }, 10);`;
  spawn(process.execPath, ["-e", write, profile + "/Default"], { stdio: "ignore" }).unref();
}

writeFileSync(join(folder, "browser.json"), JSON.stringify({ pid: process.pid, args: process.argv.slice(2) }));
if (behaviour.dies) {
  process.stderr.write(behaviour.dies);
  process.exit(1);
}
if (behaviour.garbles) writeSync(4, "oops\0null\0");
if (behaviour.leavesHelper) spawn("sleep", ["5"], { detached: true, stdio: ["ignore", "ignore", "inherit"] }).unref();
if (behaviour.diesSilently) process.exit(1);
if (behaviour.leavesWriter) lateWriter();
serve();
