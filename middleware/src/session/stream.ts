import { EVENT_SCHEMA_VERSION } from "./events.ts";
import { BoundedQueue } from "./queue.ts";
import type { Dropped } from "./queue.types.ts";
import type { Draft, EventBase, EventKind, EventsOptions, Limits, SessionEvent } from "./session.types.ts";
import type { Listener, Unsubscribe } from "./stream.types.ts";

/** The events of one session: each is numbered and dated here, kept in a bounded history, and handed to the listeners and the iterators. */
export class EventStream {
  private browser: string | null = null;
  private seq = 0;
  /** The latest time of any event that came with one. */
  private latest = 0;
  private closed = false;
  private readonly kept: SessionEvent[] = [];
  private readonly listeners = new Map<EventKind, Set<Listener>>();
  private readonly queues = new Set<BoundedQueue<SessionEvent>>();
  private readonly session: string;
  private readonly limits: Limits;

  constructor(session: string, limits: Limits) {
    this.session = session;
    this.limits = limits;
  }

  /** The browser's build, `build`, which each event from now on names. */
  browserIs(build: string | null): void {
    this.browser = build;
  }

  emit(draft: Draft): SessionEvent {
    const event = this.made(draft);
    this.kept.push(event);
    if (this.kept.length > this.limits.history) this.kept.shift();
    this.hand(event);
    return event;
  }

  private made(draft: Draft): SessionEvent {
    const { t: own, clock = "engine", page = null, prediction = "none", ...rest } = draft;
    const lateness = this.note(own);
    return { ...this.base(this.next()), t: own ?? Date.now(), clock, page, prediction, ...lateness, ...rest } as SessionEvent;
  }

  private next(): number {
    this.seq += 1;
    return this.seq;
  }

  /** Notes `time`, an event's own, and says where it is before one already told. The session's own events come with none and are dated as they are made. */
  private note(time: number | undefined): Pick<EventBase, "late"> {
    if (time === undefined) return {};
    const isBehind = time < this.latest;
    this.latest = Math.max(this.latest, time);
    return isBehind ? { late: true } : {};
  }

  private base(seq: number): Pick<EventBase, "v" | "session" | "seq" | "browser"> {
    return { v: EVENT_SCHEMA_VERSION, session: this.session, seq, browser: this.browser };
  }

  private hand(event: SessionEvent): void {
    const listeners = this.listeners.get(event.kind);
    if (listeners) void call([...listeners], event);
    for (const queue of this.queues) queue.push(event);
  }

  on(kind: EventKind, listener: Listener): Unsubscribe {
    const held = this.listeners.get(kind) ?? new Set<Listener>();
    this.listeners.set(kind, held);
    const own: Listener = (event) => listener(event);
    held.add(own);
    return () => { held.delete(own); };
  }

  /** The events from now on, as `options` say. Subscribed at once, and not at the first `next`: nothing that comes in between is missed. */
  events(options: EventsOptions = {}): AsyncIterableIterator<SessionEvent> {
    const queue = this.subscribe(options.signal);
    if (options.since !== undefined) this.replay(queue, options.since);
    if (this.closed) queue.end();
    if (options.signal?.aborted) void queue.return();
    return queue;
  }

  private subscribe(signal: AbortSignal | undefined): BoundedQueue<SessionEvent> {
    const abort = () => { void queue.return(); };
    const onEnd = () => {
      this.queues.delete(queue);
      signal?.removeEventListener("abort", abort);
    };
    const queue = new BoundedQueue<SessionEvent>({ limit: this.limits.queue, notice: (dropped) => this.droppedNotice(dropped), onEnd });
    this.queues.add(queue);
    signal?.addEventListener("abort", abort, { once: true });
    return queue;
  }

  history(): SessionEvent[] { return [...this.kept]; }

  /** Ends every iterator, once it has given what it holds. Listeners still hear what comes after. */
  endIterators(): void {
    this.closed = true;
    for (const queue of this.queues) queue.end();
  }

  /** How many iterators and listeners are subscribed. */
  get subscribers(): number {
    let listening = 0;
    for (const held of this.listeners.values()) listening += held.size;
    return this.queues.size + listening;
  }

  private replay(queue: BoundedQueue<SessionEvent>, since: number): void {
    const oldest = this.kept[0]?.seq ?? this.seq + 1;
    if (since + 1 < oldest) queue.drop(oldest - 1, since + 1);
    const missed = this.kept.filter((kept) => kept.seq > since);
    for (const event of missed) queue.push(event);
  }

  /** The event that stands where the `dropped` ones were, with the `seq` of the last of them. It is this consumer's alone. */
  private droppedNotice(dropped: Dropped): SessionEvent {
    return { ...this.base(dropped.to), t: Date.now(), clock: "engine", page: null, prediction: "none", kind: "gap", reason: "dropped", ...dropped };
  }
}

/** Calls each of `listeners` with `event`, at once. One that throws is its caller's fault, and is said on stderr: it ends neither the session nor the others. */
async function call(listeners: Listener[], event: SessionEvent): Promise<void> {
  const outcomes = await Promise.allSettled(listeners.map(async (listener) => { listener(event); }));
  for (const outcome of outcomes) if (outcome.status === "rejected") console.error("foresay: a listener threw", outcome.reason);
}
