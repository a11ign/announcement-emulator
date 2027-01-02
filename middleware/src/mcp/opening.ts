/** `open_session`: a browser of the server's own on one address. */
import { setTimeout as sleep } from "node:timers/promises";

import type { Session } from "../session/session.types.ts";
import { pageAnswer } from "./content.ts";
import { ToolFailureError } from "./failures.ts";
import { LIMITS } from "./limits.ts";
import type { Answer } from "./mcp.types.ts";
import type { LoadBound, Opened, Opening, Tidy } from "./opening.types.ts";
import type { Sessions } from "./sessions.ts";
import { Watched } from "./watched.ts";

export async function openSession(sessions: Sessions, opening: Opening, signal: AbortSignal): Promise<Answer> {
  return await sessions.open(async () => await startedAndLoaded(sessions, opening, signal));
}

async function startedAndLoaded(sessions: Sessions, opening: Opening, signal: AbortSignal): Promise<Opened> {
  const started = Date.now();
  const limit = AbortSignal.timeout(LIMITS.openMs);
  const until = AbortSignal.any([signal, sessions.closing.signal, limit]);
  const session = await inTime(launched(sessions, opening, until), limit);
  const left = LIMITS.openMs - (Date.now() - started) - LIMITS.loadMarginMs;
  return await loaded(session, opening.url, { until, ms: Math.min(left, sessions.dependencies.settings.loadMs) });
}

/** What `launch` gives; one that fails once `limit` is over failed for its time. */
async function inTime(launch: Promise<Session>, limit: AbortSignal): Promise<Session> {
  try {
    return await launch;
  } catch (error) {
    throw limit.aborted ? new ToolFailureError("timeout") : error;
  }
}

async function launched({ dependencies }: Sessions, { headless }: Opening, signal: AbortSignal): Promise<Session> {
  const { launch, settings: { executablePath, sandbox } } = dependencies;
  const session = await launch({ headless, sandbox, signal, timeouts: { close: LIMITS.closeMs }, ...(executablePath && { executablePath }) });
  if (!signal.aborted) return session;
  await session.close();
  throw new ToolFailureError("cancelled");
}

/** Navigates `session` to `url` within `bound`. A load that is not over in time goes on, and is said; one that fails, or is cancelled, closes the session. */
async function loaded(session: Session, url: string, bound: LoadBound): Promise<Opened> {
  try {
    return await navigated(session, url, bound);
  } catch (error) {
    await session.close();
    throw error;
  }
}

/** Navigates `session` to `url` within `bound`. What the session says is kept from before that: a load can say more than the history holds. */
async function navigated(session: Session, url: string, bound: LoadBound): Promise<Opened> {
  const watched = new Watched(session);
  const cursor = session.history().at(-1)?.seq ?? 0;
  const isLoading = await isStillLoading(session, url, bound);
  const [page] = session.pages();
  return { watched, answer: { session: session.id, page: pageAnswer(page ?? null), cursor, loading: isLoading } };
}

/**
 * Whether the load of `url` in `session` is not over in the time `bound` gives. The navigation is given no time limit of its own, as one that reaches it stops
 * the page's loading.
 */
async function isStillLoading(session: Session, url: string, bound: LoadBound): Promise<boolean> {
  const cancel = new AbortController(), over = new AbortController();
  const abort = () => cancel.abort();
  bound.until.addEventListener("abort", abort, { once: true });
  const late = sleep(Math.max(0, bound.ms), true, { signal: over.signal });
  return await first([hasNavigated(session, url, cancel.signal), late], () => {
    over.abort();
    bound.until.removeEventListener("abort", abort);
  });
}

/** The first of `results`, and then `tidy`. */
async function first(results: Promise<boolean>[], tidy: Tidy): Promise<boolean> {
  try {
    return await Promise.race(results);
  } finally {
    tidy();
  }
}

/** Resolves `false`, as nothing is loading any more, once `session` has loaded `url`, unless `signal` is aborted. */
async function hasNavigated(session: Session, url: string, signal: AbortSignal): Promise<boolean> {
  await session.navigate(url, { timeoutMs: Infinity, signal });
  return false;
}
