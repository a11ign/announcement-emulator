/**
 * Makes the benchmark's committed inputs (A11-1202): for each case, the raw answers the browser gave for one full tree read, and the recording of a session, both written by the runtime itself (`AE_RAW`, `AE_RECORD`).
 *
 *     node benchmark/make-inputs.mjs <layout> [--tree <checkout>] [--out <folder>] [--case <name>] [--settle <ms>]
 *
 * <layout> is a folder with the bundle's Python and NVDA. Run it again only to change the committed inputs: two runs do not give the same bytes (times, ports), and every count moves with them.
 * `compare.py --full` records the heavy cases with it on the day, with the base's runtime (`--tree`) into its output folder (`--out`): those are too large to commit.
 */
import { spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createServer as createSocket } from "node:net";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";

import { chromium } from "@playwright/test";

import { CASES as COMMITTED, HEAVY_CASES, SECOND_PAGE } from "./made-pages.mjs";

const argument = (name, fallback) => { const at = process.argv.indexOf(`--${name}`); return at === -1 ? fallback : process.argv[at + 1]; };
const layout = resolve(process.argv[2] ?? "");
const python = join(layout, "python", "bin", "python3");
const tree = resolve(argument("tree", join(import.meta.dirname, "..", "..")));
const out = resolve(argument("out", join(import.meta.dirname, "inputs")));
const only = argument("case", null);
const CASES = only ? [...COMMITTED, ...HEAVY_CASES].filter((made) => made.name === only) : COMMITTED;
/** How long the runtime is given to read the page and speak after something was done to it, in ms. */
const SETTLE_MS = Number(argument("settle", 700));
/** xz is the smallest of what Python reads: a recording holds the whole tree at every read, and is twenty times smaller for it than with gzip. */
const PACK = "import lzma, sys, zlib; data = sys.stdin.buffer.read(); data = zlib.decompress(data, 47) if data[:2] == bytes([31, 139]) else data; open(sys.argv[1], 'wb').write(lzma.compress(data, preset=9))";

await makeAll();

/** Every case recorded, and the index that names them and the browser they were recorded in. A count of a heavy case takes longer than its whole benchmark: its nodes are counted where it is timed. */
async function makeAll() {
  const server = await serve();
  mkdirSync(out, { recursive: true });
  const versions = [];
  for (const made of CASES) versions.push(await record(made, `http://127.0.0.1:${server.address().port}`));
  server.close();
  const cases = CASES.map((made) => made.name);
  writeFileSync(join(out, "index.json"), `${JSON.stringify({ chromium: versions[0], cases, ...(!only && { nodes: nodesOf(cases) }) }, null, 2)}\n`);
}

/** How many nodes this checkout's runtime makes of each of `cases`, as the benchmark's driver converts it. */
function nodesOf(cases) {
  const work = mkdtempSync(join(tmpdir(), "benchmark-nodes-"));
  const found = join(work, "counted.json");
  const ran = spawnSync(python, ["-s", "-P", "-B", join(import.meta.dirname, "replay_driver.py"), "count", join(import.meta.dirname, "..", ".."), out, found, ...cases], {
    env: { PATH: process.env.PATH, HOME: process.env.HOME, EMU_DOWNLOADS: layout, PYTHONHASHSEED: "0", PYTHONUTF8: "1" },
    stdio: ["ignore", "inherit", "inherit"],
  });
  if (ran.status !== 0) throw new Error("could not count the nodes of the inputs");
  const counted = JSON.parse(readFileSync(found, "utf8")).cases;
  rmSync(work, { recursive: true, force: true });
  return Object.fromEntries(cases.map((name) => [name, counted[name].conversion.nodes]));
}

/** The made pages, by their names. */
async function serve() {
  const server = createServer((request, response) => {
    response.writeHead(200, { "content-type": "text/html; charset=utf-8" });
    response.end(request.url === "/second" ? SECOND_PAGE : (CASES.find((made) => `/${made.name}` === request.url)?.page ?? ""));
  }).listen(0, "127.0.0.1");
  await once(server, "listening");
  return server;
}

/** One case, `made`, recorded from the pages at `url`; the version of the browser it was recorded in. */
async function record(made, url) {
  const run = await started();
  try {
    return await recorded(made, url, run);
  } finally {
    await ended(run);
  }
}

/** The case `made` done and kept; the version of the browser of `run`, which read the pages at `url`. */
async function recorded(made, url, run) {
  await drive(made, url, run);
  keep(made.name, run.work);
  return run.browser.version();
}

/** A browser, the runtime that reads it and the folder the runtime keeps what it was given in. */
async function started() {
  const work = mkdtempSync(join(tmpdir(), "benchmark-inputs-"));
  const cdp = await freePort();
  const browser = await chromium.launch({ args: [`--remote-debugging-port=${cdp}`] });
  return { work, browser, runtime: startRuntime(cdp, work) };
}

/** What `started` gave as `run`, ended and removed. */
async function ended(run) {
  run.runtime.child.kill();
  await run.browser.close();
  rmSync(run.work, { recursive: true, force: true });
}

/** What is done to the page of the case `made`, served at `url`, with the runtime of `run` reading it in its browser. */
async function drive(made, url, run) {
  await run.runtime.ready;
  const page = await run.browser.newPage();
  await step(() => page.goto(`${url}/${made.name}`));
  await made.steps(page, step);
  await page.close();
  await run.runtime.drain();
  await run.runtime.quit();
}

/** One `action` on the page, and the time the runtime needs for it. */
async function step(action) {
  await action();
  await sleep(SETTLE_MS);
}

/** What the runtime left in `work`, packed as the inputs of the case `name`. */
function keep(name, work) {
  packed(join(out, `${name}.raw.json.xz`), largestRead(join(work, "raw.jsonl")));
  packed(join(out, `${name}.session.jsonl.xz`), readFileSync(join(work, "session.jsonl.gz")));
}

/** A port nothing listens on, for the browser's DevTools. */
async function freePort() {
  const socket = createSocket().listen(0, "127.0.0.1");
  await once(socket, "listening");
  const { port } = socket.address();
  socket.close();
  return port;
}

/** The runtime, as a test run starts it but told the browser's port `cdp`, keeping what it was given in `work`. */
function startRuntime(cdp, work) {
  const child = spawn(python, ["-I", join(tree, "middleware", "runtime", "main.py"), "--cdp", String(cdp), "--report-focus"], {
    env: { ...process.env, EMU_DOWNLOADS: layout, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1", AE_RAW: join(work, "raw.jsonl"), AE_RECORD: join(work, "session.jsonl.gz") },
    stdio: ["pipe", "pipe", "inherit"],
  });
  return { child, ...spokenTo(child) };
}

/** The runtime's protocol, over the pipes of `child`. */
function spokenTo(child) {
  const waiting = new Map();
  createInterface({ input: child.stdout }).on("line", (line) => waiting.get(JSON.parse(line).type)?.());
  const heard = (type) => new Promise((done, failed) => { waiting.set(type, done); child.once("exit", (code) => failed(new Error(`the runtime ended (${code}) before "${type}"`))); });
  const tell = (message) => child.stdin.write(`${JSON.stringify(message)}\n`);
  const answered = (message, type) => { const reply = heard(type); tell(message); return reply; };
  return { ready: heard("ready"), drain: () => answered({ cmd: "drain", id: 1 }, "drained"), quit: async () => { const ended = once(child, "exit"); tell({ cmd: "quit" }); await ended; } };
}

function packed(file, data) {
  const ran = spawnSync(python, ["-I", "-c", PACK, file], { input: data });
  if (ran.status !== 0) throw new Error(`could not pack ${file}: ${ran.stderr}`);
}

/** The raw answers of the largest tree read of the first page in `file`: what the conversion is measured over. */
function largestRead(file) {
  let largest = "";
  for (const read of readFileSync(file, "utf8").split("\n")) {
    if (read.length > largest.length && !read.includes("Second page")) largest = read;
  }
  return largest;
}
