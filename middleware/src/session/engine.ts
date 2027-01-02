import { type ChildProcessByStdio, spawn } from "node:child_process";
import { closeSync, mkdirSync, openSync, writeSync } from "node:fs";
import { dirname } from "node:path";
import { createInterface } from "node:readline";
import type { Readable, Writable } from "node:stream";

import { printable } from "../printable/printable.ts";
import { runtimeCommand } from "../runtime.ts";
import type { DrainStats, Message, RuntimeRecord } from "../runtime.types.ts";
import type { Answer, Engine, EngineOptions, Greeting, ScopeNews } from "./engine.types.ts";
import { ForesayError } from "./errors.ts";
import { endWithin, finished } from "./process.ts";

/** The version of what the engine takes on stdin and gives on stdout that this package drives (runtime/main.py `PROTOCOL`). */
const PROTOCOL = 1;

/** How much of the engine's stderr is kept, to say why it ended. */
const KEPT_STDERR = 2000;

const REINSTALL = "Install the runtime this package pins: npx foresay install";

/**
 * The engine of one session, as `options` say: the runtime as a process of its own (`runtime.ts` `runtimeCommand`), in a process group of its own so that a Ctrl+C in
 * a terminal does not end it before a drain. The end of its stdin still ends it when this process dies.
 */
export function startEngine(options: EngineOptions): Engine {
  return new EngineProcess(options);
}

class EngineProcess implements Engine {
  readonly ready: Promise<void>;
  readonly exited: Promise<string>;
  private booting = 0;
  private why: string | null = null;
  private readonly child: ChildProcessByStdio<Writable, Readable, Readable | null>;
  /** The file its stderr goes to, where the options name one. */
  private readonly log: number | null;
  private spawnError: Error | null = null;
  private isGreeted = false;
  /** It greeted in a way this package does not drive: what it says after is not taken. */
  private isRefused = false;
  private readonly options: EngineOptions;
  private readonly waiting = new Map<number, Answer>();
  private nextId = 0;
  private stderr = "";
  private greet: Greeting = () => {};

  constructor(options: EngineOptions) {
    this.options = options;
    const mask = options.recording ? ["--mask-typed"] : [];
    const { file, args, env: inherited } = runtimeCommand(options.bundle, [...options.browserArgs, "--tell-pages", ...mask], options);
    const environment = options.recording ? recordingEnvironment(inherited, options.recording.input) : inherited;
    this.log = options.log ? openLog(options.log) : null;
    this.child = spawn(file, args, { env: environment, stdio: ["pipe", "pipe", this.log ?? "pipe"], detached: true }) as ChildProcessByStdio<Writable, Readable, Readable | null>;
    this.ready = new Promise((resolve, reject) => { this.greet = (error) => (error ? reject(error) : resolve()); });
    void Promise.allSettled([this.ready]);
    this.listen();
    this.exited = this.closed();
  }

  get bootMs(): number { return this.booting; }

  get failure(): string | null { return this.why; }

  private listen(): void {
    this.child.stdin.on("error", () => {});
    if (this.child.stderr) createInterface({ input: this.child.stderr }).on("line", (line) => this.diagnostic(line));
    createInterface({ input: this.child.stdout }).on("line", (line) => this.onLine(line));
    this.child.on("error", (error) => { this.spawnError = error; this.stderr = error.message; });
  }

  /** The runtime's own notices are passed on to stderr; each `line`, NVDA's prints among them, is kept to say why it ended. */
  private diagnostic(line: string): void {
    if (line.startsWith("foresay:")) process.stderr.write(`${printable(line)}\n`);
    this.stderr = `${this.stderr}\n${line}`.slice(-KEPT_STDERR);
  }

  private async closed(): Promise<string> {
    const how = await finished(this.child);
    const why = `the engine ended (${how})`;
    this.why ??= this.failureAt(how);
    if (this.log !== null) closeSync(this.log);
    this.greet(new ForesayError("engine-failed", `${why} before it was ready: ${this.stderr.trim()}`));
    for (const answer of this.waiting.values()) answer(null);
    this.waiting.clear();
    return why;
  }

  /** What its end, `how`, means: one that goes with a drain unanswered has lost what it had not written. */
  private failureAt(how: string): string | null {
    if (this.spawnError) return this.spawnError.message;
    if (!this.isGreeted) return `the runtime exited ${how} before it was ready`;
    return how === "0" && this.waiting.size === 0 ? null : `the runtime exited ${how}`;
  }

  private onLine(line: string): void {
    if (this.isRefused) return;
    const message = read(line);
    if (!message) this.complain(`a line that is not a message: ${line.slice(0, 200)}`);
    else if (!this.take(message)) this.complain(`a message of a wrong shape: ${line.slice(0, 200)}`);
  }

  /** Acts on `message`; false for one of no shape the protocol has. */
  private take(message: Message): boolean {
    if (message.type === "ready") this.greeted(message);
    else if (message.type === "record" && isRecord(message.rec)) this.options.onRecord(message.rec);
    else if (message.type === "page" && typeof message.page === "number") this.page(message.page, message);
    else if (message.type === "scope" && typeof message.state === "string") this.options.onScope?.(message as unknown as ScopeNews);
    else if (message.type === "drained" && typeof message.id === "number") this.drained(message.id, message.stats as DrainStats);
    else return false;
    return true;
  }

  private page(number: number, { target, closed }: Message): void {
    if (closed) this.options.onPageClosed?.(number);
    else this.options.onPage(String(target), number);
  }

  /** Says that the engine sent `message`: in its log where it has one, which is no part of what it predicted, and else as a record. */
  private complain(message: string): void {
    const said = `the engine sent ${message}`;
    if (this.log === null) this.options.onRecord({ kind: "error", t: Date.now(), where: "protocol", message: said });
    else noteIn(this.log, said);
  }

  private greeted(message: Message): void {
    if (message.protocol === PROTOCOL) this.booted(message);
    else this.refuse(`the engine speaks protocol ${String(message.protocol ?? "0")} and this package needs ${PROTOCOL}. ${REINSTALL}`);
  }

  private refuse(why: string): void {
    this.isRefused = true;
    this.why = why;
    this.greet(new ForesayError("engine-protocol", why));
  }

  private booted({ bootMs }: Message): void {
    this.isGreeted = true;
    this.booting = typeof bootMs === "number" ? bootMs : 0;
    this.options.onReady?.();
    this.greet(null);
  }

  private drained(id: number, stats: DrainStats): void {
    this.waiting.get(id)?.(stats);
    this.waiting.delete(id);
  }

  drain(): Promise<DrainStats | null> {
    if (this.child.exitCode !== null || this.child.signalCode !== null) return Promise.resolve(null);
    this.nextId += 1;
    const id = this.nextId;
    return new Promise((resolve) => {
      this.waiting.set(id, resolve);
      this.child.stdin.write(`${JSON.stringify({ cmd: "drain", id })}\n`);
    });
  }

  async stop(ms: number): Promise<void> {
    this.child.stdin.end(`${JSON.stringify({ cmd: "quit" })}\n`);
    await endWithin(this.child, ms);
    await this.exited;
  }
}

/** `inherited` for a session that is recorded: the engine keeps what it is told in `input`, and nowhere a variable of the caller's names. */
function recordingEnvironment(inherited: NodeJS.ProcessEnv, input: string | null): NodeJS.ProcessEnv {
  const rest = Object.entries(inherited).filter(([name]) => name !== "AE_RECORD" && name !== "AE_RECORD_META");
  return { ...Object.fromEntries(rest), ...(input && { AE_RECORD: input }) };
}

/** The file at `path`, emptied and open to be written, its folder made where it is not there. */
function openLog(path: string): number {
  mkdirSync(dirname(path), { recursive: true });
  return openSync(path, "w");
}

/** Writes `said` in the log `log`. A log that cannot be written (a full disk, say) loses the line and fails nothing. */
function noteIn(log: number, said: string): void {
  try {
    writeSync(log, `foresay: ${said}\n`);
  } catch {
    // Nowhere to say it: the run is not failed for a line of its log.
  }
}

function read(line: string): Message | null {
  try {
    return asMessage(JSON.parse(line));
  } catch {
    return null;
  }
}

function asMessage(value: unknown): Message | null {
  return value && typeof value === "object" && typeof (value as Message).type === "string" ? value as Message : null;
}

function isRecord(value: unknown): value is RuntimeRecord {
  return !!value && typeof value === "object" && typeof (value as RuntimeRecord).kind === "string";
}
