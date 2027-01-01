import type { Cleanup } from "./at-process-end.types.ts";

const SIGNALS = ["SIGINT", "SIGTERM", "SIGHUP"] as const;

const cleanups = new Set<Cleanup>();

/** Runs `cleanup` as this process ends, by its exit or by a signal that nothing else handles. Returns what takes it off again. */
export function atProcessEnd(cleanup: Cleanup): Cleanup {
  if (cleanups.size === 0) listen("on");
  cleanups.add(cleanup);
  return () => {
    cleanups.delete(cleanup);
    if (cleanups.size === 0) listen("off");
  };
}

function listen(how: "on" | "off"): void {
  process[how]("exit", runAll);
  const toSignals = how === "on" ? "prependListener" : "off";
  for (const signal of SIGNALS) process[toSignals](signal, onSignal);
}

function runAll(): void {
  for (const cleanup of cleanups) cleanup();
}

/**
 * A program that handles `signal` itself decides what it ends: it may drain first. Where nothing else does, the signal would end the process with no `exit`.
 * It is heard before the program's own, which may take themselves off as they are called and would then not be counted.
 */
function onSignal(signal: NodeJS.Signals): void {
  if (process.listenerCount(signal) > 1) return;
  runAll();
  listen("off");
  process.kill(process.pid, signal);
}
