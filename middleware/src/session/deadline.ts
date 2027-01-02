import { once } from "node:events";

import type { Bound } from "./deadline.types.ts";
import { ForesayError } from "./errors.ts";

/** The result of `work`, or a `ForesayError` once the time of `bound` has gone or its signal is aborted. The timer does not outlive the wait. */
export async function bounded<T>(work: Promise<T>, bound: Bound): Promise<T> {
  const over = new AbortController();
  try {
    return await Promise.race([work, expiry(bound, over.signal)]);
  } finally {
    over.abort();
  }
}

/** With a time of `Infinity` no timer is set, as `setTimeout` fires at once for a delay it cannot hold. Rejects when the time of `bound` has gone, when its signal is aborted, or when the wait is `over`, which its caller no longer hears. */
async function expiry(bound: Bound, over: AbortSignal): Promise<never> {
  const { ms, code, what, signal } = bound;
  const late = new AbortController();
  const timer = ms === Infinity ? undefined : setTimeout(() => late.abort(), ms);
  const ends = AbortSignal.any([late.signal, over, ...(signal ? [signal] : [])]);
  if (!ends.aborted) await once(ends, "abort");
  clearTimeout(timer);
  if (signal?.aborted) throw cancelled(signal);
  throw new ForesayError(code, `${what} within ${ms} ms`);
}

export const cancelled = (signal: AbortSignal | undefined): ForesayError => new ForesayError("cancelled", "cancelled", { cause: signal?.reason });
