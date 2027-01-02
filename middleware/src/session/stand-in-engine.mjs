#!/usr/bin/env node
/**
 * The runtime's side of the protocol, as far as a session uses it. What it says comes from `behaviour.json` in the bundle: `afterReady` and `onDrain` are lines
 * written as they are but for `$MARK`, which is the mark the engine was started with, and `drains` the totals of each drain in turn.
 */
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline";

const bundle = dirname(dirname(dirname(process.argv[1])));
const behaviour = JSON.parse(readFileSync(join(bundle, "behaviour.json"), "utf8"));
const state = { drains: 0 };
const PAGES = ["T1", "T2", "T3"];

const write = (line) => process.stdout.write(`${typeof line === "string" ? line : JSON.stringify(line)}\n`);
const writeAllTo = (stream, lines = []) => { for (const line of lines) stream.write(`${line}\n`); };
const mark = process.argv[process.argv.indexOf("--browser-mark") + 1];
const marked = (line) => (typeof line === "string" ? line.replaceAll("$MARK", () => mark) : line);
const writeAll = (lines = []) => { for (const line of lines) write(marked(line)); };
/** Writes `messages` in one write, so that they are read together, as the engine's can be. */
const writeTogether = (messages) => { write(messages.map((message) => JSON.stringify(message)).join("\n")); };

function greet() {
  const { protocol = 1 } = behaviour;
  const ready = { type: "ready", bootMs: 1, ...(protocol !== 0 && { protocol }) };
  const reached = { type: "record", rec: { kind: "start", what: "devtools", t: Date.now(), browser: "Chrome/161.0.1.2" } };
  writeTogether(behaviour.neverReaches ? [ready] : [ready, reached]);
  if (!behaviour.neverListens) writeAll(PAGES.slice(0, behaviour.pages).map((target, page) => ({ type: "page", target, page })));
  writeAll(behaviour.afterReady);
  if (behaviour.exitsAfterReady) process.exit(5);
}

function obey(line) {
  const { cmd, id } = JSON.parse(line);
  if (cmd !== "quit") setTimeout(() => drain(id), behaviour.drainDelayMs ?? 0);
  else if (!behaviour.ignoresQuit) {
    writeAll(behaviour.onQuit);
    process.exit(0);
  }
}

function drain(id) {
  writeAll(behaviour.onDrain?.[state.drains]);
  if (behaviour.diesOnDrain) process.exit(4);
  const stats = { snapshots: 0, keys: 0, lostSnapshots: 0, lostEvents: 0, skippedSweeps: 0, ...behaviour.drains?.[state.drains] };
  state.drains += 1;
  if (!behaviour.neverDrains) write({ type: "drained", id, stats });
}

const { AE_RECORD: kept, AE_RECORD_META: meta } = process.env;
writeFileSync(join(bundle, "engine.json"), JSON.stringify({ pid: process.pid, args: process.argv.slice(2), kept, meta }));
if (kept && behaviour.input) writeFileSync(kept, behaviour.input.map((row) => `${typeof row === "string" ? row : JSON.stringify(row)}\n`).join(""));
if (behaviour.dies) {
  process.stderr.write(behaviour.dies);
  process.exit(3);
}
writeAllTo(process.stderr, behaviour.diagnostics);
if (!behaviour.isSilent) greet();
const stayOn = () => setInterval(() => {}, 60_000);
if (behaviour.ignoresQuit) stayOn();
createInterface({ input: process.stdin }).on("line", obey).on("close", () => { if (!behaviour.ignoresQuit) process.exit(0); });
