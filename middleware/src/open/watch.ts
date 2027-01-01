/**
 * What the events do not say of the pages, looked for now and then: that none is open any more, where the browser stays on without a window, and that nothing was
 * predicted for one since it loaded.
 */
import type { SessionEvent, SessionPage } from "../session/session.types.ts";
import type { Notify, Watched, Watcher, WatchOptions } from "./open.types.ts";

/** How many looks in a row find no page before there is none (a session is launched with one): a page that takes another's place is listed only once the engine listens in it. */
const LOOKS_WITH_NONE = 2;

/** One load of the page `id` at `url`: a move to another place in the same document is none. */
const key = (id: number, url: string | null): string => `${id} ${url?.split("#", 1)[0]}`;

class PageWatch implements Watcher {
  readonly noPagesLeft: Promise<void>;
  /** The pages that are predicted for, or have been said not to be. */
  private readonly answered = new Set<string>();
  private readonly seen = new Map<string, number>();
  private looksWithNone = 0;
  private none: Notify = () => {};
  private readonly timer: NodeJS.Timeout;
  private readonly options: WatchOptions;

  constructor(session: Watched, options: WatchOptions) {
    this.options = options;
    this.noPagesLeft = new Promise((resolve) => { this.none = resolve; });
    this.timer = setInterval(() => this.look(session.pages()), options.everyMs);
  }

  private look(pages: SessionPage[]): void {
    this.count(pages.length);
    for (const { id, url } of pages) if (url !== "about:blank") this.silent(key(id, url), url);
  }

  private count(open: number): void {
    this.looksWithNone = open === 0 ? this.looksWithNone + 1 : 0;
    if (this.looksWithNone === LOOKS_WITH_NONE) this.none();
  }

  private silent(page: string, url: string): void {
    const since = this.seen.get(page) ?? Date.now();
    this.seen.set(page, since);
    const isPredicted = this.answered.has(page), isEarly = !this.isDue(since);
    if (isPredicted || isEarly) return;
    this.answered.add(page);
    this.options.onSilent(url);
  }

  private isDue(since: number): boolean {
    return Date.now() - since >= this.options.silentMs;
  }

  heard({ page }: SessionEvent): void {
    if (page) this.answered.add(key(page.id, page.url));
  }

  stop(): void {
    clearInterval(this.timer);
  }
}

/** Watches the pages of `session` as `options` say, until it is stopped. */
export function watchPages(session: Watched, options: WatchOptions): Watcher {
  return new PageWatch(session, options);
}
