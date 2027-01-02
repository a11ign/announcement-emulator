import { tmpdir } from "node:os";

import { unanswered } from "../drains.ts";
import type { Engine } from "../engine.types.ts";
import type { DrainResult, Readiness } from "../session.types.ts";
import { LIMITS } from "../settings.ts";
import { observing } from "./expect.ts";
import type { ExpectSettings, ObservingSession } from "./expect.types.ts";
import type { WorkerOptions, WorkerSession } from "./worker.types.ts";

/** A worker may open its first browser after minutes, or never, and its last drain takes as long as the engine's queue does. */
const NO_LIMIT = Infinity;

/** How long the engine has to end once it is told to, before it is killed. */
const CLOSE_MS = 3000;

/**
 * The session of one test worker, over the same engine and session as `expectBrowser`. It is handed out at once, before the engine has booted, and it never
 * throws or rejects for an engine that cannot run: `failure` says why, so that a test run is not failed for the sake of a prediction. `options` are the
 * engine's, with the `mark` of the browser it is to find.
 */
export function observeWorker(options: WorkerOptions): WorkerSession {
  try {
    return started(options);
  } catch (error) {
    return notStarted(error instanceof Error ? error : new Error(String(error)));
  }
}

function started(options: WorkerOptions): WorkerSession {
  const { session, engine } = observing(settingsOf(options), options.mark);
  session.watch();
  return workerSessionOf(session, engine);
}

function settingsOf({ bundle, sweeps = true, profiles = tmpdir(), verify, followNvdaFocus, scrollAsNvda, log }: WorkerOptions): ExpectSettings {
  const timeouts = { engine: NO_LIMIT, browser: NO_LIMIT, page: NO_LIMIT, navigate: NO_LIMIT, drain: NO_LIMIT, close: CLOSE_MS };
  return { bundle, sweeps, profiles, limits: { ...LIMITS, history: 0 }, timeouts, runner: { verify, followNvdaFocus, scrollAsNvda, log } };
}

function workerSessionOf(session: ObservingSession, engine: Engine): WorkerSession {
  return {
    ready: session.ready,
    on: (kind, listener) => session.on(kind, listener),
    close: () => session.close(),
    drain: () => drainedOrEnded(session, engine),
    get bootMs() { return engine.bootMs; },
    get failure() { return engine.failure; },
  };
}

/** The drain of `session`. One that got no totals is of an `engine` that ended, or is ending: it answers once all that was written is read, and the engine can say how it ended. */
async function drainedOrEnded(session: ObservingSession, engine: Engine): Promise<DrainResult> {
  const answer = await session.drain();
  if (!answer.source) await engine.exited;
  return answer;
}

/** The session of an engine that could not be started, `error` saying why. */
function notStarted(error: Error): WorkerSession {
  const never = Promise.reject(error);
  void Promise.allSettled([never]);
  const ready: Readiness = Object.freeze({ engine: never, browser: never, page: never });
  const failure = error.message.replace(/^foresay: /, "");
  return { ready, bootMs: 0, failure, on: () => stopNothing, drain: () => Promise.resolve(unanswered("engine-exited")), close: () => Promise.resolve() };
}

function stopNothing(): void {}
