import { type ChildProcess, spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Readable, Writable } from "node:stream";

import { browserArgs as engineFlags } from "../launch.ts";
import { atProcessEnd } from "./at-process-end.ts";
import type { Cleanup } from "./at-process-end.types.ts";
import type { CdpMessage, CdpResult, ChromiumOptions, FlagOptions, Hearer, Pending } from "./chromium.types.ts";
import { ForesayError } from "./errors.ts";
import { endWithin, finished, killGroup } from "./process.ts";

const KEPT_STDERR = 2000;

/** How long a command to the browser may wait for its answer. */
const ANSWER_MS = 30_000;

/** What a browser that cannot make its sandbox says as it ends. */
const NO_SANDBOX = "No usable sandbox";

/** The pipe Node controls the browser over, no first-run pages or background work, and no throttling of the pages that are not in front, which the engine reads too. */
const SESSION_FLAGS = [
  "--remote-debugging-pipe",
  "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-component-update", "--disable-sync",
  "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
  "--password-store=basic", "--use-mock-keychain",
];

/** The flags a browser of a session is started with, as `options` say, beside the engine's own (`launch.ts`). */
function flags(options: FlagOptions): string[] {
  const headless = options.headless ? ["--headless", "--hide-scrollbars", "--mute-audio"] : [];
  const sandbox = options.sandbox ? [] : ["--no-sandbox"];
  return [...engineFlags(options.mark), ...SESSION_FLAGS, `--user-data-dir=${options.profile}`, ...headless, ...sandbox, "about:blank"];
}

/**
 * A Chromium that Foresay started, with a profile of its own, controlled over `--remote-debugging-pipe`: messages of JSON, each ended by a zero byte, written to
 * its descriptor 3 and read from its 4. When this process dies the pipe closes and the browser ends by itself.
 */
export class Chromium {
  readonly profile: string;
  readonly flags: string[];
  /** Why the browser ended, once it has. */
  readonly exited: Promise<string>;
  private hearer: Hearer = () => {};
  private readonly child: ChildProcess;
  private readonly pending = new Map<number, Pending>();
  private nextId = 0;
  private buffer = "";
  private stderr = "";
  private gone = false;
  private readonly forget: Cleanup;

  constructor(options: ChromiumOptions) {
    this.profile = mkdtempSync(join(tmpdir(), "foresay-profile-"));
    this.flags = flags({ ...options, profile: this.profile });
    this.child = spawned(options.executable, this.flags, this.profile);
    this.forget = atProcessEnd(() => { killGroup(this.child); removeProfile(this.profile); });
    this.listen();
    this.exited = this.closed();
  }

  private listen(): void {
    (this.child.stderr as Readable).setEncoding("utf8").on("data", (data: string) => { this.stderr = (this.stderr + data).slice(-KEPT_STDERR); });
    this.toBrowser.on("error", () => {});
    (this.child.stdio[4] as Readable).setEncoding("utf8").on("data", (data: string) => this.read(data));
    this.child.on("error", (error) => { this.stderr = error.message; });
  }

  private get toBrowser(): Writable { return this.child.stdio[3] as Writable; }

  /** Gives each event of the browser to `hearer`, in place of the one before it. */
  hear(hearer: Hearer): void {
    this.hearer = hearer;
  }

  /** Ends the browser, killing it if it has not ended within `ms`, and removes its profile. */
  async close(ms: number): Promise<void> {
    void Promise.allSettled([this.send("Browser.close")]);
    await endWithin(this.child, ms);
    await this.exited;
    this.forget();
    removeProfile(this.profile);
  }

  send(method: string, parameters: object = {}, sessionId?: string): Promise<CdpResult> {
    if (this.gone) return Promise.reject(closedError(method));
    this.nextId += 1;
    const id = this.nextId;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { method, resolve, reject, timer: this.answerTimer(id, method, reject) });
      this.toBrowser.write(`${JSON.stringify({ id, method, params: parameters, ...(sessionId && { sessionId }) })}\0`);
    });
  }

  private answerTimer(id: number, method: string, reject: Pending["reject"]): NodeJS.Timeout {
    return setTimeout(() => {
      this.pending.delete(id);
      reject(new ForesayError("browser-timeout", `the browser did not answer ${method} within ${ANSWER_MS} ms`));
    }, ANSWER_MS);
  }

  private read(data: string): void {
    const parts = (this.buffer + data).split("\0");
    this.buffer = parts.pop() ?? "";
    for (const part of parts) this.take(part);
  }

  private take(part: string): void {
    const message = messageIn(part);
    if (message) this.dispatch(message);
    else process.stderr.write(`foresay: the browser sent what is not a message: ${part.slice(0, 200)}\n`);
  }

  private dispatch(message: CdpMessage): void {
    if (message.id === undefined) this.hearer(message);
    else this.answered(message.id, message);
  }

  private answered(id: number, message: CdpMessage): void {
    const waiting = this.pending.get(id);
    if (!waiting) return;
    this.pending.delete(id);
    settle(waiting, message);
  }

  private async closed(): Promise<string> {
    const how = await finished(this.child);
    this.gone = true;
    for (const waiting of this.pending.values()) abandon(waiting);
    this.pending.clear();
    return `the browser ended (${how})`;
  }

  /** Why a browser that ended while it was started did so, `cause` being what the start saw. */
  startFailure(cause: unknown): ForesayError {
    if (this.stderr.includes(NO_SANDBOX)) {
      return new ForesayError("browser-sandbox", "the browser cannot make its sandbox on this machine. Set up the sandbox, or pass `sandbox: false` for pages you trust", { cause });
    }
    return new ForesayError("browser-failed", `the browser did not start: ${this.stderr.trim() || String(cause)}`, { cause });
  }
}

function spawned(executable: string, flagsGiven: string[], profile: string): ChildProcess {
  try {
    return spawn(executable, flagsGiven, { stdio: ["ignore", "ignore", "pipe", "pipe", "pipe"], detached: true });
  } catch (error) {
    removeProfile(profile);
    throw new ForesayError("browser-failed", `the browser could not be started: ${String(error)}`, { cause: error });
  }
}

function removeProfile(profile: string): void {
  rmSync(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 });
}

function messageIn(part: string): CdpMessage | null {
  try {
    const value: unknown = JSON.parse(part);
    return value && typeof value === "object" ? value : null;
  } catch {
    return null;
  }
}

function settle(waiting: Pending, message: CdpMessage): void {
  clearTimeout(waiting.timer);
  if (message.error) waiting.reject(new ForesayError("browser-failed", `${waiting.method}: ${message.error.message}`));
  else waiting.resolve(message.result ?? {});
}

function abandon(waiting: Pending): void {
  clearTimeout(waiting.timer);
  waiting.reject(closedError(waiting.method));
}

function closedError(method: string): ForesayError {
  return new ForesayError("browser-closed", `the browser has ended, so ${method} cannot be asked`);
}
