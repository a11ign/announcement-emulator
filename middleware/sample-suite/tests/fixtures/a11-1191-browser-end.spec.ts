import process from "node:process";
import { chromium, expect, test, type Browser, type Page } from "@playwright/test";
import { pageOpened, watchBrowserEnd, type BrowserEndWatch } from "../corpus/browser-end.ts";
import { openPage } from "../corpus/open.ts";
import { endedForMemory, kernelEnd, watchMemory, type Phase } from "../corpus/memory.ts";

// What the corpus walk notes of a browser that crashes under it (A11-1191, ../corpus/browser-end.ts): the browser's own events, when its processes are ended by a signal, as 18527's end by SIGTRAP.
// Each test starts a browser of its own, so that the worker's is never the one ended.
test.skip(process.platform !== "linux", "a browser's processes are signalled");

type Own = { browser: Browser; page: Page; watch: BrowserEndWatch; signal: (type: "renderer" | "browser") => Promise<void> };

async function own(phase: () => Phase, during: (own: Own) => Promise<void>): Promise<void> {
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext();
    const watch = watchBrowserEnd(browser, context, phase);
    const page = await context.newPage();
    await page.setContent("<p>a page</p>");
    const session = await browser.newBrowserCDPSession();
    const { processInfo } = await session.send("SystemInfo.getProcessInfo");
    const signal = async (type: "renderer" | "browser") => {
      const ended = type === "renderer" ? page.waitForEvent("crash") : new Promise((done) => browser.once("disconnected", done));
      for (const { id } of processInfo.filter((p) => p.type === type)) process.kill(id, "SIGTRAP");
      await ended;
    };
    await during({ browser, page, watch, signal });
  } finally {
    await browser.close();
  }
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

test("a browser that stayed, and one that was closed after the watch, note nothing", async () => {
  let taken: BrowserEndWatch | undefined;
  await own(() => "load", async ({ watch }) => {
    expect(watch.take()).toEqual([]);
    taken = watch;
  });
  expect(taken!.take()).toEqual([]);      // the browser is closed by now
});

test("a tab the memory limit ended is no crash", async () => {
  await own(() => "load", async ({ browser, page, watch }) => {
    const memory = await watchMemory({ browser, context: page.context(), info: test.info(), address: "a page", limitMb: 1, everyMs: 50, copy: undefined });
    await expect.poll(() => page.isClosed(), { timeout: 20_000 }).toBe(true);
    await expect(memory.finish()).rejects.toThrow(/over the limit/);
    expect(watch.take()).toEqual([]);
    // the next test's watch starts with no tab ended
    await (await watchMemory({ browser, context: await browser.newContext(), info: test.info(), address: "the next page" })).finish();
    expect(endedForMemory()).toBe(false);
  });
});

test("open.ts opening a page forgets the tab that crashed before it", async () => {
  await own(() => "load", async ({ browser, watch, signal }) => {
    await signal("renderer");
    const page = await (await browser.newContext()).newPage();
    await openPage(page, "data:text/html,<p>a page</p>", { restMs: 10, waitForListener: false });
    expect(watch.take()).toEqual([]);
  });
});

test("a tab ended for memory in an earlier test of the worker does not hide this one's crash", async () => {
  kernelEnd.ended = true;      // left by a test before, as the module outlives it
  await own(() => "load", async ({ watch, signal }) => {
    await signal("renderer");
    expect(watch.take().map((end) => end.ended)).toEqual(["page"]);
  });
});

test("a tab the kernel ended at the copy's limit is no crash", async () => {
  await own(() => "load", async ({ watch, signal }) => {
    await signal("renderer");
    kernelEnd.ended = true;      // as memory.ts says it where the kills of the copy rose
    expect(watch.take()).toEqual([]);
    kernelEnd.ended = false;
  });
});
