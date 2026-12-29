import { spawn, type ChildProcess } from "node:child_process";
import { mkdirSync, openSync } from "node:fs";
import { createInterface } from "node:readline";
import { dirname } from "node:path";
import { layout } from "./bundle.ts";
import type { Heard } from "./silence.ts";

/** One thing the runtime predicted or noticed. `kind` is speech, observe, dialogs, sweep, sweep-skipped, flag, lost, error or verify; `t` is the page's clock in ms, as Playwright's is. */
export interface RuntimeRecord { kind: string; t: number; [field: string]: unknown }
export interface DrainStats { snapshots: number; speechMs: number; sweepMs: number[]; keys: number; skippedSweeps: number; lostSnapshots: number; lostEvents: number; failedSweeps?: number; /** What each page told the runtime (predictor/page_events.py `hear`); a runtime bundle of before gives none. */ heard?: Heard[] }

/** The counts of a runtime that answered no drain. */
const nothingDrained = (): DrainStats => ({ snapshots: 0, speechMs: 0, sweepMs: [], keys: 0, skippedSweeps: 0, lostSnapshots: 0, lostEvents: 0 });

/** How one runtime finds its worker's browser: the mark it is launched with, and the folder Playwright makes its profile in (own_browser.py). */
export interface OwnBrowser { mark: string; profiles: string }

/**
 * The runtime, as a separate process (ADR 0047, Decision 3): this file starts it with the bundle's own Python and reads the JSON lines it writes. It imports nothing from it.
 * One runtime serves one Playwright worker, because NVDA's state is one per process.
 */
export class Runtime {
  readonly records: RuntimeRecord[] = [];
  bootMs = 0;
  private readonly child: ChildProcess;
  private readonly waiting = new Map<number, (stats: DrainStats) => void>();
  private nextId = 0;
  readonly ready: Promise<number>;
  /** Why the runtime is not running, if it is not: the middleware must never fail a test run for the sake of a prediction. */
  failure: string | null = null;

  constructor(bundle: string, browser: OwnBrowser, options: { sweeps?: boolean; log?: string; verify?: boolean; followNvdaFocus?: boolean; scrollAsNvda?: boolean } = {}) {
    const files = layout(bundle);
    if (options.log) mkdirSync(dirname(options.log), { recursive: true });
    const stderr = options.log ? openSync(options.log, "w") : "ignore";
    this.child = spawn(files.python, ["-I", files.runtime, "--browser-mark", browser.mark, "--profiles", browser.profiles, ...(options.sweeps === false ? ["--no-sweeps"] : []), ...(options.verify ? ["--verify"] : []), ...(options.followNvdaFocus ? ["--follow-nvda-focus"] : []), ...(options.scrollAsNvda ? ["--scroll-as-nvda"] : []), ...(process.env.ANNOUNCEMENT_EMULATOR_REPORT_FOCUS ? ["--report-focus"] : [])], {
      env: { ...process.env, EMU_DOWNLOADS: bundle, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" },
      stdio: ["pipe", "pipe", stderr],
    });
    let onReady: (ms: number) => void = () => {};
    this.ready = new Promise((resolve, reject) => { onReady = resolve; this.child.once("error", reject); this.child.once("exit", (code) => reject(new Error(`the runtime exited ${code} before it was ready`))); });
    this.ready.catch((error: Error) => { this.failure = error.message; });
    this.child.once("close", (code, signal) => this.onClose(signal ?? code));
    this.child.stdin!.on("error", () => {});      // a runtime that has just died: `onClose` answers for it
    createInterface({ input: this.child.stdout! }).on("line", (line) => this.onLine(line, onReady));
  }

  private onLine(line: string, onReady: (ms: number) => void): void {
    let message: { type: string; [k: string]: unknown };
    try { message = JSON.parse(line); } catch { return; }
    if (message.type === "ready") { this.bootMs = message.bootMs as number; onReady(this.bootMs); }
    else if (message.type === "record") this.records.push(message.rec as RuntimeRecord);
    else if (message.type === "drained") { this.waiting.get(message.id as number)?.(message.stats as DrainStats); this.waiting.delete(message.id as number); }
  }

  /** A runtime that goes before it was told to quit, or with a drain unanswered, has lost what it had not written, and cannot count it: the run says why, and does not wait for it. */
  private onClose(how: number | NodeJS.Signals | null): void {
    if (how === 0 && !this.waiting.size) return;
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

