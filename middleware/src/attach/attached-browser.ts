/**
 * The one page of a browser that was open before the session, as the engine's `scope` messages and page numbers tell of it. Nothing of the browser is owned: nothing of it is ended, opened or navigated.
 * The page stays listed until the engine says it closed or its browser is gone: a connection that is only lost also closes the engine's number for it, and the page is numbered anew once it is reached again.
 */
import type { RuntimeRecord } from "../runtime.types.ts";
import type { ScopeNews } from "../session/engine.types.ts";
import { ForesayError } from "../session/errors.ts";
import { arrival, notManaged } from "../session/expect/expected-browser.ts";
import type { EndReason, Ownership, SessionPage } from "../session/session.types.ts";
import type { SessionBrowser } from "../session/session-parts.types.ts";
import type { AttachedFacts, Resolved } from "./connect.types.ts";

const WINDOW_OPENED = "the page opened another window or tab, which is not watched";
const RECONNECTED = "the connection to the browser was lost and made again: what happened in between was not heard";
const LEFT_BEHIND = "the listener could not be taken out of the page: it stays there, reporting to nobody, until the page's next load";
const ENGINE_LOST = "the engine ended before it could take its listener out: it may stay in the page, reporting to nobody, until the page's next load";

export class AttachedBrowser implements SessionBrowser {
  readonly owns: Readonly<Ownership> = Object.freeze({ browser: false, profile: false });
  /** The engine watches the page. */
  readonly reached = arrival();
  /** The engine has numbered it, so that what is heard of it is heard. */
  readonly listening = arrival();
  readonly exited: Promise<string>;
  private readonly facts: AttachedFacts;
  private ended: Resolved = () => {};
  private reason: EndReason | undefined;
  private url = "";
  private number: number | null = null;
  /** The page has yet to be numbered on the connection there is now. */
  private isUnnumbered = true;
  private isWatched = false;

  constructor(facts: AttachedFacts) {
    this.facts = facts;
    this.exited = new Promise((resolve) => { this.ended = resolve; });
  }

  /** What the engine's `record` says of the browser, ahead of the record's own event. */
  hear(record: RuntimeRecord): void {
    if (record.kind === "start" && typeof record.browser === "string") this.facts.stream.browserIs(record.browser);
  }

  /** What became of the page, as the engine says it in `news`. */
  scoped(news: ScopeNews): void {
    switch (news.state) {
      case "watching": { this.watching(news); break; }
      case "navigated": { this.url = news.url ?? this.url; break; }
      case "window-opened": { this.facts.stream.emit({ kind: "gap", reason: "window-opened", detail: WINDOW_OPENED }); break; }
      case "reconnected": { this.reconnected(news); break; }
      case "page-closed": { this.gone("page-closed", new ForesayError("page-missing", "the page closed before it was listened on")); break; }
      case "browser-gone": { this.gone("browser-closed", new ForesayError("endpoint-failed", "the browser could not be reached by the engine, or went before the page was listened on")); break; }
      case "left-behind": { this.facts.stream.emit({ kind: "error", where: "detach", message: LEFT_BEHIND }); break; }
      default:
    }
  }

  /**
   * The engine watches the page, at the address `url`, laid out at `width` by `height`, in a browser of the build `told` that has Foresay's `flags`. Only the first
   * time says where the predictions come from: a connection made again is to the same browser.
   */
  private watching({ url = "", build: told, flags = [], width = 0, height = 0 }: ScopeNews): void {
    const build = told ?? null;
    this.url = url;
    if (this.isWatched) return;
    this.isWatched = true;
    this.facts.stream.browserIs(build);
    this.facts.stream.emit({ kind: "session", ...this.facts.provenance({ build, flags, viewport: { width, height } }) });
    this.facts.stream.emit({ kind: "status", status: "browser-ready" });
    this.reached.arrive();
  }

  private reconnected({ url = this.url }: ScopeNews): void {
    this.url = url;
    this.isUnnumbered = true;
    this.facts.stream.emit({ kind: "gap", reason: "reconnected", detail: RECONNECTED });
  }

  private gone(reason: EndReason, before: ForesayError): void {
    this.reason = reason;
    this.number = null;
    this.reached.fail(before);
    this.listening.fail(before);
    if (this.isWatched) this.ended(reason);
  }

  /** The engine listens in the page, which it numbers `id`. */
  numbered(id: number): void {
    this.number = id;
    if (!this.isUnnumbered) return;
    this.isUnnumbered = false;
    this.facts.stream.emit({ kind: "status", status: "page-ready", page: { id, url: this.url } });
    this.listening.arrive();
  }

  endReason(): EndReason | undefined { return this.reason; }

  pages(): SessionPage[] { return this.number === null ? [] : [{ id: this.number, url: this.url, managed: false }]; }

  urlOf(): string | null { return this.url || null; }

  navigate(): Promise<void> { return Promise.reject(notManaged()); }

  openPage(): Promise<SessionPage> { return Promise.reject(notManaged()); }

  leave(reason: EndReason): void {
    this.fail(new ForesayError(reason === "engine-exited" ? reason : "closed", `the session ended (${reason}) before this was reached`));
  }

  /** The engine or the start failed: what is still waited for fails as `why` says. */
  fail(why: ForesayError): void {
    this.reached.fail(why);
    this.listening.fail(why);
  }

  /** The engine has ended. Where it ended badly (`isEngineLost`) while it watched a page that is still there, its listener may still be in it. */
  afterDetach(isEngineLost: boolean): void {
    if (isEngineLost && this.isWatched && !this.reason) this.facts.stream.emit({ kind: "error", where: "detach", message: ENGINE_LOST });
  }

  close(): Promise<void> { return Promise.resolve(); }
}
