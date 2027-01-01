import type { RequestListener } from "node:http";
import net, { type Socket } from "node:net";
import process from "node:process";
import { createInterface } from "node:readline";

import { expect, type Page, test } from "@playwright/test";

import { drawnPage, patchTheClock } from "../corpus/clock/drawn-page.ts";
import { during, gotoHeld, letGo, newPage, now } from "../corpus/clock/page-clock.ts";
import type { Held, Ran, StandInForesay, Told, Work } from "./a11-228-page-clock.types.ts";
import { from, html, onDrawnPage, script, send } from "./a11-228-served.ts";

/** What the walk does not wait for, or waits for only so long, on a page whose clock it holds (tests/corpus/clock/page-clock.ts). */

const NOTING = from({ "": html("<script>window.ran = []</script>"), "after.js": script("window.ran.push('after')") });

test.beforeEach(() => { test.info().skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS"); });

test("a file that never comes is named in the run's output, and the page's time goes on without it", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from({ "": html("<p>never</p>") }) }, async ({ page, url }) => {
    await gotoHeld(page, url, { stepGuardMs: 1000 });
    await append(page, "never.js");
    const began = now(page);
    const printed = await printedBy(() => page.waitForTimeout(500));
    expect(printed).toContain("did not end in 1000 ms");
    expect(printed).toContain(`not here: Script ${url}never.js`);
    expect(now(page) - began).toBe(500);
    expect(await printedBy(() => page.waitForTimeout(100)), "nor is it waited for again").toBe("");
  });
});

const append = (page: Page, source: string) => page.evaluate((address) => { document.body.append(Object.assign(document.createElement("script"), { src: address, async: true })); }, source);

const halfThenNoting: RequestListener = (request, response) => {
  if (request.url === "/half.js") response.writeHead(200, { "content-type": "text/javascript" }).write("//");
  else NOTING(request, response);
};

test("a file that never comes whole holds up those after it no longer than the guard", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: halfThenNoting }, async ({ page, url }) => {
    await gotoHeld(page, url, { answerGuardMs: 1000 });
    await append(page, "half.js");
    await append(page, "after.js");
    await page.waitForTimeout(100);
    expect(await ranIn(page)).toEqual(["after"]);
  });
});

const ranIn = (page: Page) => page.evaluate(() => (globalThis as unknown as Ran).ran);

test("a page's load is limited by the page's time and not by the computer's", async ({ playwright }) => {
  const answers = from({ "": html("<script src=slow.js></script>"), never: html("<script src=never.js></script>") });
  const route: Parameters<typeof onDrawnPage>[0]["route"] = (request, response) => {
    if (request.url === "/slow.js") setTimeout(() => send(response, script("")), 2000);
    else answers(request, response);
  };
  await onDrawnPage({ playwright, route }, async ({ context, page, url }) => {
    await expect(gotoHeld(page, url, { loadLimitMs: 500 })).resolves.not.toBeNull();
    const other = await drawnPage(context);
    await expect(gotoHeld(other, `${url}never`, { loadLimitMs: 500, stepGuardMs: 500 })).rejects.toThrow("was not done in 500 ms of its own time");
  });
});

const endlessThenNoting: RequestListener = (request, response) => {
  if (request.url === "/events") response.writeHead(200, { "content-type": "text/event-stream" }).write("data: 1\n\n");
  else if (request.url === "/media") response.writeHead(200, { "content-type": "audio/mpeg" }).write(Buffer.alloc(1000));
  else NOTING(request, response);
};

test("an event stream that stays open, and a media file that never ends, hold nothing up", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: endlessThenNoting }, async (held) => { await expectEndlessNotToHold(held); });
});

async function expectEndlessNotToHold({ page, url }: Held): Promise<void> {
  await gotoHeld(page, url, { stepGuardMs: 10_000 });
  await page.evaluate(() => {
    Object.assign(globalThis, { events: new EventSource("/events") });
    document.body.append(Object.assign(document.createElement("audio"), { src: "/media", preload: "auto" }));
  });
  await append(page, "after.js");
  expect(await printedBy(() => page.waitForTimeout(500))).toBe("");
  expect(await ranIn(page)).toEqual(["after"]);
}

/** What `work` printed with `console.log`. */
async function printedBy(work: Work): Promise<string> {
  const printed: string[] = [];
  const { log } = console;
  console.log = (line: string) => { printed.push(line); };
  const [outcome] = await Promise.allSettled([work()]);
  console.log = log;
  expect(outcome?.status).toBe("fulfilled");
  return printed.join("\n");
}

test("Foresay is told the page's time before the first step and after each, and is waited for, and the real time when the clock is let go", async ({ playwright }) => {
  const foresay = await standInForesay(`a11-228-${process.pid}`);
  try {
    await onDrawnPage({ playwright, route: from({ "": html("<p>told</p>") }) }, async (held) => { await expectForesayToBeTold(held, foresay); });
  } finally {
    foresay.close();
  }
});

async function expectTheWalkToFail({ page, url }: Held, { hangUp }: StandInForesay): Promise<void> {
  await gotoHeld(page, url);
  const waiting = expect(page.waitForTimeout(100)).rejects.toThrow("Foresay's clock socket closed");
  hangUp();
  await waiting;
  await expect(page.waitForTimeout(100), "and what is told after").rejects.toThrow("Foresay's clock socket closed");
}

async function expectForesayToBeTold({ context, page, url }: Held, { told, connections }: StandInForesay): Promise<void> {
  await gotoHeld(page, url);
  const start = told[0] ?? 0;
  expect([start % 1000, told[1]]).toEqual([0, start + 50]);
  await expectTwoStepsToBeTold(page, told);
  await expectOneMover(page, told);
  const other = await drawnPage(context);
  await gotoHeld(other, url);
  expect(connections(), "a new page of the context keeps the connection").toBe(1);
  await letGo(context);
  expect(told.at(-1)).toBeNull();
  await expect.poll(connections).toBe(0);
}

/** What is `told` of two steps of `page`: the time before the first and after each, each answer `ANSWER_MS` in coming. */
async function expectTwoStepsToBeTold(page: Page, told: (number | null)[]): Promise<void> {
  const [before, began] = [now(page), Date.now()];
  const earlier = told.length;
  await page.waitForTimeout(100);
  expect(Date.now() - began).toBeGreaterThanOrEqual(3 * ANSWER_MS - 5);
  expect(told.slice(earlier)).toEqual([before, before + 50, before + 100]);
}

/** A wait that the work of `during` begins while Foresay is still being told of it does not move `page`'s time itself: no time is `told` twice. */
async function expectOneMover(page: Page, told: (number | null)[]): Promise<void> {
  const earlier = told.length;
  await during(page, waitsSoon(page));
  const since = told.slice(earlier);
  expect(new Set(since).size).toBe(since.length);
}

async function waitsSoon(page: Page): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, ANSWER_MS / 5));
  await page.waitForTimeout(100);
}

const ANSWER_MS = 100;

/** The socket on which the runtime of the worker marked `mark` would listen, and this worker told of it. `told` is what the walk said, and each is answered `ANSWER_MS` later. */
async function standInForesay(mark: string): Promise<StandInForesay> {
  const told: (number | null)[] = [];
  const open = new Set<Socket>();
  const server = net.createServer((socket) => {
    open.add(socket.on("close", () => open.delete(socket)));
    createInterface({ input: socket }).on("line", (line) => {
      told.push((JSON.parse(line) as Told).now);
      setTimeout(() => socket.write("{}\n"), ANSWER_MS);
    });
  });
  await new Promise<void>((resolve) => server.listen(`/tmp/ae-clock-${mark}.sock`, resolve));
  process.env.ANNOUNCEMENT_EMULATOR_RUN = JSON.stringify({ marks: Array.from({ length: test.info().parallelIndex + 1 }, () => mark) });
  const close = () => {
    delete process.env.ANNOUNCEMENT_EMULATOR_RUN;
    server.close();
  };
  const hangUp = () => { for (const socket of open) socket.destroy(); };
  return { told, connections: () => open.size, hangUp, close };
}

test("a runtime that has gone fails the walk rather than holding it", async ({ playwright }) => {
  const foresay = await standInForesay(`a11-228-gone-${process.pid}`);
  try {
    await onDrawnPage({ playwright, route: from({ "": html("<p>gone</p>") }) }, async (held) => { await expectTheWalkToFail(held, foresay); });
  } finally {
    foresay.close();
  }
});

test("a new page of a walk that is not asked to hold the clock is Playwright's own", async ({ context }) => {
  const page = await newPage(context);
  await page.setContent("<p>own</p>");
  await page.goto("data:text/html,own");
  expect(await page.evaluate(() => String(performance.now))).toContain("[native code]");
});

test("a wait of the work that `during` moves the time for ends at its time, not a step later", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from({ "": html("<p>exact</p>") }) }, async ({ page, url }) => {
    await gotoHeld(page, url);
    expect(await during(page, waited(page))).toBe(100);
  });
});

/** How long by the walk's time a wait of 100 ms of `page` took, begun once the time was being moved. */
async function waited(page: Page): Promise<number> {
  await page.evaluate(() => 0);
  const began = now(page);
  await page.waitForTimeout(100);
  return now(page) - began;
}

test("a page loaded again after a file that never came keeps its clock and waits for its files, and a new page of the context starts no earlier", async ({ playwright }) => {
  const answers = from({ "": html("<p>once</p>"), again: html("<script src=slow.js></script>") });
  const route: Parameters<typeof onDrawnPage>[0]["route"] = (request, response) => {
    if (request.url === "/slow.js" || request.url === "/later.js") setTimeout(() => send(response, script("window.later = true")), 1000);
    else answers(request, response);
  };
  await onDrawnPage({ playwright, route }, async (held) => { await expectOneClock(held); });
});

async function expectOneClock({ context, page, url }: Held): Promise<void> {
  await gotoHeld(page, url, { stepGuardMs: 2000 });
  await page.waitForTimeout(5000);
  await append(page, "never.js");
  await page.waitForTimeout(50);
  const before = now(page);
  await gotoHeld(page, `${url}again`);
  expect(now(page) - before, "its time stood while the slow file was on its way").toBeLessThanOrEqual(200);
  expect(await page.evaluate(() => performance.now()), "and it starts its own time again, also after a step given up").toBeLessThanOrEqual(200);
  await expectItsFilesToBeWaitedFor(page);
  await page.waitForTimeout(5000);
  const left = now(page);
  expect(left, "the page's time has run ahead of the computer's").toBeGreaterThan(Date.now());
  const other = await drawnPage(context);
  await gotoHeld(other, url);
  expect(now(other)).toBeGreaterThanOrEqual(left);
}

async function expectItsFilesToBeWaitedFor(page: Page): Promise<void> {
  await page.evaluate(() => { Reflect.deleteProperty(globalThis, "later"); });
  await append(page, "later.js");
  await page.waitForTimeout(100);
  expect(await page.evaluate(() => "later" in globalThis)).toBe(true);
}

test("what was added to the clock and is taken off again never takes Date.now back", async ({ page }) => {
  const passed = await page.evaluate(`(() => {
    let added = 1000;
    (${String(patchTheClock)})(() => added);
    const before = Date.now();
    added = 0;
    return Date.now() - before;
  })()`);
  expect(passed).toBeGreaterThanOrEqual(0);
});
