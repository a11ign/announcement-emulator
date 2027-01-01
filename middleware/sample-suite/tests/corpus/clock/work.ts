import type { Tracked, Work } from "./page-clock.types.ts";

/** `work`, with what says whether it is over, whichever way. */
export function track<T>(work: Promise<T>): Tracked<T> {
  let isOver = false;
  const done = (async () => {
    try {
      return await work;
    } finally {
      isOver = true;
    }
  })();
  return { done, isOver: () => isOver };
}

/** `work`, begun once `previous` has ended. */
export async function after<T>(previous: Promise<unknown>, work: Work<T>): Promise<T> {
  await previous;
  return work();
}
