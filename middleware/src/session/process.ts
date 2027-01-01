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

/**
 * How `child` ended, once it has and what it wrote is read. Where something it started still holds its pipes `ms` after it ended, they are let go, so that
 * no helper of a child's holds up its end.
 */
export async function finished(child: ChildProcess, ms = 500): Promise<string> {
  const closed = new Promise<unknown[]>((resolve) => { child.once("close", (...how) => resolve(how)); });
  await ended(child);
  const timer = setTimeout(() => letGo(child), ms);
  const [code, signal] = await closed;
  clearTimeout(timer);
  return String(signal ?? code);
}

function letGo(child: ChildProcess): void {
  for (const stream of child.stdio) stream?.destroy();
}

/** Resolves when `child` has ended, and also for one that never started (`once` rejects at its `error`). */
export async function ended(child: ChildProcess): Promise<void> {
  if (!hasEnded(child)) await Promise.allSettled([once(child, "exit")]);
}
