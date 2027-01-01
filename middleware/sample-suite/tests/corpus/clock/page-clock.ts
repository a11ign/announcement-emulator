import { AsyncLocalStorage } from "node:async_hooks";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";

import { type BrowserContext, type CDPSession, type Page, type Response, test as base } from "@playwright/test";

import { drawnPage } from "./drawn-page.ts";
import { reachForesay } from "./foresay-clock.ts";
import type { Foresay } from "./foresay-clock.types.ts";
import type { ClockGiven, Drawing, Fixtures, HeldBounds, IsStillNeeded, Limit, Marks, Policy, Tracked, Use, Wake } from "./page-clock.types.ts";
import { HEARD_MS, PageFiles } from "./page-files.ts";
import { unlessRefused } from "./unless-refused.ts";
import { after, track } from "./work.ts";

/**
 * The page's clock in the walk's hand (A11-228). A page goes on by itself while a walk reads it: on a busy computer more of its timers have run, and more or fewer of its frames were drawn, by the time a key is pressed,
 * and it says something else. Here its time stands still but where the walk waits: it then moves STEP_MS at a time, the page is drawn once, and the walk waits until Foresay has heard and read all there is
 * (runtime/page_clock.py). An agreement run's only, and only where it is asked for.
 */
export const isPageClockHeld = process.env.AE_PAGE_CLOCK === "1";
/**
 * What the browser is launched with where the walk draws the frames: base.config.ts.
 * Animated images stand still (`imageAnimationPolicy` 2): a frame asked for while the next picture of one is still being drawn is now and then never answered (18139: 5 reads of 15). What a picture shows is no word of NVDA's.
 */
export const DRAWN_BY_THE_WALK = ["--deterministic-mode", "--enable-begin-frame-control", "--run-all-compositor-stages-before-draw", "--blink-settings=imageAnimationPolicy=2"];
export const STEP_MS = 50;
const STEP_GUARD_MS = 60_000;
/** after STEP_GUARD_MS, which tells of the file */
const ANSWER_GUARD_MS = 90_000;
/** Playwright's own limit of a `goto`, here of the page's time: a busy computer is no reason to give a page up */
const LOAD_LIMIT_MS = 30_000;
/** a wait for the computer's clock at least this long is named in the run's output: it counts against the test's time */
const WAIT_TOLD_MS = 1000;
const DEFAULT_BOUNDS: Required<HeldBounds> = { stepGuardMs: STEP_GUARD_MS, answerGuardMs: ANSWER_GUARD_MS, loadLimitMs: LOAD_LIMIT_MS };

/** one a context: earlier_probes.mjs reads many pages at once */
const clocks = new WeakMap<BrowserContext, PageClock>();
const clockOf = (page: Page) => clocks.get(page.context());
/** The time the walk of `page` goes by: the page's where its clock is held. */
export const now = (page: Page): number => clockOf(page)?.now ?? Date.now();

/** A new page of `context`: one the walk draws where it holds the clock. */
export const newPage = (context: BrowserContext): Promise<Page> => (isPageClockHeld ? drawnPage(context) : context.newPage());
export const test = isPageClockHeld ? base.extend({ page: giveDrawnPage }) : base;

/** Gives a test a page of its `context` that the walk draws, by `use`. */
async function giveDrawnPage({ context }: Fixtures, use: Use): Promise<void> {
  const page = await drawnPage(context);
  await use(page);
}

/** Opens `address` in `page` with the page's clock held from before its first byte, and `bounds` for what may never come. The clock goes on until the page has loaded. */
export async function gotoHeld(page: Page, address: string, bounds: HeldBounds = {}): Promise<Response | null> {
  const clock = await hold(page, bounds);
  return clock.load(address);
}

/** What `work` gives, with the time of `page` going on until it is done, for `limitMs` of it at most: for work that waits for the page. */
export async function during<T>(page: Page, work: Promise<T>, limitMs = Infinity): Promise<T> {
  const clock = clockOf(page);
  return clock ? clock.during(work, limitMs) : work;
}

/** The real time again, for what comes after the test of `context`. A runtime that has gone has no time to be given back. */
export async function letGo(context: BrowserContext): Promise<void> {
  const foresay = clocks.get(context)?.foresay;
  clocks.delete(context);
  if (foresay) await unlessRefused(foresay.tell(null));
  foresay?.end();
}

/** Holds the clock of `page` from now on, with `bounds`, and has Foresay go by it. A second load of the page keeps its clock; a new page of the context starts no earlier, and keeps the connection to Foresay. */
async function hold(page: Page, bounds: HeldBounds): Promise<PageClock> {
  const earlier = clockOf(page);
  if (earlier?.page === page) return earlier;
  const foresay = earlier?.foresay ?? (await foresayOfThisWorker());
  const cdp = await page.context().newCDPSession(page);
  const start = wholeSecondFrom(Math.max(Date.now(), earlier?.now ?? 0));
  const clock = new PageClock({ page, cdp, foresay, start, bounds: { ...DEFAULT_BOUNDS, ...bounds } });
  clocks.set(page.context(), clock);
  await clock.start();
  return clock;
}

/** Foresay's socket for the worker this runs in, where the run has Foresay. */
async function foresayOfThisWorker(): Promise<Foresay | undefined> {
  const run = process.env.ANNOUNCEMENT_EMULATOR_RUN;
  return run ? reachForesay(markOfThisWorker(run)) : undefined;
}

const markOfThisWorker = (run: string) => (JSON.parse(run) as Marks).marks[base.info().parallelIndex] as string;

/** The first whole second at or after `ms`: a fraction of one is rounded in the runtime's sums, and by which way it is could say whether a wait is over. */
const wholeSecondFrom = (ms: number) => Math.ceil(ms / 1000) * 1000;

/** the frame asked for last, by any page of this process */
const drawing: Drawing = { last: Promise.resolve() };

/** The clock of one page: its time, and what moves it. */
class PageClock {
  readonly page: Page;
  readonly foresay: Foresay | undefined;
  private time: number;
  private readonly cdp: CDPSession;
  private readonly began: number;
  private readonly bounds: Required<HeldBounds>;
  private readonly files: PageFiles;
  private ticks = 0;
  private policy: Policy = "pauseIfNetworkFetchesPending";
  private isMoving = false;
  private goneOn: Promise<unknown> = Promise.resolve();
  /** the waits of the work that `during` moves the time for */
  private readonly waits = new Set<Wake>();

  /** the page's time */
  get now(): number {
    return this.time;
  }

  /** `given`: the `page`, its `cdp` session, `foresay`, the time it is at the `start`, and the `bounds`. */
  constructor(given: ClockGiven) {
    this.page = given.page;
    this.cdp = given.cdp;
    this.foresay = given.foresay;
    this.time = given.start;
    this.began = given.start;
    this.bounds = given.bounds;
    this.files = new PageFiles(given.cdp, given.bounds.answerGuardMs, AsyncLocalStorage.snapshot());
  }

  /** Stops the page's time. A frame is then dated on the page's own time: a script compares requestAnimationFrame's time with performance.now(). */
  async start(): Promise<void> {
    const { virtualTimeTicksBase } = await this.cdp.send("Emulation.setVirtualTimePolicy", { policy: "pause", initialVirtualTime: this.began / 1000 });
    this.ticks = virtualTimeTicksBase;
    await this.files.start();
    Object.assign(this.page, { waitForTimeout: (ms: number) => this.wait(ms) });
  }

  /** Opens `address`, waiting for its files, with the page's time going on until it has loaded. The page's own time starts at 0. */
  async load(address: string): Promise<Response | null> {
    await this.leaveWhatNeverCame();
    await this.letTheComputerPass(address);
    this.policy = "pauseIfNetworkFetchesPending";
    return this.during(this.page.goto(address, { waitUntil: "load", timeout: 0 }), this.bounds.loadLimitMs);
  }

  /** Stops what the document about to be left still waits for, which is what the clock gave up: while it is on its way time stands, the navigation away never ends, and the next step is never answered. */
  private async leaveWhatNeverCame(): Promise<void> {
    if (this.files.coming().length > 0) await unlessRefused(this.page.evaluate(() => globalThis.stop()));
  }

  /**
   * Waits, by the computer's own timer and not by `page.waitForTimeout`, which moves the held time, until the computer's time has passed the held time (A11-1225), before the load of `address`. Chromium dates a navigation Playwright asks for by the computer's clock, and the page counts its own time from that date:
   * where the held time is ahead, `performance.now()` starts that far on, which is another number in every reading. The held time is on the scale of Node's `hrtime`: both are the computer's monotonic clock.
   */
  private async letTheComputerPass(address: string): Promise<void> {
    const held = this.ticks + (this.now - this.began);
    const ahead = () => held - Number(process.hrtime.bigint()) / 1e6;
    if (ahead() >= WAIT_TOLD_MS) console.log(`page-clock: the load of ${address} waits ${Math.round(ahead())} ms for the computer's clock`);
    while (ahead() >= 0) await sleep(Math.ceil(ahead()) + 1);
  }

  /** Moves the page's time until `work` is done, for `limitMs` at most, and wakes the waits of the work as it goes. */
  async during<T>(work: Promise<T>, limitMs: number): Promise<T> {
    const tracked = track(work);
    void unlessRefused(tracked.done);
    this.isMoving = true;
    await this.stepThenStop(tracked, { until: this.now + limitMs, ms: limitMs });
    return tracked.done;
  }

  /** Lets `ms` of the page's time pass. What the walk did since its last wait (a key, a scroll) is heard and read before the page's time goes on. */
  private async wait(ms: number): Promise<void> {
    const until = this.now + ms;
    if (this.isMoving) return this.reached(until);
    await this.foresay?.tell(this.now);
    await this.stepUntil(until);
  }

  /** Where `during` moves the page's time, a wait of the work it is for only waits until the time is `until`. */
  private reached(until: number): Promise<void> {
    return new Promise((resolve) => {
      const look = () => {
        if (this.now < until) return;
        this.waits.delete(look);
        resolve();
      };
      this.waits.add(look);
    });
  }

  private async stepUntil(until: number): Promise<void> {
    while (this.now < until) await this.step();
  }

  private async stepThenStop(tracked: Tracked<unknown>, limit: Limit): Promise<void> {
    try {
      await this.foresay?.tell(this.now);
      await this.stepWhileNotOver(tracked, limit);
    } finally {
      this.stopMoving();
    }
  }

  /** One step after another until the `tracked` work is over; fails at `limit`. */
  private async stepWhileNotOver(tracked: Tracked<unknown>, limit: Limit): Promise<void> {
    while (!tracked.isOver()) await this.stepWithin(limit);
  }

  private async stepWithin({ until, ms }: Limit): Promise<void> {
    if (this.now >= until) throw new Error(`${this.page.url()} was not done in ${ms} ms of its own time`);
    await this.step();
    for (const look of this.waits) look();
  }

  private stopMoving(): void {
    this.isMoving = false;
    this.waits.clear();
  }

  /** Moves the page's time on by STEP_MS, and draws it. Its time stands still while a file it has asked for is on its way, until a step met one that never came. */
  private async step(): Promise<void> {
    const ending = track(this.budgetExpired());
    this.files.rests = () => void this.goOn(ending, () => this.files.areHeld());
    await this.cdp.send("Emulation.setVirtualTimePolicy", { policy: this.policy, budget: STEP_MS, maxVirtualTimeTaskStarvationCount: 100_000 });
    this.files.nextStep();
    await this.seeOut(ending);
    this.time += STEP_MS;
    await this.draw();
    await this.foresay?.tell(this.now);
  }

  /** Whether the browser ended the step before its guard. */
  private async budgetExpired(): Promise<boolean> {
    let guard: NodeJS.Timeout | undefined;
    const isExpired = await new Promise<boolean>((resolve) => {
      this.cdp.once("Emulation.virtualTimeBudgetExpired", () => resolve(true));
      guard = setTimeout(() => resolve(false), this.bounds.stepGuardMs);
    });
    clearTimeout(guard);
    return isExpired;
  }

  /** Waits for the end of the step `ending`. The end of a file that failed is told only as the page's time goes on, which waits for it: with every file given and the page at rest, the step does not wait. */
  private async seeOut(ending: Tracked<boolean>): Promise<void> {
    const isAllGiven = () => this.files.coming().length === 0;
    const watch = setInterval(() => { if (isAllGiven()) void this.goOn(ending, isAllGiven); }, HEARD_MS);
    const isEnded = await ending.done;
    clearInterval(watch);
    if (!isEnded) this.giveUpOnTheFiles();
  }

  /** `goOnAlone` of `ending` and `isStillNeeded`, one call at a time (`goneOn` is the last): of two at once, the second's `advance` could follow the step's end, which the first's had brought about. */
  private goOn(ending: Tracked<boolean>, isStillNeeded: IsStillNeeded): Promise<void> {
    const gone = after(this.goneOn, () => this.goOnAlone(ending, isStillNeeded));
    this.goneOn = unlessRefused(gone);
    return gone;
  }

  /**
   * The rest of the step `ending`, whatever the page still waits for, where `isStillNeeded` once its scripts have ended.
   * Without a budget of its own, which would be a second one beside the step's: its end would then end the next step too early.
   * The page's time is stopped first (A11-1227): the step can end on its own while this is on its way, and time with no budget then ran on for hours, past the dates of the frames drawn next. A stopped step cannot end, and keeps its budget:
   * one not over once the stop is answered is not over when the `advance` arrives. So the `advance` then follows, needed or not: nothing else moves a stopped step.
   */
  private async goOnAlone(ending: Tracked<boolean>, isStillNeeded: IsStillNeeded): Promise<void> {
    const isAnswered = await unlessRefused(this.cdp.send("Runtime.evaluate", { expression: "0" }));
    if (!isAnswered || ending.isOver() || !isStillNeeded()) return;
    const isStopped = await unlessRefused(this.cdp.send("Emulation.setVirtualTimePolicy", { policy: "pause" }));
    if (!isStopped || ending.isOver()) return;
    await unlessRefused(this.cdp.send("Emulation.setVirtualTimePolicy", { policy: "advance", maxVirtualTimeTaskStarvationCount: 100_000 }));
  }

  /** A file that never comes is named in the run's output, and the page's time goes on without waiting. */
  private giveUpOnTheFiles(): void {
    this.policy = "advance";
    console.log(`page-clock: a step of ${this.page.url()} did not end in ${this.bounds.stepGuardMs} ms, and its time goes on without the files it waits for:\n  ${this.files.coming().join("\n  ") || "none"}`);
  }

  /** Draws the page once every other page of this process has been drawn: Chromium's graphics process ends itself where two frames overlap ("Got overlapping IssueExternalBeginFrame"). */
  private async draw(): Promise<void> {
    const drawn = after(drawing.last, () => this.cdp.send("HeadlessExperimental.beginFrame", { frameTimeTicks: this.ticks + (this.now - this.began), interval: STEP_MS }));
    drawing.last = unlessRefused(drawn);
    await drawn;
  }
}
