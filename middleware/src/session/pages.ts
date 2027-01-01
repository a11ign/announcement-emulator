import type { Viewport } from "../viewport.types.ts";
import type { CdpMessage } from "./chromium.types.ts";
import { ForesayError } from "./errors.ts";
import type { Attached, Fits, Look, Page, Pipe, TargetInfo } from "./pages.types.ts";
import type { SessionPage } from "./session.types.ts";

/**
 * The pages of a browser Foresay started, as its pipe tells of them, with the numbers the engine gives them. A page is listed once the engine's listener is in it,
 * so what is done to a listed page is heard. A new page is held until its size is set, before its first load.
 */
export class Pages {
  private readonly pages = new Map<string, Page>();
  private readonly numbers = new Map<string, number>();
  private readonly managed = new Set<string>();
  private readonly waiting = new Map<string, Look>();
  private readonly pipe: Pipe;
  private readonly viewport: Viewport | null;

  /** The pages of `pipe`'s browser, each laid out at the size `viewport`, or with none at the window's own. */
  constructor(pipe: Pipe, viewport: Viewport | null) {
    this.pipe = pipe;
    this.viewport = viewport;
  }

  /** Attaches to the browser's pages, those there are and those to come, and gives the first. The ones there at a start are Foresay's own. */
  async start(): Promise<string> {
    const first = await this.firstPage();
    this.managed.add(first);
    await this.pipe.send("Target.setDiscoverTargets", { discover: true });
    await this.pipe.send("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: true, flatten: true });
    return first;
  }

  private async firstPage(): Promise<string> {
    const answer = await this.pipe.send("Target.getTargets");
    const first = (answer.targetInfos as TargetInfo[]).find((target) => target.type === "page");
    if (!first) throw new ForesayError("browser-failed", "the browser started with no page");
    return first.targetId;
  }

  onEvent({ method, params: parameters = {} }: CdpMessage): void {
    switch (method) {
      case "Target.attachedToTarget": { this.attached(parameters as unknown as Attached); break; }
      case "Target.targetInfoChanged": { this.changed(parameters.targetInfo as TargetInfo); break; }
      case "Target.detachedFromTarget": { this.detached(parameters.sessionId as string); break; }
      default:
    }
  }

  private attached({ sessionId, targetInfo }: Attached): void {
    if (targetInfo.type === "page") this.opened(sessionId, targetInfo);
    this.tell(sessionId, "Runtime.runIfWaitingForDebugger");
  }

  private opened(sessionId: string, { targetId, url }: TargetInfo): void {
    this.pages.set(targetId, { targetId, sessionId, url });
    if (this.viewport) this.tell(sessionId, "Emulation.setDeviceMetricsOverride", { ...this.viewport, deviceScaleFactor: 1, mobile: false });
    this.tell(sessionId, "Page.enable");
    this.changes();
  }

  /** Sends `method` with `parameters` to the page of `sessionId` and waits for no answer: a page that closes meanwhile gives none. */
  private tell(sessionId: string, method: string, parameters?: object): void {
    void Promise.allSettled([this.pipe.send(method, parameters, sessionId)]);
  }

  private changed({ targetId, url }: TargetInfo): void {
    const page = this.pages.get(targetId);
    if (page) page.url = url;
  }

  private detached(sessionId: string): void {
    const gone = this.targetWhere((target) => this.pages.get(target)?.sessionId === sessionId);
    this.pages.delete(gone);
    this.numbers.delete(gone);
    this.managed.delete(gone);
    this.changes();
  }

  /** The engine's number, `number`, for the page of `target`. */
  numbered(target: string, number: number): void {
    this.numbers.set(target, number);
    this.changes();
  }

  urlOf(number: number): string | null { return this.list().find((page) => page.id === number)?.url ?? null; }

  list(): SessionPage[] {
    const listed: SessionPage[] = [];
    for (const target of this.pages.keys()) {
      const page = this.listing(target);
      if (page) listed.push(page);
    }
    return listed;
  }

  private listing(target: string): SessionPage | null {
    const id = this.numbers.get(target), page = this.pages.get(target);
    return id === undefined || !page ? null : { id, url: page.url, managed: this.managed.has(target) };
  }

  /** Opens a page of Foresay's own and gives its target. */
  async open(): Promise<string> {
    const answer = await this.pipe.send("Target.createTarget", { url: "about:blank" });
    const target = String(answer.targetId);
    this.managed.add(target);
    return target;
  }

  /** Closes the page of `target`, which nobody waits for any longer. */
  async discard(target: string): Promise<void> {
    this.waiting.delete(target);
    this.managed.delete(target);
    await Promise.allSettled([this.pipe.send("Target.closeTarget", { targetId: target })]);
  }

  /** Resolves with the page of `target` once the engine listens in it. */
  listed(target: string): Promise<SessionPage> {
    return new Promise((resolve) => {
      const look = () => {
        const page = this.listing(target);
        if (!page) return;
        this.waiting.delete(target);
        resolve(page);
      };
      this.waiting.set(target, look);
      look();
    });
  }

  private changes(): void {
    for (const look of this.waiting.values()) look();
  }

  /** The pipe's session of the page Foresay may navigate: the one numbered `id`, or else its first. */
  managedSession(id: number | undefined): string {
    const found = this.list().find((page) => page.managed && (id === undefined || page.id === id));
    const sessionId = found && this.sessionOf(this.targetNumbered(found.id));
    if (sessionId) return sessionId;
    throw new ForesayError("not-managed", id === undefined ? "there is no page open that Foresay manages" : `page ${id} is not a page Foresay manages`);
  }

  /** The pipe's session of the page of `target`. */
  sessionOf(target: string): string | undefined { return this.pages.get(target)?.sessionId; }

  private targetNumbered(id: number): string {
    return this.targetWhere((target) => this.numbers.get(target) === id);
  }

  /** The first target `fits` takes, or an empty string where none does. */
  private targetWhere(fits: Fits): string {
    for (const target of this.pages.keys()) if (fits(target)) return target;
    return "";
  }
}
