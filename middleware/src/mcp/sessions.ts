/**
 * The sessions of one client. They live in the server's process, so another client cannot name one, and beside the server and not inside it, as the MCP SDK decides
 * when it makes a server.
 */
import { setTimeout as sleep } from "node:timers/promises";

import type { Session } from "../session/session.types.ts";
import { ToolFailureError } from "./failures.ts";
import { LIMITS } from "./limits.ts";
import type { ServerDependencies } from "./mcp.types.ts";
import type { Call, Entry, Start, Use } from "./sessions.types.ts";
import type { Watched } from "./watched.ts";

/** How many ended sessions are remembered, to say why they ended. */
const REMEMBERED = 20;

export class Sessions {
  readonly dependencies: ServerDependencies;
  /** Aborted as the client goes: what is being started is not waited for. */
  readonly closing = new AbortController();
  private readonly entries = new Map<string, Entry>();
  private readonly starting = new Set<Promise<unknown>>();
  /** The closes under way: their browsers are still there. */
  private readonly ending = new Set<Promise<unknown>>();
  /** Why the server itself ended a session. */
  private readonly expired = new Map<string, string>();

  constructor(dependencies: ServerDependencies) {
    this.dependencies = dependencies;
  }

  /** What `start` gives, counted among the sessions from before it starts. A session it starts is kept. */
  async open<Answer>(start: Start<Answer>): Promise<Answer> {
    if (this.entries.size + this.starting.size + this.ending.size >= this.dependencies.settings.maxSessions) throw new ToolFailureError("too-many-sessions");
    return await heldIn(this.starting, this.kept(start));
  }

  private async kept<Answer>(start: Start<Answer>): Promise<Answer> {
    const { watched, answer } = await start();
    if (this.closing.signal.aborted) await this.refused(watched.session);
    this.keep(watched);
    return answer;
  }

  /** Closes a `session` that was started as the client went: nothing would close it later. */
  private async refused(session: Session): Promise<never> {
    await this.end(session);
    throw new ToolFailureError("cancelled");
  }

  /** From here the session of `watched` is the server's to end. */
  private keep(watched: Watched): void {
    const { session } = watched;
    const life = setTimeout(() => { void this.expire(session.id, "age-limit"); }, this.dependencies.settings.lifeMs);
    this.entries.set(session.id, { watched, calls: 0, life, idle: this.idling(session.id) });
  }

  private idling(id: string): NodeJS.Timeout {
    return setTimeout(() => { void this.expire(id, "idle-limit"); }, this.dependencies.settings.idleMs);
  }

  /** What `work` gives of the session `id`, which is not idle while it runs. */
  async use<Answer>(id: string, work: Use<Answer>): Promise<Answer> {
    const entry = this.entry(id);
    entry.calls += 1;
    clearTimeout(entry.idle);
    return await this.during(id, () => work(entry.watched));
  }

  /** What `work` gives on the session `id`, which is idle again once its last call is over, however that call ends. */
  private async during<Answer>(id: string, work: Call<Answer>): Promise<Answer> {
    try {
      return await work();
    } finally {
      this.over(id);
    }
  }

  private over(id: string): void {
    const entry = this.entries.get(id);
    if (!entry) return;
    entry.calls -= 1;
    if (entry.calls === 0) entry.idle = this.idling(id);
  }

  private entry(id: string): Entry {
    const entry = this.entries.get(id);
    if (entry) return entry;
    const why = this.expired.get(id);
    throw why ? new ToolFailureError("session-ended", { why }) : new ToolFailureError("unknown-session");
  }

  private async expire(id: string, why: string): Promise<void> {
    this.expired.set(id, why);
    if (this.expired.size > REMEMBERED) this.forgetOldest();
    await this.close(id);
  }

  private forgetOldest(): void {
    const [oldest = ""] = this.expired.keys();
    this.expired.delete(oldest);
  }

  /** Forgets the session `id` and closes it. */
  async close(id: string): Promise<void> {
    const { watched, idle, life } = this.entry(id);
    clearTimeout(idle);
    clearTimeout(life);
    this.entries.delete(id);
    await this.end(watched.session);
  }

  /** Closes `session`, counted among the sessions until its browser is gone. */
  private async end(session: Session): Promise<void> {
    return await heldIn(this.ending, session.close());
  }

  /** Cancels the starts and closes every session, side by side, with no drain; it does not wait longer than a client waits for its server. */
  async closeAll(): Promise<void> {
    this.closing.abort();
    for (const id of this.entries.keys()) void this.close(id);
    const all = Promise.allSettled([...this.starting, ...this.ending]);
    const over = new AbortController();
    await Promise.race([all, sleep(LIMITS.shutdownMs, undefined, { signal: over.signal })]);
    over.abort();
  }
}

/** What `work` gives. It is in `held`, and so counted among the sessions, until it is over. */
async function heldIn<Answer>(held: Set<Promise<unknown>>, work: Promise<Answer>): Promise<Answer> {
  held.add(work);
  return await over(held, work);
}

async function over<Answer>(held: Set<Promise<unknown>>, work: Promise<Answer>): Promise<Answer> {
  try {
    return await work;
  } finally {
    held.delete(work);
  }
}
