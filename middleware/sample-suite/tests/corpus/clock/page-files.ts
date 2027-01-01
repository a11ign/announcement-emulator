import type { CDPSession } from "@playwright/test";

import type { Asked, Detached, InStep, LetGo, Navigated, Paused } from "./page-files.types.ts";
import { unlessRefused } from "./unless-refused.ts";

/** What an `EventSource` asks for. The browser calls its request an XHR where it is held, so it is told by this. */
const EVENT_STREAM = "text/event-stream";
/** How long the page's word that it has a file is waited for: of one that another process of the page's reads (a worker, a frame of its own), it never comes. */
export const HEARD_MS = 500;

/**
 * Has a page's files reach it one at a time, in the order it asked for them. Which of two comes first is otherwise the network's and the computer's to say, and a page's scripts run in that order.
 * A file is given once it has come whole, so that no more than its reading is left when its turn comes.
 *
 * A script that asks for the same thing again as soon as it has it (a shop's basket, 18540) would do so without end while the page's time stands: its second answer in one step is given in the next.
 * `rests` is called when that holds the files up, and `nextStep` gives them. Nothing is held up while a script waits for a file where it stands (a synchronous request): the page does nothing until it has it (18705).
 * Nor while the page's own document is on its way.
 */
export class PageFiles {
  /** the walk's: called when a file is first held until the next step */
  rests: LetGo = () => {};
  private asked: Asked[] = [];
  /** the frame of the page itself */
  private mainFrame: string | undefined;
  /** in this step, of what scripts ask for */
  private readonly answered = new Set<string>();
  private isResting = false;
  /** by a request's id, the document it was asked by (`loaderId`), once the network has told of it */
  private readonly askers = new Map<string, string>();
  /** the frames the page has removed: what they asked for ends without a word, and may be heard of after them */
  private readonly gone = new Set<string>();

  private readonly cdp: CDPSession;
  private readonly answerGuardMs: number;
  private readonly inStep: InStep;

  /** The files of the page of `cdp`, held for `answerGuardMs` at most. `inStep`: what a listener does belongs to the step the clock was held in. Playwright looks for the step of a call that is in none through every call before it, which took most of a long page's reading. */
  constructor(cdp: CDPSession, answerGuardMs: number, inStep: InStep) {
    this.cdp = cdp;
    this.answerGuardMs = answerGuardMs;
    this.inStep = inStep;
  }

  /** Holds every request of the page from now on. */
  async start(): Promise<void> {
    this.listen();
    await this.cdp.send("Page.enable");
    const tree = await this.cdp.send("Page.getFrameTree");
    this.mainFrame = tree?.frameTree.frame.id;
    await this.cdp.send("Network.enable");
    await this.cdp.send("Fetch.enable", { patterns: [{ urlPattern: "http*", requestStage: "Request" }, { urlPattern: "http*", requestStage: "Response" }] });
  }

  /** what is still to come, as the run's output names it */
  coming(): string[] {
    return this.asked.map((each) => `${standingOf(each)}: ${each.url}`);
  }

  /** whether a file is held until the next step */
  areHeld(): boolean {
    return this.isResting;
  }

  /** gives what was held */
  nextStep(): void {
    this.answered.clear();
    this.isResting = false;
    this.next();
  }

  private listen(): void {
    this.cdp.on("Page.frameDetached", (event) => this.detached(event));
    this.cdp.on("Network.requestWillBeSent", ({ requestId, loaderId }) => this.askers.set(requestId, loaderId));
    this.cdp.on("Page.frameNavigated", ({ frame }) => this.inStep(() => this.navigated(frame)));
    this.cdp.on("Network.loadingFinished", ({ requestId }) => this.inStep(() => this.over(requestId)));
    this.cdp.on("Network.loadingFailed", ({ requestId }) => this.inStep(() => this.over(requestId)));
    this.cdp.on("Fetch.requestPaused", (event) => this.inStep(() => this.paused(event)));
  }

  /** A frame of the page (`frameId`) is gone, and with it what it asked for. One that goes to another process (the `reason` "swap") is still the page's. */
  private detached({ frameId, reason }: Detached): void {
    if (reason !== "remove") return;
    this.gone.add(frameId);
    const its = this.asked.filter(({ frame }) => frame === frameId);
    for (const each of its) this.inStep(() => this.over(each.id));
  }

  /**
   * The frame `id` shows the document `loaderId`, and what an earlier one asked for is not waited for: of some of it nothing is told ever after, not even that it failed, and its body is never had.
   * First in the queue, such a file held up every file of the new document (18540's `cart.js`, A11-1233).
   * What the new document asks for may be held here before the browser tells of the document, and the network has not told who asked for it then: it is kept.
   */
  private navigated({ id, loaderId }: Navigated["frame"]): void {
    this.drop(this.asked.filter((each) => each.frame === id && !each.isDocument && (this.askers.get(each.id) ?? loaderId) !== loaderId));
  }

  /** Gives the first file, where it is here. */
  private next(): void {
    const [first] = this.asked;
    if (!first?.give || first.given || this.isResting) return;
    if (this.isAskedAgain(first)) this.rest();
    else this.give(first, first.give);
  }

  private isAskedAgain({ again }: Asked): boolean {
    return again !== undefined && this.answered.has(again) && this.asked.every((each) => !each.isWaitedFor);
  }

  private rest(): void {
    this.isResting = true;
    this.rests();
  }

  /** Lets the page have `first`, by `letGo`. */
  private give(first: Asked, letGo: LetGo): void {
    if (first.again) this.answered.add(first.again);
    Object.assign(first, { given: true });
    clearTimeout(first.guard);
    Object.assign(first, { guard: this.guardFor(first.id, HEARD_MS) });
    letGo();
  }

  /** Nothing waits for the file `id` any longer. Where it is held, it is let go: the page would never have it. */
  private over(id: string): void {
    this.drop(this.asked.filter((each) => each.id === id));
  }

  /** Takes all of `ended` out of the queue before the next file is looked at: one that is on its way out must neither be given in its turn nor start a rest. */
  private drop(ended: Asked[]): void {
    this.asked = this.asked.filter((each) => !ended.includes(each));
    for (const each of ended) {
      clearTimeout(each.guard);
      if (!each.given) each.give?.();
    }
    this.next();
  }

  /** A request of the page is held (`event`): before it is sent, or with its answer. */
  private paused(event: Paused): void | Promise<void> {
    const { requestId, networkId, resourceType, responseStatusCode, responseErrorReason } = event;
    if (resourceType === "Ping") return this.answerBeacon(requestId);
    if (!networkId || isEndless(event)) return this.goOn(requestId);
    const isAnswered = responseStatusCode !== undefined || responseErrorReason !== undefined;
    return isAnswered ? this.hold(requestId, networkId) : this.sent(networkId, event);
  }

  /** No page is told how the beacon `requestId` was answered, and its time stands until it is. */
  private answerBeacon(requestId: string): void {
    void unlessRefused(this.cdp.send("Fetch.fulfillRequest", { requestId, responseCode: 204 }));
  }

  /** The file `id` was asked for (`event`), or asked for again after a redirect, in its old place. */
  private sent(id: string, event: Paused): void {
    if (!this.gone.has(event.frameId)) this.note(id, event);
    this.goOn(event.requestId);
  }

  /** Puts the file `id` in its place. A synchronous request (`resourceType`, `request`) is asked for above the others; `frameId` is the frame that asked.
   * The page's own document on its way is waited for like it: while it is held the browser answers nothing of a step, so that the step which would end a rest never does (a second load of 18540, A11-1233).
   * A frame's holds no step up, and a page may load one with every answer it gets: waiting for it would never rest. */
  private note(id: string, { resourceType, request, frameId }: Paused): void {
    if (resourceType === "Document") this.leave(frameId, id);
    const isPageItself = resourceType === "Document" && frameId === this.mainFrame;
    const isWaitedFor = isPageItself || (resourceType === "XHR" && request.initialPriority === "VeryHigh");
    const known = this.asked.find((each) => each.id === id);
    if (known) this.askedOnceMore(known);
    else this.asked.push({ id, again: askedAgainAs(resourceType, request.url), isWaitedFor, url: `${resourceType} ${request.url}`, frame: frameId, isDocument: resourceType === "Document", given: false, guard: this.guardFor(id, this.answerGuardMs) });
    if (isWaitedFor) this.holdNothing();
  }

  /** After a redirect the file `known` is to come again, and is waited for as long as it was at first: its redirect, once given, was waited for `HEARD_MS` only. */
  private askedOnceMore(known: Asked): void {
    clearTimeout(known.guard);
    Object.assign(known, { give: undefined, given: false, guard: this.guardFor(known.id, this.answerGuardMs) });
  }

  /** Gives the file `id` up after `ms`. */
  private guardFor(id: string, ms: number): NodeJS.Timeout {
    return setTimeout(() => this.over(id), ms);
  }

  private holdNothing(): void {
    if (!this.isResting) return;
    this.isResting = false;
    this.next();
  }

  /** A frame goes to one document at a time: `frameId` has left any but `id`, of whose end nothing is told. */
  private leave(frameId: string, id: string): void {
    const left = this.asked.find((each) => each.isDocument && each.frame === frameId && each.id !== id);
    if (left) this.over(left.id);
  }

  /** The answer to the file `id` is held until its turn; `requestId` lets it go. The browser holds its body from here on; a redirect and an error have none. */
  private async hold(requestId: string, id: string): Promise<void> {
    const known = this.asked.find((each) => each.id === id);
    if (!known) return this.goOn(requestId);
    await unlessRefused(this.cdp.send("Fetch.getResponseBody", { requestId }));
    if (!this.asked.includes(known)) return this.goOn(requestId);
    known.give = () => this.goOn(requestId);
    this.next();
  }

  private goOn(requestId: string): void {
    void unlessRefused(this.cdp.send("Fetch.continueRequest", { requestId }));
  }
}

/** Whether the `request` may go on for as long as the page stands, so that nothing waits for its end: by its `resourceType` media, and an event stream. A `WebSocket` is never held here. */
function isEndless({ resourceType, request }: Paused): boolean {
  return resourceType === "Media" || request.headers.Accept === EVENT_STREAM;
}

function standingOf({ give, given }: Asked): string {
  if (given) return "given";
  return give ? "here, waits for those before it" : "not here";
}

/** What a script's request for `url` is taken for the same thing as: a request of its `resourceType` only. */
function askedAgainAs(resourceType: string, url: string): string | undefined {
  return ["XHR", "Fetch"].includes(resourceType) ? url.split(/[?#]/, 1)[0] : undefined;
}
