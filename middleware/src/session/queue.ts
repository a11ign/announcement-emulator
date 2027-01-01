import type { Dropped, Numbered, QueueOptions, Waiter } from "./queue.types.ts";

/**
 * The events an iterator has not yet given its consumer, at most `limit` of them: when it is full the oldest go, and the consumer gets one notice of them all.
 * `end` lets what is held be taken and then ends the iteration.
 */
export class BoundedQueue<T extends Numbered> implements AsyncIterableIterator<T> {
  private items: T[] = [];
  private dropped: Dropped | null = null;
  private readonly waiting: Waiter<T>[] = [];
  private ended = false;
  private readonly options: QueueOptions<T>;

  constructor(options: QueueOptions<T>) {
    this.options = options;
  }

  push(item: T): void {
    if (this.ended) return;
    const waiter = this.waiting.shift();
    if (waiter) waiter({ value: item, done: false }); else this.hold(item);
  }

  private hold(item: T): void {
    this.items.push(item);
    if (this.items.length > this.options.limit) this.drop(this.items.shift()?.seq ?? item.seq);
  }

  /** Counts the events up to `seq` that are gone, `from` being the first of them where this is the first notice of any. */
  drop(seq: number, from = seq): void {
    this.dropped ??= { count: 0, from, to: seq };
    this.dropped.count += seq - from + 1;
    this.dropped.to = seq;
  }

  next(): Promise<IteratorResult<T>> {
    const value = this.take();
    if (value) return Promise.resolve({ value, done: false });
    if (this.ended) return Promise.resolve({ value: undefined, done: true });
    return new Promise((resolve) => { this.waiting.push(resolve); });
  }

  private take(): T | undefined {
    const dropped = this.dropped;
    if (!dropped) return this.items.shift();
    this.dropped = null;
    return this.options.notice(dropped);
  }

  /** The consumer stops: nothing held is kept. */
  return(): Promise<IteratorResult<T>> {
    this.items = [];
    this.dropped = null;
    this.end();
    return Promise.resolve({ value: undefined, done: true });
  }

  end(): void {
    if (this.ended) return;
    this.ended = true;
    for (const waiter of this.waiting.splice(0)) waiter({ value: undefined, done: true });
    this.options.onEnd?.();
  }

  [Symbol.asyncIterator](): this { return this; }
}
