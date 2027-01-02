/**
 * What is kept of one session as it arrives: the newest lists, the flags and the last focus of each page. The history holds only the last events of every kind, so a
 * busy page would push its own list out of it.
 */
import type { EndReason, EventOf, IncompleteReason, Session, SessionEvent } from "../session/session.types.ts";
import { LIMITS } from "./limits.ts";
import type { KeptFlags, ListRead, NewestList } from "./watched.types.ts";

const MISSED_SWEEPS = new Set(["sweep-skipped", "sweep-failed"]);

export class Watched {
  readonly session: Session;
  private endReason: EndReason | null = null;
  private readonly lists = new Map<number, ListRead>();
  private readonly focus = new Map<number, EventOf<"speech">>();
  private readonly flags = new Map<string, EventOf<"flag">>();
  private flagsLeftOut = false;
  private readonly reasons = new Set<IncompleteReason>();

  constructor(session: Session) {
    this.session = session;
    for (const event of session.history()) this.hear(event);
    for (const kind of ["speech", "list", "flag", "gap", "status"] as const) session.on(kind, (event) => this.hear(event));
  }

  /** Why the session ended, once it has. */
  get ended(): EndReason | null { return this.endReason; }

  private hear(event: SessionEvent): void {
    switch (event.kind) {
      case "speech": { this.heardSpeech(event); break; }
      case "list": { this.heardList(event); break; }
      case "flag": { this.heardFlag(event); break; }
      case "gap": { this.heardGap(event); break; }
      case "status": { this.heardStatus(event); break; }
      default: { break; }
    }
  }

  /** Keeps `event` where a focus change caused it: the last arrival is the last of the map. */
  private heardSpeech(event: EventOf<"speech">): void {
    if (event.cause !== "focus" || !event.page) return;
    this.forgetClosedPages(event.page.id);
    this.focus.delete(event.page.id);
    this.focus.set(event.page.id, event);
  }

  /** Keeps the list `event` where it is the newest by its own time, and not by its arrival: a dialog's list can arrive before the load's. */
  private heardList(event: EventOf<"list">): void {
    if (!event.page) return;
    this.forgetClosedPages(event.page.id);
    const held = this.lists.get(event.page.id);
    if (!held || event.t >= held.event.t) this.lists.set(event.page.id, { event, isMissedSince: false });
  }

  private heardFlag(event: EventOf<"flag">): void {
    const key = JSON.stringify([event.page?.id, event.flag, event.detail, event.source?.node]);
    if (this.flags.has(key)) return;
    if (this.flags.size >= LIMITS.flags) this.forgetClosedPages(event.page?.id);
    if (this.flags.size < LIMITS.flags) this.flags.set(key, event);
    else this.flagsLeftOut = true;
  }

  /** Drops what is kept of the pages that have closed, but `heard`'s. A session with no page is ending, and what was kept is its last word. */
  private forgetClosedPages(heard: number | undefined): void {
    const open = new Set(this.session.pages().map(({ id }) => id));
    if (open.size === 0) return;
    const isGone = (page: number | undefined) => page !== undefined && page !== heard && !open.has(page);
    const gone = [...this.lists.keys(), ...this.focus.keys()].filter(isGone);
    for (const page of gone) this.forgetPage(page);
    for (const [key, { page }] of this.flags) if (isGone(page?.id)) this.flags.delete(key);
  }

  private forgetPage(page: number): void {
    this.lists.delete(page);
    this.focus.delete(page);
  }

  private heardGap(event: EventOf<"gap">): void {
    if (!MISSED_SWEEPS.has(event.reason)) return;
    for (const [page, read] of this.lists) if (!event.page || event.page.id === page) read.isMissedSince = true;
  }

  private heardStatus(event: EventOf<"status">): void {
    if (event.status !== "closed") return;
    this.endReason = event.reason ?? "closed";
    this.noteIncomplete(event.incomplete ?? []);
  }

  /** Notes the `reasons` why something was not all told. A drain reports a loss once, so each reason is kept for the life of the session. */
  noteIncomplete(reasons: IncompleteReason[]): void {
    for (const reason of reasons) this.reasons.add(reason);
  }

  get incomplete(): IncompleteReason[] { return [...this.reasons]; }

  /** The newest list of the open pages, and whether it can be told to be out of date. */
  newestList(): NewestList | null {
    const open = [...this.lists].filter(([page]) => this.isOpen(page)).map(([, read]) => read);
    const newest = newestOf(open);
    if (!newest) return null;
    const { event, isMissedSince } = newest;
    const now = this.session.pages().find(({ id }) => id === event.page?.id)?.url;
    return { event, isStale: isMissedSince || now !== event.page?.url };
  }

  /** Whether `page` is open still. Once the session has ended none is, and what was kept is all there is. */
  private isOpen(page: number): boolean {
    return this.ended !== null || this.session.pages().some(({ id }) => id === page);
  }

  lastFocus(): EventOf<"speech"> | null {
    const open = [...this.focus].filter(([page]) => this.isOpen(page)).map(([, event]) => event);
    return open.at(-1) ?? null;
  }

  keptFlags(): KeptFlags {
    const flags = Array.from(this.flags, ([, event]) => event).filter(({ page }) => !page || this.isOpen(page.id));
    return { flags, isCut: this.flagsLeftOut };
  }
}

/** The one of `reads` with the latest time of its own. */
function newestOf(reads: ListRead[]): ListRead | undefined {
  let [newest] = reads;
  for (const read of reads) if (read.event.t > newest.event.t) newest = read;
  return newest;
}
