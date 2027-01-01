/** What a consumer lost to a full queue: how many events, and the range of their `seq`. */
export interface Dropped { count: number; from: number; to: number; }

/** What the queue makes of what it dropped, which is handed to the consumer where the dropped items were. */
export type Notice<T> = (dropped: Dropped) => T;

export type Waiter<T> = (result: IteratorResult<T>) => void;

export interface Numbered { seq: number; }

export type Ended = () => void;

export interface QueueOptions<T> {
  /** How many items are held for the consumer. */
  limit: number;
  notice: Notice<T>;
  onEnd?: Ended;
}
