import process from "node:process";

import { type BrowserContext, type CDPSession, expect, type Page, test } from "@playwright/test";

import { gotoHeld, now } from "../corpus/clock/page-clock.ts";
import { from, html, onDrawnPage } from "./a11-228-served.ts";
import type { Ended, Noted, NotingPage, Send, Told } from "./a11-1227-frame-after-page-time.types.ts";

/**
 * A held page's time stands from the end of one step to the start of the next (A11-1227, tests/corpus/clock/page-clock.ts). What `goOn` asks for could reach the browser after the step it was asked for had ended,
 * with no budget: the page's time then ran on, and the next frames were dated before times its scripts had read (18634's count below zero).
 */

const POLICY = "Emulation.setVirtualTimePolicy";
/** a script that asks for one file again as soon as it has it, which has the clock hold the second answer of a step and call `goOn`; and frames that note how far they are dated before what was read */
const PAGES = from({
  "": html(`<script>
window.noted = { read: 0, early: 0, frames: 0, files: 0 };
const frame = (at) => {
  noted.early = Math.max(noted.early, noted.read - at);
  noted.read = performance.now();
  noted.frames += 1;
  requestAnimationFrame(frame);
};
requestAnimationFrame(frame);
const ask = () => {
  const request = new XMLHttpRequest();
  request.open("GET", "file");
  request.onload = () => { noted.files += 1; if (noted.files < 10) ask(); };
  request.send();
};
addEventListener("load", () => setTimeout(ask, 100));
</script>`),
  file: ["text/plain", "x"],
});

/**
 * Has each step of the pages of `context` end on its own while what `goOn` sends is on its way: before the first message of it with no budget reaches the browser, the step is let run to its end.
 * Gives how often that was done.
 */
function endingStepsFirst(context: BrowserContext): Ended {
  const open = context.newCDPSession.bind(context);
  let times = 0;
  Object.assign(context, { newCDPSession: async (page: Page) => endingFirst(await open(page), () => { times += 1; }) });
  return () => times;
}

/** `session`, which lets a step run to its end before it sends what stops or moves the page's time within it, and tells `ended` of each. */
function endingFirst(session: CDPSession, ended: Told): CDPSession {
  const send = session.send.bind(session) as Send;
  let isInStep = false;
  session.on("Emulation.virtualTimeBudgetExpired", () => { isInStep = false; });
  const endTheStep = async () => {
    isInStep = false;
    const end = new Promise((resolve) => session.once("Emulation.virtualTimeBudgetExpired", resolve));
    await send(POLICY, { policy: "advance" });
    await end;
    ended();
  };
  const late: Send = async (method, parameters) => {
    if (method === POLICY && parameters?.budget) isInStep = true;
    else if (method === POLICY && isInStep) await endTheStep();
    return send(method, parameters);
  };
  return Object.assign(session, { send: late });
}

const notedBy = (page: Page) => page.evaluate(() => (globalThis as unknown as NotingPage).noted);
const timeOf = (page: Page) => page.evaluate(() => performance.now());

/** How far the time of `page` and the walk's count of it went while the walk waited `ms`. */
async function waited(page: Page, ms: number): Promise<Noted> {
  const [pageBefore, walkBefore] = [await timeOf(page), now(page)];
  await page.waitForTimeout(ms);
  return { page: (await timeOf(page)) - pageBefore, walk: now(page) - walkBefore };
}

test.beforeEach(() => { test.info().skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS"); });

test("a step that ends while goOn's advance is on its way leaves the page's time standing, and no frame dated before it", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: PAGES }, async ({ context, page, url }) => {
    const ended = endingStepsFirst(context);
    await gotoHeld(page, url);
    const went = await waited(page, 1000);
    const { early, frames, files } = await notedBy(page);
    expect(ended(), "steps that ended before what goOn sent arrived").toBeGreaterThan(0);
    expect(files).toBe(10);
    expect(frames).toBeGreaterThan(10);
    expect(early, "ms a frame was dated before a time already read").toBeLessThan(1);
    expect(Math.abs(went.page - went.walk), "ms between the page's time and the walk's count").toBeLessThanOrEqual(1);
  });
});
