import type { ChildProcess } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";

const hasEnded = (child: ChildProcess): boolean => child.exitCode !== null || child.signalCode !== null;

/** Waits `ms` for `child` to end of itself, then kills it; with `Infinity` it only waits. */
export async function endWithin(child: ChildProcess, ms: number): Promise<void> {
  const timer = ms === Infinity ? undefined : setTimeout(() => killGroup(child), ms);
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
 * Kills what is left of the group that `child` led, once it has ended, and waits `ms` at most for it to be gone. A browser's own processes can outlive it for a
 * moment, and one that still writes makes the folders of a removed profile again.
 */
export async function endGroup(child: ChildProcess, ms = 1000): Promise<void> {
  const until = Date.now() + ms;
  while (signalled(child.pid) && Date.now() < until) await sleep(10);
}

/** Whether there was still a process in the group of `leader` to send the kill to. */
function signalled(leader: number | undefined): boolean {
  return leader !== undefined && isKilled(-leader);
}

/** Sends the kill to `target`; false where there is nobody to send it to. */
function isKilled(target: number): boolean {
  try { return process.kill(target, "SIGKILL"); } catch { return false; }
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
