import { setImmediate } from "node:timers/promises";

import type { RuntimeRecord } from "../runtime.types.ts";
import { bounded } from "./deadline.ts";
import { Drains, unanswered } from "./drains.ts";
import { ForesayError } from "./errors.ts";
import { draftOf } from "./events.ts";
import type { DrainOptions, DrainResult, EndReason, EventKind, EventListener, EventsOptions, IncompleteReason, NavigateOptions, Ownership, Readiness, Session, SessionEvent, SessionPage, StopListening } from "./session.types.ts";
import type { SessionParts } from "./session-parts.types.ts";
import type { Listener } from "./stream.types.ts";

/** How long the engine has for what it still holds when its browser has closed. */
const LAST_DRAIN_MS = 5000;

/**
 * One engine and one browser it observes. It ends at `close`, and of itself when the engine dies (its state is lost with it, so none is started in its place) or
 * when a browser that it owns closes.
 */
export class LiveSession implements Session {
  readonly id: string;
  readonly owns: Readonly<Ownership>;
  readonly ready: Readiness;
  private readonly parts: SessionParts;
  private readonly drains = new Drains();
  private draining: Promise<DrainResult> | null = null;
  private closing: Promise<void> | null = null;
  private reason: EndReason | null = null;
  /** Why the browser, or the page that is watched, is gone, once it is. */
  private goneReason: EndReason | null = null;
  /** Aborted as the session ends: what waits on the browser is not waited for any longer. */
  private readonly ending = new AbortController();

  constructor(parts: SessionParts) {
    this.id = parts.id;
    this.owns = parts.browser.owns;
    this.ready = parts.ready;
    this.parts = parts;
  }

  /** From here on, an engine or a browser that ends ends the session. Called once the start is through: until then the start answers for them. */
  watch(): void {
    void this.watchEngine();
    void this.watchBrowser();
  }

  private async watchEngine(): Promise<void> {
    const why = await this.parts.engine.exited;
    if (this.closing) return;
    this.parts.stream.emit({ kind: "error", where: "engine", message: why });
    this.parts.stream.emit({ kind: "gap", reason: "engine-exited", detail: why });
    await this.end("engine-exited");
  }

  /** A browser the person closes takes no command any more, but the engine is there: one drain, so that the flags of what it heard are told. */
  private async watchBrowser(): Promise<void> {
    await this.parts.browser.exited;
    if (this.closing) return;
    const reason = this.parts.browser.endReason?.() ?? "browser-closed";
    this.goneReason = reason;
    const { incomplete } = await this.drain({ timeoutMs: LAST_DRAIN_MS });
    await this.end(reason, incomplete);
  }

  async navigate(url: string, options: NavigateOptions = {}): Promise<void> {
    this.mustBeOpen();
    this.parts.recorder?.moved();
    await this.unlessClosed(this.parts.browser.navigate(url, options, this.ending.signal));
  }

  /** The result of `work`, which a close cuts short and then says so. */
  private async unlessClosed<T>(work: Promise<T>): Promise<T> {
    try {
      return await work;
    } catch (error) {
      this.mustBeOpen();
      throw error;
    }
  }

  pages(): SessionPage[] { return this.closing ? [] : this.parts.browser.pages(); }

  async openPage(): Promise<SessionPage> {
    this.mustBeOpen();
    this.parts.recorder?.moved();
    return await this.unlessClosed(this.parts.browser.openPage(this.ending.signal));
  }

  on<K extends EventKind>(kind: K, listener: EventListener<K>): StopListening { return this.parts.stream.on(kind, listener as Listener); }

  events(options?: EventsOptions): AsyncIterableIterator<SessionEvent> { return this.parts.stream.events(options); }

  history(): SessionEvent[] { return this.parts.stream.history(); }

  /** Tells what the engine said in `record` as an event. */
  record(record: RuntimeRecord): void {
    this.parts.stream.emit(draftOf(record, (page) => this.parts.browser.urlOf(page)));
  }

  /**
   * Everything the browser had told the engine when this was asked, the sweeps then waiting and the flags; nothing is promised of what the page does later.
   * Drains asked for together share one answer, and the time limit of the first one's `options`.
   */
  drain(options: DrainOptions = {}): Promise<DrainResult> {
    if (this.closing) return Promise.resolve(unanswered("engine-exited"));
    this.draining ??= this.sharedDrain(options.timeoutMs ?? this.parts.timeouts.drain);
    return this.draining;
  }

  private async sharedDrain(ms: number): Promise<DrainResult> {
    try {
      return this.noted(await this.drainOnce(ms));
    } finally {
      this.draining = null;
    }
  }

  /** `result`, once the recording has been told of it. */
  private noted(result: DrainResult): DrainResult {
    this.parts.recorder?.drained(result);
    return result;
  }

  /** One drain, `ms` long at most. A close while the engine drains ends the engine's wait, so what it then answers is not all of it. */
  private async drainOnce(ms: number): Promise<DrainResult> {
    const stats = await this.totals(ms);
    if (stats === "timeout") return unanswered("timeout");
    if (!stats) return unanswered("engine-exited");
    const answer = { ...this.drains.answer(stats), source: stats };
    return this.closing ? { ...answer, complete: false, incomplete: [...answer.incomplete, "engine-exited"] } : answer;
  }

  private async totals(ms: number) {
    try {
      return await bounded(this.parts.engine.drain(), { ms, code: "engine-timeout", what: "the drain was not answered" });
    } catch {
      return "timeout" as const;
    }
  }

  close(): Promise<void> { return this.end("closed"); }

  private end(reason: EndReason, incomplete?: IncompleteReason[]): Promise<void> {
    this.closing ??= this.shutDown(reason, incomplete);
    return this.closing;
  }

  /** Ends the iterators, then the engine, then the browser and its profile, then ends the recording, as `reason` says why, with what a last drain found `incomplete`. It begins after the caller holds `closing`, so a listener of the end may close too. */
  private async shutDown(reason: EndReason, incomplete: IncompleteReason[] = []): Promise<void> {
    const { engine, browser, timeouts } = this.parts;
    this.reason = reason === "closed" ? this.goneReason ?? reason : reason;
    await setImmediate();
    this.ending.abort();
    const isDetached = await this.detached();
    this.tellClosed(this.reason, incomplete);
    browser.leave?.(reason);
    if (!isDetached) await engine.stop(timeouts.close);
    await browser.close(timeouts.close);
    await this.parts.recorder?.finish();
  }

  /** The session's last event, `reason` and what is `incomplete`, and the end of its iterators. */
  private tellClosed(reason: EndReason, incomplete: IncompleteReason[]): void {
    const { stream } = this.parts;
    stream.emit({ kind: "status", status: "closed", reason, ...(incomplete.length > 0 && { incomplete }) });
    stream.endIterators();
  }

  /** Ends the engine ahead of the session's last event, where its browser asks for that; whether it did. */
  private async detached(): Promise<boolean> {
    const { engine, browser, timeouts } = this.parts;
    if (!browser.afterDetach) return false;
    await engine.stop(timeouts.close);
    browser.afterDetach(engine.failure !== null);
    return true;
  }

  private mustBeOpen(): void {
    if (this.closing) throw new ForesayError("closed", `the session is closed (${this.reason})`);
  }
}
