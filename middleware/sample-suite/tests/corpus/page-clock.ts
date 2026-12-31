import { AsyncLocalStorage } from "node:async_hooks";
import net from "node:net";
import process from "node:process";
import { createInterface } from "node:readline";
import { test as base, type BrowserContext, type CDPSession, type Page, type Response } from "@playwright/test";

// The page's clock in the walk's hand (A11-228). A page goes on by itself while a walk reads it: on a busy computer more of its timers have run, and more or fewer of its frames were drawn, by the time a key is pressed,
// and it says something else. Here its time stands still but where the walk waits: it then moves STEP_MS at a time, the page is drawn once, and the walk waits until Foresay has heard and read all there is
// (runtime/page_clock.py). An agreement run's only, and only where it is asked for.
export const pageClockHeld = process.env.AE_PAGE_CLOCK === "1";
/** What the browser is launched with where the walk draws the frames: base.config.ts.
 * Animated images stand still (`imageAnimationPolicy` 2): a frame asked for while the next picture of one is still being drawn is now and then never answered (18139: 5 reads of 15). What a picture shows is no word of NVDA's. */
export const DRAWN_BY_THE_WALK = ["--deterministic-mode", "--enable-begin-frame-control", "--run-all-compositor-stages-before-draw", "--blink-settings=imageAnimationPolicy=2"];
export const STEP_MS = 50;
const STEP_GUARD_MS = 60_000;      // a step the browser never ends (a file that never comes): the page's time is then moved without waiting for its files
const LOAD_LIMIT_MS = 30_000;      // Playwright's own limit of a `goto`, here of the page's time: a busy computer is no reason to give a page up
type Policy = "advance" | "pauseIfNetworkFetchesPending";

type Clock = { page: Page; cdp: CDPSession; began: number; ticks: number; now: number; policy: Policy; foresay: Foresay | undefined; isMoving: boolean; waits: Set<() => void>; files: Files };
const clocks = new WeakMap<BrowserContext, Clock>();      // one a context: earlier_probes.mjs reads many pages at once
const clockOf = (page: Page) => clocks.get(page.context());
/** The time the walk of `page` goes by: the page's where its clock is held. */
export const now = (page: Page): number => clockOf(page)?.now ?? Date.now();

/** The browser's own name for `context`. Playwright does not tell it: with others open, a page of it is asked. */
async function idOf(context: BrowserContext, browser: CDPSession): Promise<string> {
  const { browserContextIds } = await browser.send("Target.getBrowserContexts");
  if (browserContextIds.length === 1) return browserContextIds[0]!;
  const page = await context.newPage();
  const { targetInfo } = await (await context.newCDPSession(page)).send("Target.getTargetInfo");
  await page.close();
  return targetInfo.browserContextId!;
}

const READS_IN_A_ROW = 10_000;
/**
 * In the page: has its time go on, by a millisecond for each further look at the clock, where a script has looked this many times and found it standing. The browser moves the time between two tasks and never within
 * one, so a script that looks at the clock until some time has passed would not end. Counted in looks, it is the same in every reading; what was added is taken off as the browser's own time goes on, so that it never goes back.
 */
function letWaitingScriptsEnd(readsInARow: number): void {
  const page = performance.now.bind(performance);
  const date = Date.now.bind(Date);
  let last = 0;
  let reads = 0;
  let ahead = 0;
  const look = () => {
    const at = page();
    if (at !== last) {
      ahead = Math.max(0, ahead - (at - last));
      reads = 0;
    }
    last = at;
    reads += 1;
    if (reads > readsInARow) ahead += 1;
    return ahead;
  };
  performance.now = () => page() + look();
  let told = 0;
  Date.now = () => (told = Math.max(told, date() + Math.floor(look())));      // both parts are whole, and what is taken off is not
  window.Date = new Proxy(Date, { construct: (target, given, asked) => Reflect.construct(target, given.length ? given : [Date.now()], asked) as object });
}

/** A page whose frames are drawn when they are asked for: only a target made for it can be, and Playwright makes none. */
export async function drawnPage(context: BrowserContext): Promise<Page> {
  const browser = await context.browser()!.newBrowserCDPSession();
  const browserContextId = await idOf(context, browser);
  const made = context.waitForEvent("page");
  await browser.send("Target.createTarget", { url: "about:blank", browserContextId, enableBeginFrameControl: true });
  const page = await made;
  await browser.detach();
  await page.addInitScript(letWaitingScriptsEnd, READS_IN_A_ROW);
  return page;
}
export const newPage = (context: BrowserContext): Promise<Page> => (pageClockHeld ? drawnPage(context) : context.newPage());
export const test = pageClockHeld ? base.extend({ page: async ({ context }, use) => { await use(await drawnPage(context)); } }) : base;

type Foresay = { tell: (now: number | null) => Promise<void>; end: () => void };
function reachForesay(mark: string): Promise<Foresay> {
  return new Promise((resolve, reject) => {
    const socket = net.connect(`/tmp/ae-clock-${mark}.sock`);
    const waiting: Array<() => void> = [];
    socket.once("error", reject);
    createInterface({ input: socket }).on("line", () => waiting.shift()?.());
    socket.once("connect", () => resolve({ tell: (at) => new Promise((done) => { waiting.push(done); socket.write(`${JSON.stringify({ now: at })}\n`); }), end: () => socket.destroy() }));
  });
}

// What may go on for as long as the page stands: nothing waits for its end.
const ENDLESS = new Set(["EventSource", "Media", "WebSocket"]);
const ANSWER_GUARD_MS = 90_000;      // a file that never comes whole holds up those after it no longer; after STEP_GUARD_MS, which tells of it
const HEARD_MS = 500;      // how long the page's word that it has a file is waited for: of one that another process of the page's reads (a worker, a frame of its own), it never comes
/**
 * `coming` tells the files that are still to come. A script that asks for the same thing again as soon as it has it (a shop's basket, 18540) would do so without end while the page's time stands:
 * its second answer in one step is given in the next. `rests` is called when that holds the files up, and `nextStep` gives them.
 * Nothing is held up while a script waits for a file where it stands (a synchronous request): the page does nothing until it has it (18705).
 */
type Files = { coming: () => string[]; areHeld: () => boolean; rests: () => void; nextStep: () => void };
type Asked = { id: string; again: string | undefined; isWaitedFor: boolean; url: string; frame: string; isDocument: boolean; give?: () => void; given: boolean; guard: NodeJS.Timeout };

/**
 * Has the page's files reach it one at a time, in the order it asked for them. Which of two comes first is otherwise the network's and the computer's to say, and a page's scripts run in that order.
 * A file is given once it has come whole, so that no more than its reading is left when its turn comes. Gives what tells the files that are still to come.
 */
async function giveInOrder(cdp: CDPSession): Promise<Files> {
  let asked: Asked[] = [];
  const answered = new Set<string>();      // in this step, of what scripts ask for
  let isResting = false;
  const gone = new Set<string>();      // the frames the page has removed: what they asked for ends without a word, and may be heard of after them
  const next = () => {
    const [first] = asked;
    if (!first?.give || first.given || isResting) return;
    if (first.again && answered.has(first.again) && !asked.some((each) => each.isWaitedFor)) {
      isResting = true;
      return files.rests();
    }
    if (first.again) answered.add(first.again);
    first.given = true;
    clearTimeout(first.guard);
    first.guard = setTimeout(() => over(first.id), HEARD_MS);
    first.give();
  };
  const holdNothing = () => {
    if (!isResting) return;
    isResting = false;
    next();
  };
  const over = (id: string) => {
    const ended = asked.find((each) => each.id === id);
    asked = asked.filter((each) => each.id !== id);
    clearTimeout(ended?.guard);
    if (!ended?.given) ended?.give?.();      // what is held and never let go keeps its connection, of which the browser has six for a server: the page's next files would never be asked for
    next();
  };
  const goOn = (requestId: string) => void cdp.send("Fetch.continueRequest", { requestId }).catch(() => {});      // a request the page has given up is over by itself
  // What a listener does belongs to the step this was called in: Playwright looks for the step of a call that is in none through every call before it, which took most of a long page's reading.
  const inStep = AsyncLocalStorage.snapshot();
  cdp.on("Page.frameDetached", ({ frameId, reason }) => {
    if (reason !== "remove") return;      // a frame that goes to another process ("swap") is still the page's
    gone.add(frameId);
    for (const each of asked.filter(({ frame }) => frame === frameId)) inStep(over, each.id);
  });
  cdp.on("Network.loadingFinished", ({ requestId }) => inStep(over, requestId));
  cdp.on("Network.loadingFailed", ({ requestId }) => inStep(over, requestId));
  type Paused = Parameters<Parameters<typeof cdp.on<"Fetch.requestPaused">>[1]>[0];
  const paused = async ({ requestId, networkId, resourceType, responseStatusCode, responseErrorReason, request, frameId }: Paused) => {
    const isAnswered = responseStatusCode !== undefined || responseErrorReason !== undefined;
    if (resourceType === "Ping") return void cdp.send("Fetch.fulfillRequest", { requestId, responseCode: 204 }).catch(() => {});      // a beacon: no page is told how it was answered, and its time stands until it is
    if (!networkId || ENDLESS.has(resourceType)) return goOn(requestId);
    const known = asked.find((each) => each.id === networkId);
    if (!isAnswered) {      // asked for, or asked for again after a redirect, in its old place
      if (gone.has(frameId)) return goOn(requestId);
      const left = asked.find((each) => each.isDocument && each.frame === frameId && each.id !== networkId);      // a frame goes to one document at a time: it has left this one, of whose end nothing is told
      if (resourceType === "Document" && left) over(left.id);
      const isWaitedFor = resourceType === "XHR" && request.initialPriority === "VeryHigh";      // what tells a synchronous one, which is asked for above the others
      if (known) Object.assign(known, { give: undefined, given: false });
      else asked.push({ id: networkId, again: ["XHR", "Fetch"].includes(resourceType) ? request.url.split(/[?#]/)[0] : undefined, isWaitedFor, url: `${resourceType} ${request.url}`, frame: frameId, isDocument: resourceType === "Document", given: false, guard: setTimeout(() => over(networkId), ANSWER_GUARD_MS) });
      if (isWaitedFor) holdNothing();
      return goOn(requestId);
    }
    if (!known) return goOn(requestId);
    await cdp.send("Fetch.getResponseBody", { requestId }).catch(() => {});      // the browser holds it from here on; a redirect and an error have none
    if (!asked.includes(known)) return goOn(requestId);
    known.give = () => goOn(requestId);
    next();
  };
  cdp.on("Fetch.requestPaused", (event) => inStep(paused, event));
  await cdp.send("Page.enable");
  await cdp.send("Network.enable");
  await cdp.send("Fetch.enable", { patterns: [{ urlPattern: "http*", requestStage: "Request" }, { urlPattern: "http*", requestStage: "Response" }] });
  const files: Files = { coming: () => asked.map(({ url, give, given }) => `${given ? "given" : give ? "here, waits for those before it" : "not here"}: ${url}`), areHeld: () => isResting, rests: () => {}, nextStep: () => { answered.clear(); isResting = false; next(); } };
  return files;
}

let drawing: Promise<unknown> = Promise.resolve();
/** Draws once every other page of this process has been drawn: Chromium's graphics process ends itself where two frames overlap ("Got overlapping IssueExternalBeginFrame"). */
function inTurn(draw: () => Promise<unknown>): Promise<unknown> {
  const drawn = drawing.then(draw);
  drawing = drawn.catch(() => {});      // its own page's to tell
  return drawn;
}

/** Moves the page's time on by STEP_MS, and draws it. Its time stands still while a file it has asked for is on its way, until a step met one that never came. */
async function step(clock: Clock): Promise<void> {
  const { cdp, policy } = clock;
  const before = Date.now();
  let guard: NodeJS.Timeout | undefined;
  let isOver = false;
  const ended = new Promise<boolean>((resolve) => { cdp.once("Emulation.virtualTimeBudgetExpired", () => resolve(true)); guard = setTimeout(() => resolve(false), STEP_GUARD_MS); }).finally(() => { isOver = true; });
  // Without a budget of its own, which would be a second one beside the step's: its end would then end the next step too early.
  const goOn = async (isNeeded: () => boolean) => {      // the rest of this step, whatever the page still waits for
    const answer = await cdp.send("Runtime.evaluate", { expression: "0" }).catch(() => undefined);      // answered once the page's scripts have ended
    if (!isOver && answer && isNeeded()) await cdp.send("Emulation.setVirtualTimePolicy", { policy: "advance", maxVirtualTimeTaskStarvationCount: 100_000 }).catch(() => {});
  };
  clock.files.rests = () => void goOn(clock.files.areHeld);
  await cdp.send("Emulation.setVirtualTimePolicy", { policy, budget: STEP_MS, maxVirtualTimeTaskStarvationCount: 100_000 });
  clock.files.nextStep();
  // the end of a file that failed is told only as the page's time goes on, which waits for it: with every file given and the page at rest, this step's does not
  const isAllGiven = () => !clock.files.coming().length;
  const given = setInterval(() => { if (isAllGiven()) void goOn(isAllGiven); }, HEARD_MS);
  const done = await ended;
  clearInterval(given);
  clearTimeout(guard);
  if (!done) {
    clock.policy = "advance";
    console.log(`page-clock: a step of ${clock.page.url()} did not end in ${STEP_GUARD_MS} ms, and its time goes on without the files it waits for:\n  ${clock.files.coming().join("\n  ") || "none"}`);
  }
  clock.now += STEP_MS;
  await inTurn(() => cdp.send("HeadlessExperimental.beginFrame", { frameTimeTicks: clock.ticks + (clock.now - clock.began), interval: STEP_MS }));
  const stepped = Date.now();
  await clock.foresay?.tell(clock.now);
  if (process.env.AE_CLOCK_LOG) console.log(`CLOCK ${policy} ${clock.now} step ${stepped - before} ms, Foresay ${Date.now() - stepped} ms`);
}

async function wait(clock: Clock, ms: number): Promise<void> {
  const until = clock.now + ms;
  if (clock.isMoving) return new Promise((resolve) => {      // `during` moves the page's time, and a wait of the work it is for only waits for it
    const look = () => { if (clock.now >= until) { clock.waits.delete(look); resolve(); } };
    clock.waits.add(look);
  });
  await clock.foresay?.tell(clock.now);      // what the walk did since its last wait (a key, a scroll) is heard and read before the page's time goes on
  while (clock.now < until) await step(clock);
}

/** Holds the page's clock from now on, and has Foresay go by it. */
async function hold(page: Page): Promise<Clock> {
  const earlier = clockOf(page);
  if (earlier?.page === page) return earlier;
  const run = process.env.ANNOUNCEMENT_EMULATOR_RUN;
  const foresay = earlier?.foresay ?? (run ? await reachForesay((JSON.parse(run) as { marks: string[] }).marks[base.info().parallelIndex]!) : undefined);
  const start = Math.ceil(Math.max(Date.now(), earlier?.now ?? 0) / 1000) * 1000;      // a whole second: a fraction of one is rounded in the runtime's sums, and by which way it is could say whether a wait is over
  const clock: Clock = { page, cdp: await page.context().newCDPSession(page), began: start, ticks: 0, now: start, policy: "pauseIfNetworkFetchesPending", foresay, isMoving: false, waits: new Set(), files: { coming: () => [], areHeld: () => false, rests: () => {}, nextStep: () => {} } };
  clocks.set(page.context(), clock);
  // a frame is dated on the page's own time: a script compares requestAnimationFrame's time with performance.now()
  clock.ticks = (await clock.cdp.send("Emulation.setVirtualTimePolicy", { policy: "pause", initialVirtualTime: start / 1000 })).virtualTimeTicksBase;
  clock.files = await giveInOrder(clock.cdp);
  page.waitForTimeout = (ms) => wait(clock, ms);
  return clock;
}

/** What `work` gives, with the page's time going on until it is done, for `limitMs` of it at most: for work that waits for the page. */
export async function during<T>(page: Page, work: Promise<T>, limitMs = Infinity): Promise<T> {
  const clock = clockOf(page);
  if (!clock) return work;
  let over = false;
  const done = work.finally(() => { over = true; });
  done.catch(() => {});      // thrown below, once the step it failed in has ended
  await clock.foresay?.tell(clock.now);
  const until = clock.now + limitMs;
  clock.isMoving = true;
  try {
    while (!over) {
      if (clock.now >= until) throw new Error(`${page.url()} was not done in ${limitMs} ms of its own time`);
      await step(clock);
      for (const look of [...clock.waits]) look();
    }
  } finally {
    clock.isMoving = false;
    clock.waits.clear();
  }
  return done;
}

/** Opens `address` with the page's clock held from before its first byte. It goes on until the page has loaded. */
export async function gotoHeld(page: Page, address: string): Promise<Response | null> {
  (await hold(page)).policy = "pauseIfNetworkFetchesPending";
  return during(page, page.goto(address, { waitUntil: "load", timeout: 0 }), LOAD_LIMIT_MS);
}

/** The real time again, for what comes after the test. */
export async function letGo(context: BrowserContext): Promise<void> {
  const foresay = clocks.get(context)?.foresay;
  clocks.delete(context);
  await foresay?.tell(null);
  foresay?.end();
}
