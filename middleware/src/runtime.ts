import { type ChildProcess, spawn } from "node:child_process";
import { mkdirSync, openSync } from "node:fs";
import { dirname } from "node:path";
import { createInterface } from "node:readline";

import { layout } from "./bundle.ts";
import type { DrainStats, EngineCommand, Message, OnReady, OwnBrowser, RuntimeOptions, RuntimeRecord, Waiting } from "./runtime.types.ts";

/** The counts of a runtime that answered no drain. */
const nothingDrained = (): DrainStats => ({ snapshots: 0, speechMs: 0, sweepMs: [], keys: 0, skippedSweeps: 0, lostSnapshots: 0, lostEvents: 0 });

/** How the runtime of `bundle` is started for the browser that `browser` tells of, with the switches `options` ask for: its Python, its arguments and its environment. */
export function engineCommand(bundle: string, browser: string[], options: RuntimeOptions = {}): EngineCommand {
  const files = layout(bundle);
  return {
    file: files.python,
    args: ["-I", files.runtime, ...browser, ...(options.sweeps === false ? ["--no-sweeps"] : []), ...(options.verify ? ["--verify"] : []), ...(options.followNvdaFocus ? ["--follow-nvda-focus"] : []), ...(options.scrollAsNvda ? ["--scroll-as-nvda"] : []), ...(process.env.ANNOUNCEMENT_EMULATOR_REPORT_FOCUS ? ["--report-focus"] : [])],
    env: { ...process.env, EMU_DOWNLOADS: bundle, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" },
  };
}

/**
 * The runtime, as a separate process (ADR 0047, Decision 3): this file starts it with the bundle's own Python and reads the JSON lines it writes. It imports nothing from it.
 * One runtime serves one Playwright worker, because NVDA's state is one per process.
 */
export class Runtime {
  readonly records: RuntimeRecord[] = [];
  bootMs = 0;
  private readonly child: ChildProcess;
  private readonly waiting = new Map<number, Waiting>();
  private nextId = 0;
  readonly ready: Promise<number>;
  /** Why the runtime is not running, if it is not: the middleware must never fail a test run for the sake of a prediction. */
  failure: string | null = null;

  constructor(bundle: string, browser: OwnBrowser, options: RuntimeOptions = {}) {
    if (options.log) mkdirSync(dirname(options.log), { recursive: true });
    const stderr = options.log ? openSync(options.log, "w") : "ignore";
    const { file, args, env } = engineCommand(bundle, ["--browser-mark", browser.mark, "--profiles", browser.profiles], options);
    this.child = spawn(file, args, { env, stdio: ["pipe", "pipe", stderr] });
    let onReady: OnReady = () => {};
    this.ready = new Promise((resolve, reject) => { onReady = resolve; this.child.once("error", reject); this.child.once("exit", (code) => reject(new Error(`the runtime exited ${code} before it was ready`))); });
    this.ready.catch((error: Error) => { this.failure = error.message; });
    this.child.once("close", (code, signal) => this.onClose(signal ?? code));
    this.child.stdin!.on("error", () => {});      // a runtime that has just died: `onClose` answers for it
    createInterface({ input: this.child.stdout! }).on("line", (line) => this.onLine(line, onReady));
  }

  private onLine(line: string, onReady: OnReady): void {
    let message: Message;
    try { message = JSON.parse(line); } catch { return; }
    if (message.type === "ready") { this.bootMs = message.bootMs as number; onReady(this.bootMs); }
    else if (message.type === "record") this.records.push(message.rec as RuntimeRecord);
    else if (message.type === "drained") { this.waiting.get(message.id as number)?.(message.stats as DrainStats); this.waiting.delete(message.id as number); }
  }

  /** A runtime that goes before it was told to quit, or with a drain unanswered, has lost what it had not written, and cannot count it: the run says why, and does not wait for it. */
  private onClose(how: number | NodeJS.Signals | null): void {
    if (how === 0 && this.waiting.size === 0) return;
    this.failure ??= `the runtime exited ${how}`;
    for (const resolve of this.waiting.values()) resolve(nothingDrained());
    this.waiting.clear();
  }

  private get exited(): boolean { return this.child.exitCode !== null || this.child.signalCode !== null; }

  /** Ask the runtime to finish what the browser has told it, run the sweeps that wait and derive the flags; resolves with its counts. */
  drain(): Promise<DrainStats> {
    if (this.failure || this.exited) return Promise.resolve(nothingDrained());
    const id = (this.nextId += 1);
    return new Promise((resolve) => { this.waiting.set(id, resolve); this.child.stdin!.write(`${JSON.stringify({ cmd: "drain", id })}\n`); });
  }

  async stop(): Promise<void> {
    if (this.exited) return;
    this.child.stdin!.write(`${JSON.stringify({ cmd: "quit" })}\n`);
    await new Promise<void>((resolve) => { const t = setTimeout(() => { this.child.kill("SIGKILL"); resolve(); }, 3000); this.child.once("exit", () => { clearTimeout(t); resolve(); }); });
  }
}
