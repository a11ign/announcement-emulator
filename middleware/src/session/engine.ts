import { type ChildProcessWithoutNullStreams, spawn } from "node:child_process";
import { createInterface } from "node:readline";

import { printable } from "../printable/printable.ts";
import { engineCommand } from "../runtime.ts";
import type { DrainStats, Message, RuntimeRecord } from "../runtime.types.ts";
import type { Answer, Engine, EngineOptions, Greeting } from "./engine.types.ts";
import { ForesayError } from "./errors.ts";
import { endWithin, finished } from "./process.ts";

/** The version of what the engine takes on stdin and gives on stdout that this package drives (runtime/main.py `PROTOCOL`). */
const PROTOCOL = 1;

/** How much of the engine's stderr is kept, to say why it ended. */
const KEPT_STDERR = 2000;

const REINSTALL = "Install the runtime this package pins: npx foresay install";

/**
 * The engine of one session, as `options` say: the runtime as a process of its own (`runtime.ts` `engineCommand`), in a process group of its own so that a Ctrl+C in
 * a terminal does not end it before a drain. The end of its stdin still ends it when this process dies.
 */
export function startEngine(options: EngineOptions): Engine {
  return new EngineProcess(options);
}

class EngineProcess implements Engine {
  readonly ready: Promise<void>;
  readonly exited: Promise<string>;
  private readonly child: ChildProcessWithoutNullStreams;
  private readonly options: EngineOptions;
  private readonly waiting = new Map<number, Answer>();
  private nextId = 0;
  private stderr = "";
  private greet: Greeting = () => {};

  constructor(options: EngineOptions) {
    this.options = options;
    const { file, args, env } = engineCommand(options.bundle, [...options.browserArgs, "--tell-pages"], { sweeps: options.sweeps });
    this.child = spawn(file, args, { env, stdio: "pipe", detached: true });
    this.ready = new Promise((resolve, reject) => { this.greet = (error) => (error ? reject(error) : resolve()); });
    void Promise.allSettled([this.ready]);
    this.listen();
    this.exited = this.closed();
  }

  private listen(): void {
    this.child.stdin.on("error", () => {});
    createInterface({ input: this.child.stderr }).on("line", (line) => this.diagnostic(line));
    createInterface({ input: this.child.stdout }).on("line", (line) => this.onLine(line));
    this.child.on("error", (error) => { this.stderr = error.message; });
  }

  /** The runtime's own notices are passed on to stderr; each `line`, NVDA's prints among them, is kept to say why it ended. */
  private diagnostic(line: string): void {
    if (line.startsWith("foresay:")) process.stderr.write(`${printable(line)}\n`);
    this.stderr = `${this.stderr}\n${line}`.slice(-KEPT_STDERR);
  }

  private async closed(): Promise<string> {
    const why = `the engine ended (${await finished(this.child)})`;
    this.greet(new ForesayError("engine-failed", `${why} before it was ready: ${this.stderr.trim()}`));
    for (const answer of this.waiting.values()) answer(null);
    this.waiting.clear();
    return why;
  }

  private onLine(line: string): void {
    const message = read(line);
    if (!message) this.complain(`a line that is not a message: ${line.slice(0, 200)}`);
    else if (!this.take(message)) this.complain(`a message of a wrong shape: ${line.slice(0, 200)}`);
  }

  /** Acts on `message`; false for one of no shape the protocol has. */
  private take(message: Message): boolean {
    if (message.type === "ready") this.greeted(message);
    else if (message.type === "record" && isRecord(message.rec)) this.options.onRecord(message.rec);
    else if (message.type === "page" && typeof message.page === "number") this.page(message.page, message);
    else if (message.type === "drained" && typeof message.id === "number") this.drained(message.id, message.stats as DrainStats);
    else return false;
    return true;
  }

  private page(number: number, { target, closed }: Message): void {
    if (closed) this.options.onPageClosed?.(number);
    else this.options.onPage(String(target), number);
  }

  private complain(message: string): void {
    this.options.onRecord({ kind: "error", t: Date.now(), where: "protocol", message: `the engine sent ${message}` });
  }

  private greeted(message: Message): void {
    if (message.protocol === PROTOCOL) this.booted();
    else this.greet(new ForesayError("engine-protocol", `the engine speaks protocol ${String(message.protocol ?? "0")} and this package needs ${PROTOCOL}. ${REINSTALL}`));
  }

  private booted(): void {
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
