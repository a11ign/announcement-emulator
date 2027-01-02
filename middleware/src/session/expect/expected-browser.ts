import type { RuntimeRecord } from "../../runtime.types.ts";
import { ForesayError } from "../errors.ts";
import type { EndReason, Ownership, SessionPage } from "../session.types.ts";
import type { SessionBrowser } from "../session-parts.types.ts";
import type { Arrival, ExpectedFacts, Settle, Tell } from "./expected-browser.types.ts";

/**
 * A browser that somebody else launches, with the session's mark: the engine finds it, and this keeps what the engine says of it. Nothing of it is owned, so
 * nothing of it is ended, and it may be replaced: the engine then reaches the next one, and each is reported as the first was. Its pages are not Foresay's to
 * open or navigate.
 */
export class ExpectedBrowser implements SessionBrowser {
  readonly owns: Readonly<Ownership> = Object.freeze({ browser: false, profile: false });
  readonly exited = new Promise<string>(never);
  /** The first browser is reached and proven to be this session's. */
  readonly reached = arrival();
  /** The engine's listener is in a first page. */
  readonly listening = arrival();
  private readonly listed = new Map<number, SessionPage>();
  private readonly facts: ExpectedFacts;
  /** Whether the browser that is reached now has yet to say its build, and to have a page listened on. */
  private isBuildUntold = false;
  private hasNoPage = false;

  constructor(facts: ExpectedFacts) {
    this.facts = facts;
  }

  /** What the engine's `record` says of the browser, told around the record's own event, which `tell` makes. */
  hear(record: RuntimeRecord, tell: Tell): void {
    if (record.kind !== "start") this.hearOfPage(record, tell);
    else if (record.what === "tree-source") this.connected(record, tell);
    else this.attached(record, tell);
  }

  private hearOfPage(record: RuntimeRecord, tell: Tell): void {
    const page = typeof record.page === "number" ? this.listed.get(record.page) : undefined;
    if (page && typeof record.url === "string") page.url = record.url;
    tell(record);
  }

  /** A browser is reached, as `record` says and `tell` makes an event of: the first, or one in its place. Its build is not said until a page of it is. */
  private connected(record: RuntimeRecord, tell: Tell): void {
    this.isBuildUntold = true;
    this.hasNoPage = true;
    this.facts.stream.browserIs(null);
    tell(record);
    this.facts.stream.emit({ kind: "status", status: "browser-ready" });
    this.reached.arrive();
  }

  /** A page is attached, as `record` says and `tell` makes an event of: the first of a browser tells its build. */
  private attached(record: RuntimeRecord, tell: Tell): void {
    const build = typeof record.browser === "string" ? record.browser : null;
    if (this.isBuildUntold) this.facts.stream.browserIs(build);
    tell(record);
    if (this.isBuildUntold) this.tellProvenance(build);
    this.isBuildUntold = false;
  }

  /** Says where the predictions of the browser of `build` come from. A test worker's session takes a bundle whose manifest cannot be read: that is said, and ends nothing. */
  private tellProvenance(build: string | null): void {
    try {
      this.facts.stream.emit({ kind: "session", ...this.facts.provenance(build) });
    } catch (error) {
      this.facts.stream.emit({ kind: "error", where: "bundle", message: `the runtime bundle cannot be read: ${String(error)}` });
    }
  }

  /** The engine listens in the page it numbers `id`. */
  numbered(id: number): void {
    const page = this.listed.get(id) ?? { id, url: "", managed: false };
    this.listed.set(id, page);
    if (!this.hasNoPage) return;
    this.hasNoPage = false;
    this.facts.stream.emit({ kind: "status", status: "page-ready", page: { id, url: null } });
    this.listening.arrive();
  }

  closed(id: number): void {
    this.listed.delete(id);
  }

  pages(): SessionPage[] { return Array.from(this.listed.values(), (page) => ({ ...page })); }

  urlOf(id: number): string | null { return this.listed.get(id)?.url || null; }

  navigate(): Promise<void> { return Promise.reject(notManaged()); }

  openPage(): Promise<SessionPage> { return Promise.reject(notManaged()); }

  leave(reason: EndReason): void {
    const why = new ForesayError(reason === "engine-exited" ? reason : "closed", `the session ended (${reason}) before this was reached`);
    this.reached.fail(why);
    this.listening.fail(why);
  }

  close(): Promise<void> { return Promise.resolve(); }
}

export const notManaged = () => new ForesayError("not-managed", "Foresay did not start this browser: open and navigate its pages with what launched it");

/** A promise that is settled from outside, and that no program is ended for not awaiting. */
export function arrival(): Arrival {
  const settle: Settle = { arrive: never, fail: never };
  const done = new Promise<void>((resolve, reject) => { Object.assign(settle, { arrive: resolve, fail: reject }); });
  void Promise.allSettled([done]);
  return { done, ...settle };
}

/** What never settles a promise. */
function never(): void {}
