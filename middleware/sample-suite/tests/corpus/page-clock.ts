import net from "node:net";
import process from "node:process";
import { createInterface } from "node:readline";
import { test, type CDPSession, type Page, type Response } from "@playwright/test";

// The page's clock in the walk's hand (A11-228). A page goes on by itself while a walk reads it: on a busy computer more of its timers have run by the time a key is pressed, and it says something else. Here its time stands
// still but where the walk waits: it then moves STEP_MS at a time, and after each step the walk waits until Foresay has heard and read all there is (runtime/page_clock.py). An agreement run's only, and only where it is asked for.
export const pageClockHeld = process.env.AE_PAGE_CLOCK === "1";
const STEP_MS = 50;
const STEP_GUARD_MS = 20_000;      // a step the browser never ends (a file that never comes): the page's time is then moved without waiting for its files
type Policy = "advance" | "pauseIfNetworkFetchesPending";

let held: { page: Page; cdp: CDPSession; now: number; foresay: Foresay | undefined } | undefined;
/** The time the walk goes by: the page's where its clock is held. */
export const now = (): number => held?.now ?? Date.now();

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

async function step(policy: Policy): Promise<boolean> {
  const { cdp } = held!;
  let guard: NodeJS.Timeout | undefined;
  const ended = new Promise<boolean>((resolve) => { cdp.once("Emulation.virtualTimeBudgetExpired", () => resolve(true)); guard = setTimeout(() => resolve(false), STEP_GUARD_MS); });
  await cdp.send("Emulation.setVirtualTimePolicy", { policy, budget: STEP_MS, maxVirtualTimeTaskStarvationCount: 100_000 });
  const done = await ended;
  clearTimeout(guard);
  held!.now += STEP_MS;
  await held!.foresay?.tell(held!.now);
  return done;
}

async function wait(ms: number): Promise<void> {
  for (let left = ms; left > 0; left -= STEP_MS) await step("advance");
}

/** Opens `address` with the page's clock held from before its first byte. Its time stands still while its files are fetched, and goes on until it has loaded. */
export async function gotoHeld(page: Page, address: string): Promise<Response | null> {
  const run = process.env.ANNOUNCEMENT_EMULATOR_RUN;
  const foresay = held?.foresay ?? (run ? await reachForesay((JSON.parse(run) as { marks: string[] }).marks[test.info().parallelIndex]!) : undefined);
  const start = Math.max(Date.now(), held?.now ?? 0);
  held = { page, cdp: await page.context().newCDPSession(page), now: start, foresay };
  await held.cdp.send("Emulation.setVirtualTimePolicy", { policy: "pause", initialVirtualTime: start / 1000 });
  await foresay?.tell(start);
  page.waitForTimeout = wait;
  let failed: unknown;
  let response: Response | null = null;
  let over = false;
  void page.goto(address, { waitUntil: "load" }).then((r) => { response = r; over = true; }, (error: unknown) => { failed = error; over = true; });
  let policy: Policy = "pauseIfNetworkFetchesPending";
  while (!over) if (!(await step(policy))) policy = "advance";
  if (failed) throw failed;
  return response;
}

/** The real time again, for what comes after the test. */
export async function letGo(): Promise<void> {
  if (!held) return;
  await held.foresay?.tell(null);
  held.foresay?.end();
  held = undefined;
}
