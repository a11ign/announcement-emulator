/**
 * What the corpus walk notes of a browser that crashes under it (A11-1191, ../corpus/browser-end.ts): the browser's own events, when its processes are ended by a signal, as 18527's end by SIGTRAP.
 * Each test starts a browser of its own, so that the worker's is never the one ended.
 */
import process from "node:process";

import { type Browser, chromium, expect, type Page, test } from "@playwright/test";

import { pageOpened, watchBrowserEnd } from "../corpus/browser-end.ts";
import type { BrowserEndWatch, PhaseNow } from "../corpus/browser-end.types.ts";
import { isEndedForMemory, kernelEnd, watchMemory } from "../corpus/memory.ts";
import { openPage } from "../corpus/open.ts";
import type { During, Own, Signal } from "./a11-1191-browser-end.types.ts";

async function own(phase: PhaseNow, during: During): Promise<void> {
  const browser = await chromium.launch();
  try {
    await during(await watched(browser, phase));
  } finally {
    await browser.close();
  }
}

async function watched(browser: Browser, phase: PhaseNow): Promise<Own> {
  test.info().skip(process.platform !== "linux", "a browser's processes are signalled");
  const context = await browser.newContext();
  const watch = watchBrowserEnd(browser, context, phase);
  const page = await context.newPage();
  await page.setContent("<p>a page</p>");
  return { browser, page, watch, signal: await signaller(browser, page) };
}

async function signaller(browser: Browser, page: Page): Promise<Signal> {
  const session = await browser.newBrowserCDPSession();
  const { processInfo } = await session.send("SystemInfo.getProcessInfo");
  return async (type) => {
    const ended = type === "renderer" ? page.waitForEvent("crash") : new Promise((done) => browser.once("disconnected", done));
    const ofType = processInfo.filter((p) => p.type === type);
    for (const { id } of ofType) process.kill(id, "SIGTRAP");
    await ended;
  };
}

for (const phase of ["load", "Tab walk", "after the Tab walk"] as const) {
  test(`a tab ended by a signal is noted as the page's crash (${phase})`, async () => {
    await own(() => phase, async ({ watch, signal }) => {
      await signal("renderer");
      expect(watch.take().map(({ ended, phase: at }) => ({ ended, at }))).toEqual([{ ended: "page", at: phase }]);
    });
  });
}

test("the browser's process ended by a signal is noted", async () => {
  await own(() => "Tab walk", async ({ watch, signal }) => {
    await signal("browser");
    expect(watch.take().map((end) => end.ended)).toContain("browser");
  });
});

test("a tab that crashed before the page was opened again is not noted", async () => {
  await own(() => "load", async ({ watch, signal }) => {
    await signal("renderer");
    pageOpened();
    expect(watch.take()).toEqual([]);
  });
});

test("a browser that ended before the page was opened stays noted", async () => {
  await own(() => "load", async ({ watch, signal }) => {
    await signal("browser");
    pageOpened();
    expect(watch.take().map((end) => end.ended)).toContain("browser");
  });
});

test("a browser that stayed, and one that was closed by the second take, note nothing", async () => {
  let taken: BrowserEndWatch | undefined;
  await own(() => "load", async ({ watch }) => {
    expect(watch.take()).toEqual([]);
    taken = watch;
  });
  expect(taken?.take()).toEqual([]);
});

test("a tab the memory limit ended is no crash", async () => {
  await own(() => "load", async ({ browser, page, watch }) => {
    const memory = await watchMemory({ browser, context: page.context(), info: test.info(), address: "a page", limitMb: 1, everyMs: 50, copy: undefined });
    await expect.poll(() => page.isClosed(), { timeout: 20_000 }).toBe(true);
    await expect(memory.finish()).rejects.toThrow(/over the limit/);
    expect(watch.take()).toEqual([]);
    const next = await browser.newContext();
    const nextMemory = await watchMemory({ browser, context: next, info: test.info(), address: "the next page" });
    await nextMemory.finish();
    expect(isEndedForMemory()).toBe(false);
  });
});

test("open.ts opening a page forgets the tab that crashed before it", async () => {
  await own(() => "load", async ({ browser, watch, signal }) => {
    await signal("renderer");
    const context = await browser.newContext();
    const page = await context.newPage();
    await openPage(page, "data:text/html,<p>a page</p>", { restMs: 10, waitForListener: false });
    expect(watch.take()).toEqual([]);
  });
});

test("a tab ended for memory in an earlier test of the worker does not hide this one's crash", async () => {
  kernelEnd.ended = true;
  await own(() => "load", async ({ watch, signal }) => {
    await signal("renderer");
    expect(watch.take().map((end) => end.ended)).toEqual(["page"]);
  });
});

test("a tab the kernel ended at the copy's limit is no crash", async () => {
  await own(() => "load", async ({ watch, signal }) => {
    await signal("renderer");
    kernelEnd.ended = true;
    expect(watch.take()).toEqual([]);
    kernelEnd.ended = false;
  });
});
