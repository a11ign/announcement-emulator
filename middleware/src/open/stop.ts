/** What ends the command from outside: a signal, or a reader of stdout that has gone. */
import type { Ask, Release, Stop } from "./open.types.ts";

/** How soon after a signal the same one again is taken for the same press: `npm` passes a Ctrl+C on to the command that the terminal has already sent it to. */
const SAME_PRESS_MS = 500;

/** The exit code of each signal, as a shell reads it. */
const SIGNALS = { SIGINT: 130, SIGTERM: 143, SIGHUP: 129 } as const;

/**
 * Listens for the signals until `release`. The first ends the session with a drain; a second one skips the drain. It is set up before the launch, so that the
 * session leaves the signals to the command.
 */
export function listenForStop(): Stop {
  const first = new AbortController(), second = new AbortController();
  const ask = (code: number) => {
    if (first.signal.aborted) second.abort();
    else first.abort(code);
  };
  const release = listening(ask);
  const readerGone = (isFailure: boolean) => { if (!first.signal.aborted) ask(isFailure ? 1 : 0); };
  return { first: first.signal, second: second.signal, readerGone, release };
}

/** Calls `ask` with the exit code of each signal that comes, until what is returned is called. */
function listening(ask: Ask): Release {
  const heard = Object.entries(SIGNALS).map(([signal, code]) => ({ signal, listener: oncePerPress(() => ask(code)) }));
  for (const { signal, listener } of heard) process.on(signal, listener);
  return () => { for (const { signal, listener } of heard) process.off(signal, listener); };
}

/** What calls `pressed` for a signal, but not for one that repeats the last at once. */
function oncePerPress(pressed: Release): Release {
  let last = -Infinity;
  return () => {
    const now = performance.now();
    if (now - last < SAME_PRESS_MS) return;
    last = now;
    pressed();
  };
}
