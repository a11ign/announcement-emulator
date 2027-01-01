import process from "node:process";

import { type Browser, expect, type Page, test } from "@playwright/test";

import { withOneBlinkSettings } from "../corpus/clock/blink-settings.ts";
import { drawnPage } from "../corpus/clock/drawn-page.ts";
import { DRAWN_BY_THE_WALK, during, gotoHeld, letGo, now } from "../corpus/clock/page-clock.ts";
import type { Capture, Count, Counting, Delays, Drawn, Held, Ran, Seen, Served } from "./a11-228-page-clock.types.ts";
import { from, html, onDrawnPage, script, send, serve } from "./a11-228-served.ts";

/**
 * A page that counts its timers and its drawn frames, notes which of its files ran first, and asks for one more a while after it has loaded. With its clock in the walk's hand
 * (tests/corpus/clock/page-clock.ts) it is the same page however long the computer and the network take (A11-228).
 */
const COUNTING = `<body style="height:4000px"><main></main>
<script>
  window.ran = []; window.ticks = 0; window.frames = 0;
  setInterval(() => { window.ticks += 1; }, 20);
  requestAnimationFrame(function frame() { window.frames += 1; requestAnimationFrame(frame); });
  addEventListener("load", () => setTimeout(() => { const late = document.createElement("script"); late.src = "late.js"; document.body.append(late); }, 200));
</script>
<script async src="first.js"></script><script async src="second.js"></script><script async src="moved.js"></script></body>`;

/** As base.config.ts gives it to a reading. */
const NO_MOUSE = "--blink-settings=primaryHoverType=1,availableHoverTypes=1,primaryPointerType=1,availablePointerTypes=1";

/** Asks again for its basket as soon as it has it, as a shop's page does. */
const BASKET = "<script>let n = 0; const ask = () => fetch('/basket.js?n=' + (n += 1)).then((r) => r.text()).then(ask); ask()</script>";

/** Two requests a script waits for where it stands, behind two it does not wait for, all of the same thing. */
const WAITS_WHERE_IT_STANDS = `<script>
  const ask = (n, isAsync) => { const asked = new XMLHttpRequest(); asked.open("GET", "/thing?n=" + n, isAsync); asked.send(); return asked; };
  setTimeout(() => { ask(1, true); ask(2, true); ask(3, false); document.title = ask(4, false).responseText; }, 500);
</script>`;

/** Scripts of a worker and of a sandboxed frame, one script that several frames share, and a beacon that never is answered: the page's own session is not told of the end of most of these. */
const ELSEWHERE = `<body>
<script>
  window.ran = [];
  new Worker("worker.js").onmessage = () => window.ran.push("worker");
  addEventListener("message", ({ data }) => window.ran.push(data));
  navigator.sendBeacon("beacon");
</script>
<iframe sandbox="allow-scripts" src="frame-1"></iframe><iframe sandbox="allow-scripts" src="frame-2"></iframe>
<script async src="after.js"></script></body>`;
const FRAME = html("<script src='shared.js'></script>");
const ELSEWHERE_ANSWERS = { "": html(ELSEWHERE), "worker.js": script("postMessage(1)"), "shared.js": script("parent.postMessage('frame', '*')"), "after.js": script("window.ran.push('after')"), "frame-1": FRAME, "frame-2": FRAME };

test.beforeEach(() => { test.info().skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS"); });

test("a page is the same whichever of its files is slow and however long the walk is held up", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  try {
    await expectTheSameWhatever(browser);
  } finally {
    await browser.close();
  }
});

async function expectTheSameWhatever(browser: Browser): Promise<void> {
  const quiet = await read(browser, {}, 0);
  expectStepsOf50(quiet);
  expect(await read(browser, { "first.js": 400, "moved.js": 200, "late.js": 300 }, 150)).toEqual(quiet);
  const both = await Promise.all([read(browser, { "": 300, "second.js": 250 }, 0), read(browser, { "first.js": 200 }, 100)]);
  expect(both, "two at once, each with its own clock, as earlier_probes.mjs reads them").toEqual([quiet, quiet]);
}

/** The time of `seen`, three reads 300 ms apart, is the walk's: timers and a frame every 50 ms, and the files in the order asked for. */
function expectStepsOf50(seen: Seen[]): void {
  const [first, , last] = seen as [Seen, Seen, Seen];
  expect((JSON.parse(last.ran) as [string][]).map(([name]) => name)).toEqual(["first.js", "second.js", "third.js", "late.js"]);
  expect([last.at - first.at, last.ticks - first.ticks, last.frames - first.frames]).toEqual([600, 30, 12]);
}

/** What the counting page of `browser` is after the same waits, with its files answered after `delays` and the walk itself held up for `heldUpMs` between two waits. */
async function read(browser: Browser, delays: Delays, heldUpMs: number): Promise<Seen[]> {
  const served = await serveCounting(delays);
  const page = await drawnPage(await browser.newContext());
  try {
    return await readHeld(page, served.url, heldUpMs);
  } finally {
    await leave(page, served);
  }
}

/** Serves the counting page, with each of its files answered after its time in `delays`, and `moved.js` moved to `third.js`. */
function serveCounting(delays: Delays): Promise<Served> {
  return serve((request, response) => {
    const name = (request.url ?? "").slice(1);
    setTimeout(() => {
      if (name === "moved.js") response.writeHead(302, { location: "/third.js" }).end();
      else send(response, name.endsWith(".js") ? script(`window.ran.push([${JSON.stringify(name)}, Math.round(performance.now())])`) : html(COUNTING));
    }, delays[name] ?? 0);
  });
}

/** Lets the clock of the context of `page` go, and closes it and what is `served`. */
async function leave(page: Page, served: Served): Promise<void> {
  await letGo(page.context());
  await page.context().close();
  served.close();
}

async function readHeld(page: Page, url: string, heldUpMs: number): Promise<Seen[]> {
  await gotoHeld(page, url);
  const start = now(page) - (await page.evaluate(() => performance.now()));
  expect(start - Math.round(start / 1000) * 1000, "the clock starts on a whole second").toBeCloseTo(0, 0);
  const seen: Seen[] = [];
  while (seen.length < 3) seen.push(await afterAWait(page, heldUpMs));
  return seen;
}

async function afterAWait(page: Page, heldUpMs: number): Promise<Seen> {
  await page.waitForTimeout(300);
  await new Promise((resolve) => setTimeout(resolve, heldUpMs));
  return page.evaluate(() => {
    const { ran, ticks, frames } = globalThis as unknown as Counting;
    return { ran: JSON.stringify(ran), ticks, frames, at: Math.round(performance.now()) };
  });
}

test("work that waits for the page has its time go on, and what fails in it fails the walk", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from({ "": html("<p>work</p>") }) }, async (held) => { await expectWorkToRun(held); });
});

async function expectWorkToRun({ page, url }: Held): Promise<void> {
  await gotoHeld(page, url);
  const at = () => page.evaluate(() => Math.round(performance.now()));
  const began = await at();
  await during(page, thePagesWaitThenTheWalks(page));
  const took = (await at()) - began;
  expect([took >= 800, took <= 1000], `took ${took} ms`).toEqual([true, true]);
  await expectFailuresToFail(page);
  await page.waitForTimeout(100);
  expect(await at()).toBeGreaterThan(began + took);
}

async function thePagesWaitThenTheWalks(page: Page): Promise<void> {
  await page.evaluate(() => new Promise((resolve) => setTimeout(resolve, 400)));
  await page.waitForTimeout(400);
}

async function expectFailuresToFail(page: Page): Promise<void> {
  await expect(during(page, page.evaluate(() => { throw new Error("the page's own"); }))).rejects.toThrow("the page's own");
  await expect(during(page, page.evaluate(() => new Promise(() => {})), 500)).rejects.toThrow("500 ms of its own time");
}

test("a file that another process of the page reads does not hold up the files after it", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from(ELSEWHERE_ANSWERS) }, async ({ page, url }) => {
    const began = Date.now();
    await gotoHeld(page, url);
    await page.waitForTimeout(1000);
    expect(await ranIn(page)).toEqual(["after", "frame", "frame", "worker"]);
    expect(Date.now() - began, "no step waited until the clock gave a file up").toBeLessThan(25_000);
  });
});

const ranIn = (page: Page) => page.evaluate(() => (globalThis as unknown as Ran).ran.toSorted((a, b) => a.localeCompare(b)));

test("a script that looks at the clock until some time has passed ends, after as many looks each time, and the time never goes back", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from({ "": html("<p>waits</p>") }) }, async (held) => {
    const first = await looksOfAPage(held);
    expect(first[0]).toBeGreaterThan(9000);
    expect(await looksOfAPage(held)).toEqual(first);
  });
});

/** How many looks it took a page of a context of its own in `browser`, at `url`, whose time is checked as well. */
async function looksOfAPage({ browser, url }: Held): Promise<number[]> {
  const context = await browser.newContext();
  const page = await drawnPage(context);
  await gotoHeld(page, url);
  const looks = await page.evaluate(looksAtTheClock);
  await expectTimeNeverToGoBack(page);
  await expectDatesToBeDates(page);
  await letGo(context);
  await context.close();
  return looks;
}

/** In the page: how many looks at the clock, read in each of four ways, it takes until 100 ms have passed. */
function looksAtTheClock(): number[] {
  const ways = [() => performance.now(), () => Date.now(), () => (Reflect.construct(Date, []) as Date).getTime(), () => Number(Reflect.construct(Date, []))];
  return ways.map((look) => {
    const began = look();
    let looks = 0;
    while (look() - began < 100) looks += 1;
    return looks;
  });
}

async function expectTimeNeverToGoBack(page: Page): Promise<void> {
  const times = () => page.evaluate(() => [performance.now(), Date.now()]);
  const before = await times();
  await page.waitForTimeout(100);
  const after = await times();
  expect(after.map((time, way) => time >= (before[way] ?? Infinity)), "also where less than was added has passed").toEqual([true, true]);
  await page.waitForTimeout(1000);
  const opened = await page.evaluate(() => performance.timeOrigin);
  expect(await page.evaluate(() => performance.now()), "what was added is taken off again").toBeCloseTo(now(page) - opened, -1);
}

async function expectDatesToBeDates(page: Page): Promise<void> {
  const seen = await page.evaluate(() => [new Date(0).getTime(), new Date(2026, 0).getFullYear(), new Date() instanceof Date, typeof Reflect.apply(Date, undefined, [])]);
  expect(seen).toEqual([0, 2026, true, "string"]);
}

test("a frame is dated on the page's own time, as a script reads it", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from({ "": html("<p>frames</p>") }) }, async ({ page, url }) => {
    await gotoHeld(page, url);
    await page.evaluate(noteFrames);
    await page.waitForTimeout(1000);
    expectFramesOfTheirTime(await page.evaluate(() => (globalThis as unknown as Drawn).seen));
    expect(await page.evaluate(() => performance.timeOrigin)).toBeGreaterThan(0);
  });
});

/** In the page: notes, for ten frames, the time each was given and the time a script read then. */
function noteFrames(): void {
  const seen: number[][] = [];
  Object.assign(globalThis, { seen });
  const draw = (at: number) => {
    seen.push([at, performance.now()]);
    if (seen.length < 10) requestAnimationFrame(draw);
  };
  requestAnimationFrame(draw);
}

function expectFramesOfTheirTime(seen: number[][]): void {
  expect(seen.length).toBe(10);
  expect(seen.filter(([frame = 0, read_ = 0]) => Math.abs(frame - read_) > 1), JSON.stringify(seen)).toEqual([]);
  const apart = seen.slice(1).map(([frame = 0], index) => Math.round(frame - (seen[index]?.[0] ?? 0)));
  expect(new Set(apart)).toEqual(new Set([50]));
}

test("a font that a field asks for as it takes the focus, and that is not there, holds the page's time up for a step and no longer", async ({ playwright }) => {
  const document_ = html("<style>@font-face { font-family: gone; src: url(/gone.woff2); } input:focus { font-family: gone; }</style><input value='words'>");
  await onDrawnPage({ playwright, route: (request, response) => {
    if (request.url === "/") send(response, document_);
    else response.writeHead(404).end();
  } }, async (held) => { await expectTheFontNotToHold(held); });
});

async function expectTheFontNotToHold({ page, url }: Held): Promise<void> {
  await gotoHeld(page, url);
  await page.waitForTimeout(500);
  const asked = page.waitForRequest(/gone/);
  await page.evaluate(() => { document.querySelector("input")?.focus(); document.body.getBoundingClientRect(); });
  const began = Date.now();
  await page.waitForTimeout(1000);
  await asked;
  expect(Date.now() - began).toBeLessThan(20_000);
  expect(Math.abs((await pageTime(page)) - now(page)), "the page and the walk go by one time after it").toBeLessThan(1);
}

const pageTime = (page: Page) => page.evaluate(() => performance.timeOrigin + performance.now());

test("an animated image stands still, as the frame asked for while its next picture is drawn may never be answered", async ({ playwright }) => {
  const route = from({ "": html("<img src=/two.gif width=200 height=200 alt=two>"), "two.gif": ["image/gif", blinkingPicture()] });
  await onDrawnPage({ playwright, route, commandLine: withOneBlinkSettings([...DRAWN_BY_THE_WALK, NO_MOUSE]) }, async ({ page, url }) => {
    await gotoHeld(page, url);
    const screens = await screensOf(page, 8);
    expect(screens.size).toBe(1);
    expect(await page.evaluate(() => matchMedia("(hover: none) and (pointer: none)").matches), "the setting given beside it holds too").toBe(true);
  });
});

/** Two pictures of one pixel, a black and a white one, each shown for 100 ms, for ever. */
function blinkingPicture(): Buffer {
  const header = [...Buffer.from("GIF89a"), 1, 0, 1, 0, 0x80, 0, 0, 0, 0, 0, 255, 255, 255, 0x21, 0xff, 11, ...Buffer.from("NETSCAPE2.0"), 3, 1, 0, 0, 0];
  return Buffer.from([...header, ...onePixel(0x44), ...onePixel(0x4c), 0x3b]);
}

const onePixel = (colour: number) => [0x21, 0xf9, 4, 0, 10, 0, 0, 0, 0x2c, 0, 0, 0, 0, 1, 0, 1, 0, 0, 2, 2, colour, 1, 0];

async function screensOf(page: Page, count: number): Promise<Set<string>> {
  const cdp = await page.context().newCDPSession(page);
  const seen = new Set<string>();
  for (let at = 0; at < count; at += 1) seen.add(await screenOf(page, () => cdp.send("Page.captureScreenshot", { format: "png" })));
  return seen;
}

/** A screenshot of `page` (`capture`) is answered by a frame, which the walk alone draws. */
async function screenOf(page: Page, capture: Capture): Promise<string> {
  const shot = capture();
  await page.waitForTimeout(150);
  const { data } = await shot;
  return data;
}

test("a script that asks for the same thing again as soon as it has it gets one answer a step, the same number each time, and the page's time goes on", async ({ playwright }) => {
  let asked = 0;
  const route: Parameters<typeof serve>[0] = (request, response) => {
    if (request.url?.startsWith("/basket.js")) asked += 1;
    send(response, request.url === "/" ? html(BASKET) : ["application/json", "{}"]);
  };
  await onDrawnPage({ playwright, route }, async (held) => {
    const counts = [await asksInASecond(held, () => asked), await asksInASecond(held, () => asked), await asksInASecond(held, () => asked)];
    expect(counts).toEqual([20, 20, 20]);
  });
});

/** How many times (`asked`) a page of a context of its own in `browser`, at `url`, asked for its basket in 20 steps. */
async function asksInASecond({ browser, url }: Held, asked: Count): Promise<number> {
  const context = await browser.newContext();
  const page = await drawnPage(context);
  await gotoHeld(page, url);
  const before = asked();
  const began = await page.evaluate(() => performance.now());
  await page.waitForTimeout(1000);
  expect(await page.evaluate(() => performance.now()) - began).toBeCloseTo(1000, 0);
  const count = asked() - before;
  await letGo(context);
  await context.close();
  return count;
}

test("a script that waits where it stands for a thing it has asked for before is given it at once, also behind one that is held up", async ({ playwright }) => {
  const route = from({ "": html(WAITS_WHERE_IT_STANDS), thing: ["text/plain", "given"] });
  await onDrawnPage({ playwright, route }, async ({ page, url }) => {
    await gotoHeld(page, url);
    const began = now(page);
    await page.waitForTimeout(1000);
    expect(await page.title()).toBe("given");
    expect(await pageTime(page) - began).toBeCloseTo(1000, 0);
  });
});
