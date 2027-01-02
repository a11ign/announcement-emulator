import type { DrainStats, RuntimeRecord, WorkerOptions, WorkerSession } from "@a11ign/foresay/integration";
import { EVENT_KINDS, observeWorker } from "@a11ign/foresay/integration";

/** The counts of a runtime that answered no drain. */
const nothingDrained = (): DrainStats => ({ snapshots: 0, speechMs: 0, sweepMs: [], keys: 0, skippedSweeps: 0, lostSnapshots: 0, lostEvents: 0 });

/** The runtime of one worker slot, as the report needs it: its session, and the engine's own records in the order they came. */
export class WorkerRuntime {
  readonly records: RuntimeRecord[] = [];
  private readonly session: WorkerSession;

  /** Starts the engine of one worker as `options` say. An event with no record of the engine's is the session's own, and no part of the report. */
  constructor(options: WorkerOptions) {
    this.session = observeWorker(options);
    for (const kind of EVENT_KINDS) this.session.on(kind, ({ source }) => { if (source) this.records.push(source); });
  }

  get bootMs(): number { return this.session.bootMs; }

  get failure(): string | null { return this.session.failure; }

  get ready(): Promise<void> { return this.session.ready.engine; }

  async drain(): Promise<DrainStats> {
    const { source } = await this.session.drain();
    return source ?? nothingDrained();
  }

  stop(): Promise<void> { return this.session.close(); }
}
