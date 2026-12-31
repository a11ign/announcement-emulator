import net from "node:net";
import process from "node:process";
import { createInterface } from "node:readline";
import { test as base, type BrowserContext, type CDPSession, type Page, type Response } from "@playwright/test";

// The page's clock in the walk's hand (A11-228). A page goes on by itself while a walk reads it: on a busy computer more of its timers have run, and more or fewer of its frames were drawn, by the time a key is pressed,
// and it says something else. Here its time stands still but where the walk waits: it then moves STEP_MS at a time, the page is drawn once, and the walk waits until Foresay has heard and read all there is
// (runtime/page_clock.py). An agreement run's only, and only where it is asked for.
export const pageClockHeld = process.env.AE_PAGE_CLOCK === "1";
/** What the browser is launched with where the walk draws the frames: base.config.ts. */
export const DRAWN_BY_THE_WALK = ["--deterministic-mode", "--enable-begin-frame-control", "--run-all-compositor-stages-before-draw"];
export const STEP_MS = 50;
const STEP_GUARD_MS = 20_000;      // a step the browser never ends (a file that never comes): the page's time is then moved without waiting for its files
const FIRST_FRAME_MS = 1000;      // the compositor's clock as the page opens
type Policy = "advance" | "pauseIfNetworkFetchesPending";

let held: { page: Page; cdp: CDPSession; began: number; now: number; policy: Policy; foresay: Foresay | undefined } | undefined;
/** The time the walk goes by: the page's where its clock is held. */
export const now = (): number => held?.now ?? Date.now();

/** A page whose frames are drawn when they are asked for: only a target made for it can be, and Playwright makes none. */
export async function drawnPage(context: BrowserContext): Promise<Page> {
  const browser = await context.browser()!.newBrowserCDPSession();
  const { browserContextIds } = await browser.send("Target.getBrowserContexts");
  const made = context.waitForEvent("page");
  await browser.send("Target.createTarget", { url: "about:blank", browserContextId: browserContextIds.at(-1), enableBeginFrameControl: true });
  const page = await made;
  await browser.detach();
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
const ENDLESS = new Set(["EventSource", "Media", "WebSocket", "Ping"]);
const ANSWER_GUARD_MS = 20_000;      // a file whose answer never comes holds up those after it no longer
type Asked = { id: string; give?: () => void; given: boolean; guard: NodeJS.Timeout };

/** Has the page's files reach it one at a time, in the order it asked for them. Which of two comes first is otherwise the network's and the computer's to say, and a page's scripts run in that order. */
async function giveInOrder(cdp: CDPSession): Promise<void> {
  let asked: Asked[] = [];
  const next = () => {
    const [first] = asked;
    if (!first?.give || first.given) return;
    first.given = true;
    first.give();
  };
  const over = (id: string) => {
    clearTimeout(asked.find((each) => each.id === id)?.guard);
    asked = asked.filter((each) => each.id !== id);
    next();
  };
  const goOn = (requestId: string) => void cdp.send("Fetch.continueRequest", { requestId }).catch(() => {});      // a request the page has given up is over by itself
  cdp.on("Network.loadingFinished", ({ requestId }) => over(requestId));
  cdp.on("Network.loadingFailed", ({ requestId }) => over(requestId));
  cdp.on("Fetch.requestPaused", ({ requestId, networkId, resourceType, responseStatusCode, responseErrorReason }) => {
    const isAnswered = responseStatusCode !== undefined || responseErrorReason !== undefined;
    if (!networkId || ENDLESS.has(resourceType)) return goOn(requestId);
    const known = asked.find((each) => each.id === networkId);
    if (!isAnswered) {      // asked for, or asked for again after a redirect, in its old place
      if (known) Object.assign(known, { give: undefined, given: false });
      else asked.push({ id: networkId, given: false, guard: setTimeout(() => over(networkId), ANSWER_GUARD_MS) });
      return goOn(requestId);
    }
    if (!known) return goOn(requestId);
    known.give = () => goOn(requestId);
    next();
  });
  await cdp.send("Network.enable");
  await cdp.send("Fetch.enable", { patterns: [{ urlPattern: "http*", requestStage: "Request" }, { urlPattern: "http*", requestStage: "Response" }] });
}

/** Moves the page's time on by STEP_MS, and draws it. Its time stands still while a file it has asked for is on its way, until a step met one that never came. */
async function step(): Promise<void> {
  const { cdp, policy } = held!;
  const before = Date.now();
  let guard: NodeJS.Timeout | undefined;
  const ended = new Promise<boolean>((resolve) => { cdp.once("Emulation.virtualTimeBudgetExpired", () => resolve(true)); guard = setTimeout(() => resolve(false), STEP_GUARD_MS); });
  await cdp.send("Emulation.setVirtualTimePolicy", { policy, budget: STEP_MS, maxVirtualTimeTaskStarvationCount: 100_000 });
  const done = await ended;
  clearTimeout(guard);
  if (!done) held!.policy = "advance";
  held!.now += STEP_MS;
  await cdp.send("HeadlessExperimental.beginFrame", { frameTimeTicks: FIRST_FRAME_MS + (held!.now - held!.began), interval: STEP_MS });
  const stepped = Date.now();
  await held!.foresay?.tell(held!.now);
  if (process.env.AE_CLOCK_LOG) console.log(`CLOCK ${policy} ${held!.now} step ${stepped - before} ms, Foresay ${Date.now() - stepped} ms`);
}

let isMoving = false;      // whether `during` moves the page's time: a wait of the work it is for then only waits for it
const waits = new Set<() => void>();

async function wait(ms: number): Promise<void> {
  const until = held!.now + ms;
  if (isMoving) return new Promise((resolve) => {
    const look = () => { if (now() >= until) { waits.delete(look); resolve(); } };
    waits.add(look);
  });
  await held!.foresay?.tell(held!.now);      // what the walk did since its last wait (a key, a scroll) is heard and read before the page's time goes on
  while (held!.now < until) await step();
}

/** Holds the page's clock from now on, and has Foresay go by it. */
async function hold(page: Page): Promise<void> {
  if (held?.page === page) return;
  const run = process.env.ANNOUNCEMENT_EMULATOR_RUN;
  const foresay = held?.foresay ?? (run ? await reachForesay((JSON.parse(run) as { marks: string[] }).marks[base.info().parallelIndex]!) : undefined);
  const start = Math.max(Date.now(), held?.now ?? 0);
  held = { page, cdp: await page.context().newCDPSession(page), began: start, now: start, policy: "pauseIfNetworkFetchesPending", foresay };
  await held.cdp.send("Emulation.setVirtualTimePolicy", { policy: "pause", initialVirtualTime: start / 1000 });
  await giveInOrder(held.cdp);
  page.waitForTimeout = wait;
}

/** What `work` gives, with the page's time going on until it is done: for work that waits for the page. */
export async function during<T>(work: Promise<T>): Promise<T> {
  if (!held) return work;
  let over = false;
  const done = work.finally(() => { over = true; });
  done.catch(() => {});      // thrown below, once the step it failed in has ended
  await held.foresay?.tell(held.now);
  isMoving = true;
  try { while (!over) { await step(); for (const look of [...waits]) look(); } } finally { isMoving = false; waits.clear(); }
  return done;
}

/** Opens `address` with the page's clock held from before its first byte. It goes on until the page has loaded. */
export async function gotoHeld(page: Page, address: string): Promise<Response | null> {
  await hold(page);
  held!.policy = "pauseIfNetworkFetchesPending";
  return during(page.goto(address, { waitUntil: "load" }));
}

/** The real time again, for what comes after the test. */
export async function letGo(): Promise<void> {
  if (!held) return;
  await held.foresay?.tell(null);
  held.foresay?.end();
  held = undefined;
}
