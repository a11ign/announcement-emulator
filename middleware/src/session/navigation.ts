import { once } from "node:events";

import type { CdpMessage } from "./chromium.types.ts";
import { bounded } from "./deadline.ts";
import { ForesayError } from "./errors.ts";
import type { Navigation, NavigationBounds, Pipe } from "./pages.types.ts";

/**
 * What the browser has said of one page since a navigation of it began. It is watched from before the navigation is asked for, as the load can be told before the
 * answer that names its document.
 */
class Watch {
  private readonly seen: CdpMessage[] = [];
  private loader: string | undefined;
  private readonly found = new EventTarget();
  private failure: ForesayError | null = null;
  private done = false;
  private readonly sessionId: string;

  constructor(sessionId: string) {
    this.sessionId = sessionId;
  }

  hear(message: CdpMessage): void {
    if (message.method === "Target.detachedFromTarget" && message.params?.sessionId === this.sessionId) this.settle(new ForesayError("navigation-failed", "the page closed"));
    if (message.sessionId !== this.sessionId) return;
    this.seen.push(message);
    this.look();
  }

  /** Resolves once the document `loader` names has loaded, or one that the page moved on to before it had. */
  async loaded(loader: string): Promise<void> {
    this.loader = loader;
    this.look();
    if (!this.done) await once(this.found, "done");
    if (this.failure) throw this.failure;
  }

  private look(): void {
    if (this.loader !== undefined && hasLoaded(this.seen, this.loader)) this.settle(null);
  }

  private settle(failure: ForesayError | null): void {
    if (this.done) return;
    this.done = true;
    this.failure = failure;
    this.found.dispatchEvent(new Event("done"));
  }
}

/** Whether `seen` holds the load of `loader`'s document, or of one that came after it in the same page. */
function hasLoaded(seen: CdpMessage[], loader: string): boolean {
  const committed = seen.findIndex((message) => message.method === "Page.frameNavigated" && (message.params?.frame as Record<string, unknown>).loaderId === loader);
  return committed !== -1 && seen.slice(committed).some((message) => message.method === "Page.loadEventFired");
}

/** Makes the navigation `to` over `pipe`, and resolves once its document has loaded, within what `bounds` give. One that is not waited out is stopped. */
export async function navigate(pipe: Pipe, to: Navigation, bounds: NavigationBounds): Promise<void> {
  const watch = new Watch(to.sessionId);
  const stop = bounds.events((message) => watch.hear(message));
  try {
    await bounded(goTo(pipe, to, watch), { ms: bounds.ms, signal: bounds.signal, code: "navigation-timeout", what: `${to.url} did not load` });
  } catch (error) {
    void Promise.allSettled([pipe.send("Page.stopLoading", {}, to.sessionId)]);
    throw error;
  } finally {
    stop();
  }
}

async function goTo(pipe: Pipe, { url, sessionId }: Navigation, watch: Watch): Promise<void> {
  const answer = await pipe.send("Page.navigate", { url }, sessionId);
  if (answer.errorText) throw new ForesayError("navigation-failed", `${url}: ${String(answer.errorText)}`);
  const isAnotherDocument = answer.loaderId !== undefined;
  if (isAnotherDocument) await watch.loaded(String(answer.loaderId));
}
