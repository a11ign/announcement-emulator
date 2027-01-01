import { setImmediate } from "node:timers/promises";

import type { RuntimeRecord } from "../runtime.types.ts";
import type { Hearer } from "./chromium.types.ts";
import { bounded } from "./deadline.ts";
import type { Bound } from "./deadline.types.ts";
import { Drains, unanswered } from "./drains.ts";
import { ForesayError } from "./errors.ts";
import { draftOf } from "./events.ts";
import { navigate } from "./navigation.ts";
import type { DrainOptions, DrainResult, EndReason, EventKind, EventListener, EventsOptions, IncompleteReason, NavigateOptions, Ownership, Readiness, Session, SessionEvent, SessionPage, StopListening } from "./session.types.ts";
import type { SessionParts } from "./session-parts.types.ts";
import type { Listener } from "./stream.types.ts";

const REACHED = Promise.resolve();

/** How long the engine has for what it still holds when its browser has closed. */
const LAST_DRAIN_MS = 5000;

/**
 * One engine and one browser it observes. It ends at `close`, and of itself when the engine dies (its state is lost with it, so none is started in its place) or
 * when its browser closes.
 */
export class LiveSession implements Session {
  readonly id: string;
  readonly owns: Readonly<Ownership> = Object.freeze({ browser: true, profile: true });
  /** A session is handed out once it has been through all three stages, so each is reached. */
  readonly ready: Readiness = Object.freeze({ engine: REACHED, browser: REACHED, page: REACHED });
  private readonly parts: SessionParts;
  private readonly drains = new Drains();
  private draining: Promise<DrainResult> | null = null;
  private closing: Promise<void> | null = null;
  private reason: EndReason | null = null;
  private isBrowserGone = false;
  private readonly hearers = new Set<Hearer>();
  /** Aborted as the session ends: what waits on the browser is not waited for any longer. */
  private readonly ending = new AbortController();

  constructor(parts: SessionParts) {
    this.id = parts.id;
    this.parts = parts;
    parts.chromium.hear((message) => {
      parts.pages.onEvent(message);
      for (const hear of this.hearers) hear(message);
    });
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
    await this.parts.chromium.exited;
    if (this.closing) return;
    this.isBrowserGone = true;
    const { incomplete } = await this.drain({ timeoutMs: LAST_DRAIN_MS });
    await this.end("browser-closed", incomplete);
  }

  async navigate(url: string, options: NavigateOptions = {}): Promise<void> {
    this.mustBeOpen();
    await this.unlessClosed(this.navigation(url, options));
  }

  private async navigation(url: string, { page, timeoutMs, signal }: NavigateOptions): Promise<void> {
    const { chromium, pages, timeouts } = this.parts;
    const sessionId = pages.managedSession(typeof page === "object" ? page.id : page);
    const until = AbortSignal.any([this.ending.signal, ...(signal ? [signal] : [])]);
    await navigate(chromium, { url, sessionId }, { ms: timeoutMs ?? timeouts.navigate, signal: until, events: (hearer) => this.overhear(hearer) });
  }

  private overhear(hearer: Hearer): StopListening {
    this.hearers.add(hearer);
    return () => { this.hearers.delete(hearer); };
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

  pages(): SessionPage[] { return this.closing ? [] : this.parts.pages.list(); }

  async openPage(): Promise<SessionPage> {
    this.mustBeOpen();
    const bound = { ms: this.parts.timeouts.page, code: "page-timeout", what: "the new page was not listened on", signal: this.ending.signal } as const;
    return await this.unlessClosed(this.opened(bound));
  }

  /** A new page, listened on within `bound`; one that is not is closed again. */
  private async opened(bound: Bound): Promise<SessionPage> {
    const target = await this.parts.pages.open();
    try {
      return await bounded(this.parts.pages.listed(target), bound);
    } catch (error) {
      await this.parts.pages.discard(target);
      throw error;
    }
  }

  on<K extends EventKind>(kind: K, listener: EventListener<K>): StopListening { return this.parts.stream.on(kind, listener as Listener); }

  events(options?: EventsOptions): AsyncIterableIterator<SessionEvent> { return this.parts.stream.events(options); }

  history(): SessionEvent[] { return this.parts.stream.history(); }

  /** Tells what the engine said in `record` as an event. */
  record(record: RuntimeRecord): void {
    this.parts.stream.emit(draftOf(record, (page) => this.parts.pages.urlOf(page)));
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
      return await this.drainOnce(ms);
    } finally {
      this.draining = null;
    }
  }

  /** One drain, `ms` long at most. A close while the engine drains ends the engine's wait, so what it then answers is not all of it. */
  private async drainOnce(ms: number): Promise<DrainResult> {
    const stats = await this.totals(ms);
    if (stats === "timeout") return unanswered("timeout");
    if (!stats) return unanswered("engine-exited");
    const answer = this.drains.answer(stats);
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

  /** Ends the iterators, then the engine, then the browser and its profile, as `reason` says why, with what a last drain found `incomplete`. It begins after the caller holds `closing`, so a listener of the end may close too. */
  private async shutDown(reason: EndReason, incomplete: IncompleteReason[] = []): Promise<void> {
    const { engine, chromium, stream, timeouts } = this.parts;
    this.reason = reason === "closed" && this.isBrowserGone ? "browser-closed" : reason;
    await setImmediate();
    this.ending.abort();
    stream.emit({ kind: "status", status: "closed", reason: this.reason, ...(incomplete.length > 0 && { incomplete }) });
    stream.endIterators();
    await engine.stop(timeouts.close);
    await chromium.close(timeouts.close);
  }

  private mustBeOpen(): void {
    if (this.closing) throw new ForesayError("closed", `the session is closed (${this.reason})`);
  }
}
