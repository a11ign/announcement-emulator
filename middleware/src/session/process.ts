import type { ChildProcess } from "node:child_process";
import { once } from "node:events";

const hasEnded = (child: ChildProcess): boolean => child.exitCode !== null || child.signalCode !== null;

/** Waits `ms` for `child` to end of itself, then kills it. */
export async function endWithin(child: ChildProcess, ms: number): Promise<void> {
  const timer = setTimeout(() => killGroup(child), ms);
  try {
    await ended(child);
  } finally {
    clearTimeout(timer);
  }
}

/** Kills `child` and what it started: it leads a process group of its own (`detached`), and no other process is in it. */
export function killGroup(child: ChildProcess): void {
  if (child.pid !== undefined && !hasEnded(child)) signalGroup(child, child.pid);
}

function signalGroup(child: ChildProcess, leader: number): void {
  try {
    process.kill(-leader, "SIGKILL");
  } catch {
    child.kill("SIGKILL");
  }
}

/** Resolves when `child` has ended, and also for one that never started (`once` rejects at its `error`). */
export async function ended(child: ChildProcess): Promise<void> {
  if (!hasEnded(child)) await Promise.allSettled([once(child, "exit")]);
}
