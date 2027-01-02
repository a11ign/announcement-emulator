/** The tools that read a session: speech from a cursor, the last focus, the lists and the flags. */
import type { SessionEvent } from "../session/session.types.ts";
import { fitting, fromPage, pageAnswer } from "./content.ts";
import { ToolFailureError } from "./failures.ts";
import { LIMITS } from "./limits.ts";
import type { Answer } from "./mcp.types.ts";
import type { From, ListBound, Tell, Told } from "./reading.types.ts";
import { waitFor } from "./wait.ts";
import type { Watched } from "./watched.ts";

/** Beside its `kind`, `seq` and `t`. An event of a kind that is not here is looked at and left out. */
const TOLD: Told = {
  speech: (event) => ({ cause: event.cause, page: pageAnswer(event.page), ...fromPage("predictedText", event.text) }),
  gap: ({ reason, count, from, to }) => ({ reason, count, from, to }),
  error: ({ where }) => ({ where }),
  status: ({ status, reason, incomplete }) => (status === "closed" ? { status, reason, incomplete } : null),
};

export async function readSpeech(watched: Watched, { cursor, waitMs }: From, signal: AbortSignal): Promise<Answer> {
  const { session } = watched;
  const isDone = () => session.history().some((event) => event.kind === "speech" && event.seq > cursor);
  if (!watched.ended) await waitFor(session, ["speech"], { ms: waitMs, signal, isDone });
  const history = session.history();
  if (watched.ended && (history.at(-1)?.seq ?? 0) <= cursor) throw new ToolFailureError("session-ended", { why: watched.ended });
  return after(history, cursor);
}

/**
 * The events of `history` after `cursor`, as many as one answer holds, and the cursor after the last that was looked at. A `cursor` past the newest event is
 * another session's, or made up: it is answered with the newest.
 */
function after(history: SessionEvent[], cursor: number): Answer {
  const later = history.filter(({ seq }) => seq > cursor);
  const all = [...missing(history, cursor), ...later.map(told).filter((event) => event !== null)];
  const events = fitting(all, LIMITS.events);
  const isMore = events.length < all.length;
  const last = isMore ? Number(events.at(-1)?.seq) : later.at(-1)?.seq ?? Math.min(cursor, history.at(-1)?.seq ?? 0);
  return { events, cursor: last, more: isMore };
}

/** What says that `history` no longer holds what came after `cursor`, before the oldest it holds. */
function missing(history: SessionEvent[], cursor: number): Answer[] {
  const oldest = history[0]?.seq ?? cursor + 1;
  if (oldest <= cursor + 1) return [];
  return [{ kind: "gap", reason: "dropped", seq: oldest - 1, from: cursor + 1, to: oldest - 1, count: oldest - cursor - 1 }];
}

function told(event: SessionEvent): Answer | null {
  const fields = (TOLD[event.kind] as Tell | undefined)?.(event);
  return fields ? { kind: event.kind, seq: event.seq, t: event.t, ...fields } : null;
}

export function currentFocus(watched: Watched): Answer {
  mustBeLive(watched);
  const event = watched.lastFocus();
  if (!event) throw new ToolFailureError("unavailable", { why: "no-focus" });
  return { speech: fromPage("predictedText", event.text), page: pageAnswer(event.page), t: event.t, ageMs: Math.max(0, Date.now() - event.t) };
}

function mustBeLive(watched: Watched): void {
  if (watched.ended) throw new ToolFailureError("session-ended", { why: watched.ended });
}

export async function listOf(watched: Watched, kind: "headings" | "links", bound: ListBound): Promise<Answer> {
  await firstList(watched, bound);
  mustBeLive(watched);
  const newest = watched.newestList();
  if (!newest) throw new ToolFailureError("unavailable", { why: "not-read" });
  const { event, isStale } = newest;
  const found = Array.isArray(event.lists[kind]) ? event.lists[kind] as unknown[] : [];
  const items = fitting(found.map((item) => fromPage("name", typeof item === "string" ? item : JSON.stringify(item))));
  return { items, total: found.length, more: items.length < found.length, stale: isStale, t: event.t, trigger: event.trigger, page: pageAnswer(event.page) };
}

/** Waits for the first list of `watched`, for up to `firstListMs` and no longer than `signal` allows. No drain is asked for: it ends the wait for a quiet page early, and would list a page half loaded. */
async function firstList(watched: Watched, { signal, firstListMs }: ListBound): Promise<void> {
  const isDone = () => watched.newestList() !== null;
  if (!watched.ended) await waitFor(watched.session, ["list"], { ms: firstListMs, signal, isDone });
}

export async function listFlags(watched: Watched, bound: ListBound): Promise<Answer> {
  await firstList(watched, bound);
  if (!watched.ended && !watched.newestList()) throw new ToolFailureError("unavailable", { why: "not-read" });
  await drained(watched);
  const { flags: kept, isCut } = watched.keptFlags();
  const flags = fitting(kept.map(({ flag, detail, page, t }) => ({ flag, t, page: pageAnswer(page), ...fromPage("name", detail) })));
  const { incomplete, ended } = watched;
  return { flags, more: isCut || flags.length < kept.length, complete: incomplete.length === 0, incomplete, ...(ended && { ended }) };
}

/** Drains `watched`, as flags are derived in a drain; an ended session had its last one as it ended. */
async function drained(watched: Watched): Promise<void> {
  if (watched.ended) return;
  const { incomplete } = await watched.session.drain({ timeoutMs: LIMITS.drainMs });
  watched.noteIncomplete(incomplete);
}
