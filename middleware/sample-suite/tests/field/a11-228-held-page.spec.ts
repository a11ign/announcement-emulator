import process from "node:process";

import { expect, type Page, test } from "@playwright/test";

import { drawnPage } from "../corpus/clock/drawn-page.ts";
import { gotoHeld, now } from "../corpus/clock/page-clock.ts";
import type { Held, Ran, Work } from "./a11-228-page-clock.types.ts";
import { from, html, onDrawnPage, script, send } from "./a11-228-served.ts";

/** What the walk does not wait for, or waits for only so long, on a page whose clock it holds (tests/corpus/clock/page-clock.ts). */

const NOTING = from({ "": html("<script>window.ran = []</script>"), "after.js": script("window.ran.push('after')") });

/** Chromium lets nobody else draw its frames on macOS. */
test.skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS");

test("a file that never comes is named in the run's output, and the page's time goes on without it", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: from({ "": html("<p>never</p>") }) }, async ({ page, url }) => {
    await gotoHeld(page, url, { stepGuardMs: 1000 });
    await append(page, "never.js");
    const began = now(page);
    const printed = await printedBy(() => page.waitForTimeout(500));
    expect(printed).toContain("did not end in 1000 ms");
    expect(printed).toContain(`not here: Script ${url}never.js`);
    expect(now(page) - began).toBe(500);
  });
});

const append = (page: Page, source: string) => page.evaluate((address) => { document.body.append(Object.assign(document.createElement("script"), { src: address, async: true })); }, source);

/** What `work` printed with `console.log`. */
async function printedBy(work: Work): Promise<string> {
  const printed: string[] = [];
  const { log } = console;
  console.log = (line: string) => { printed.push(line); };
  await work().finally(() => { console.log = log; });
  return printed.join("\n");
}

test("a file that never comes whole holds up those after it no longer than the guard", async ({ playwright }) => {
  const route: Parameters<typeof onDrawnPage>[0]["route"] = (request, response) => {
    if (request.url === "/half.js") response.writeHead(200, { "content-type": "text/javascript" }).write("//");
    else NOTING(request, response);
  };
  await onDrawnPage({ playwright, route }, async ({ page, url }) => {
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

test("an event stream that stays open, and a media file that never ends, hold nothing up", async ({ playwright }) => {
  const route: Parameters<typeof onDrawnPage>[0]["route"] = (request, response) => {
    if (request.url === "/events") response.writeHead(200, { "content-type": "text/event-stream" }).write("data: 1\n\n");
    else if (request.url === "/media") response.writeHead(200, { "content-type": "audio/mpeg" }).write(Buffer.alloc(1000));
    else NOTING(request, response);
  };
  await onDrawnPage({ playwright, route }, async (held) => { await expectEndlessNotToHold(held); });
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

test("a page loaded again after a file that never came keeps its clock and waits for its files, and a new page of the context starts no earlier", async ({ playwright }) => {
  const answers = from({ "": html("<p>once</p>"), again: html("<script src=slow.js></script>") });
  const route: Parameters<typeof onDrawnPage>[0]["route"] = (request, response) => {
    if (request.url === "/slow.js") setTimeout(() => send(response, script("")), 1000);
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
  expect(before, "the page's time has run ahead of the computer's").toBeGreaterThan(Date.now());
  const other = await drawnPage(context);
  await gotoHeld(other, url);
  expect(now(other)).toBeGreaterThanOrEqual(before);
}
