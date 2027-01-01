import type { Chromium } from "./chromium.ts";
import type { Hearer } from "./chromium.types.ts";
import { bounded } from "./deadline.ts";
import type { Bound } from "./deadline.types.ts";
import { navigate } from "./navigation.ts";
import type { Pages } from "./pages.ts";
import type { NavigateOptions, Ownership, SessionPage, StopListening, Timeouts } from "./session.types.ts";
import type { SessionBrowser } from "./session-parts.types.ts";

/** The browser Foresay started, controlled over its pipe: its pages are listed, opened and navigated here, and it and its profile end with the session. */
export class ManagedBrowser implements SessionBrowser {
  readonly owns: Readonly<Ownership> = Object.freeze({ browser: true, profile: true });
  private readonly hearers = new Set<Hearer>();
  private readonly chromium: Chromium;
  private readonly listing: Pages;
  private readonly timeouts: Timeouts;

  constructor(chromium: Chromium, pages: Pages, timeouts: Timeouts) {
    this.chromium = chromium;
    this.listing = pages;
    this.timeouts = timeouts;
    chromium.hear((message) => {
      pages.onEvent(message);
      for (const hear of this.hearers) hear(message);
    });
  }

  get exited(): Promise<string> { return this.chromium.exited; }

  pages(): SessionPage[] { return this.listing.list(); }

  urlOf(id: number): string | null { return this.listing.urlOf(id); }

  async navigate(url: string, { page, timeoutMs, signal }: NavigateOptions, ending: AbortSignal): Promise<void> {
    const sessionId = this.listing.managedSession(typeof page === "object" ? page.id : page);
    const until = AbortSignal.any([ending, ...(signal ? [signal] : [])]);
    await navigate(this.chromium, { url, sessionId }, { ms: timeoutMs ?? this.timeouts.navigate, signal: until, events: (hearer) => this.overhear(hearer) });
  }

  private overhear(hearer: Hearer): StopListening {
    this.hearers.add(hearer);
    return () => { this.hearers.delete(hearer); };
  }

  async openPage(ending: AbortSignal): Promise<SessionPage> {
    const bound = { ms: this.timeouts.page, code: "page-timeout", what: "the new page was not listened on", signal: ending } as const;
    return await this.opened(bound);
  }

  /** A new page, listened on within `bound`; one that is not is closed again. */
  private async opened(bound: Bound): Promise<SessionPage> {
    const target = await this.listing.open();
    try {
      return await bounded(this.listing.listed(target), bound);
    } catch (error) {
      await this.listing.discard(target);
      throw error;
    }
  }

  close(ms: number): Promise<void> { return this.chromium.close(ms); }
}
