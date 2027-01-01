import type { DrainStats } from "../runtime.types.ts";
import type { DrainCounts, DrainResult, IncompleteReason } from "./session.types.ts";

const COUNTED = ["snapshots", "keys", "lostSnapshots", "lostEvents", "skippedSweeps", "failedSweeps"] as const;

const nothing = (): DrainCounts => ({ snapshots: 0, keys: 0, lostSnapshots: 0, lostEvents: 0, skippedSweeps: 0, failedSweeps: 0 });

/** The drain that got no totals from the engine, `reason` saying why. */
export const unanswered = (reason: IncompleteReason): DrainResult => ({ complete: false, incomplete: [reason], counts: nothing() });

function incompleteIn(counts: DrainCounts): IncompleteReason[] {
  const found: IncompleteReason[] = [];
  if (counts.lostEvents > 0 || counts.lostSnapshots > 0) found.push("lost-events");
  if (counts.skippedSweeps > 0) found.push("sweeps-skipped");
  if (counts.failedSweeps > 0) found.push("sweeps-failed");
  return found;
}

/**
 * What each drain of a session answers. The engine counts for its whole life, and a drain answers with what it counted since the one before: a loss is reported once,
 * by the first drain after it. The count of lost snapshots begins again where the engine's browser does, and is then taken whole.
 */
export class Drains {
  private counted: DrainCounts = nothing();

  answer(stats: DrainStats): DrainResult {
    const counts = nothing();
    for (const name of COUNTED) counts[name] = this.since(name, stats[name] ?? 0);
    const incomplete = incompleteIn(counts);
    return { complete: incomplete.length === 0, incomplete, counts };
  }

  /** What of `total`, the engine's count of `name`, is new since the drain before. */
  private since(name: keyof DrainCounts, total: number): number {
    const before = this.counted[name];
    this.counted[name] = total;
    return total >= before ? total - before : total;
  }
}
