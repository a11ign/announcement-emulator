/**
 * What the corpus walk notes of a browser that crashes under it (A11-1191, ../corpus/browser-end.ts): the browser's own events, when its processes are ended by a signal, as 18527's end by SIGTRAP.
 * Each test starts a browser of its own, so that the worker's is never the one ended.
 */
import { execFile } from "node:child_process";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import { type Browser, chromium, expect, type Page, test } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";

import { openingAgain, watchBrowserEnd } from "../corpus/browser-end.ts";
import type { BrowserEnd, BrowserEndWatch, PhaseNow } from "../corpus/browser-end.types.ts";
import { isEndedForMemory, kernelEnd, treeOf, watchMemory } from "../corpus/memory.ts";
import type { Processes } from "../corpus/memory.types.ts";
import { openPage } from "../corpus/open.ts";
import { loadAgainWhereTheWalkLeft } from "../corpus/walk-start.ts";
import type { ChildRun, During, Listening, Noted, Own, Reached, Signal, WithStdout } from "./a11-1191-browser-end.types.ts";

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
  return async (type, crashing = page) => {
    const ended = type === "renderer" ? crashing.waitForEvent("crash") : new Promise((done) => browser.once("disconnected", done));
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
  await own(() => "load", async ({ page, watch, signal }) => {
    await signal("renderer");
    openingAgain(page);
    expect(watch.take()).toEqual([]);
  });
});

test("a browser that ended before the page was opened stays noted", async () => {
  await own(() => "load", async ({ page, watch, signal }) => {
    await signal("browser");
    openingAgain(page);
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

const ONCE = "https://crashes.once/";
const LOADING = `${ONCE}still-loading.png`;

/** A new page in the context of `page` whose first load of `ONCE` ends its tab by a signal of `browser`, while the document still waits for its image. Make it before a crash: a context with a crashed tab takes no route.
 * The signal ends every tab's process, so `page` is closed: only the tab that is opening is there to crash. */
async function crashesOnce({ browser, page }: Own): Promise<Page> {
  const context = page.context();
  let isFirst = true;
  const fresh = await context.newPage();
  await page.close();  await context.route(ONCE, (route) => route.fulfill({ contentType: "text/html", body: `<p>a page</p><img src="${LOADING}" alt="">` }));
  await context.route(LOADING, async (route) => {
    if (!isFirst) return route.fulfill({ status: 404 });
    isFirst = false;
    const loading = route.request().frame().page();
    await (await signaller(browser, loading))("renderer", loading);
  });
  return fresh;
}

test("open.ts forgets the tab that crashed while it opened the page", async () => {
  await own(() => "load", async (watchedBrowser) => {
    const { opens } = await openPage(await crashesOnce(watchedBrowser), ONCE, { restMs: 10, waitForListener: false });
    expect(opens).toBe(2);
    expect(watchedBrowser.watch.take()).toEqual([]);
  });
});

test("a tab that crashed while the page came to rest, which open.ts does not open again, stays noted", async () => {
  await own(() => "load", async ({ browser, page, watch, signal }) => {
    page.once("load", () => { void signal("renderer"); });
    const { opens } = await openPage(page, `data:text/html,<p>a page in ${browser.version()}</p>`, { restMs: 2000, restCapMs: 4000, waitForListener: false });
    expect(opens).toBe(1);
    expect(watch.take().map((end) => end.ended)).toEqual(["page"]);
  });
});

test("a tab that crashed while a second load opened it stays noted, the page having been read before, and says it opened twice", async () => {
  await own(() => "Tab walk", async (watchedBrowser) => {
    await loadAgainWhereTheWalkLeft(await crashesOnce(watchedBrowser), ONCE);
    expect(watchedBrowser.watch.take().map((end) => end.ended)).toEqual(["page"]);
    const opened = test.info().attachments.filter((a) => a.name === "test-opens.json").map((a) => JSON.parse(String(a.body)) as unknown);
    expect(opened).toEqual([{ opens: 2 }]);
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

const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");
const LINKS = '<a href="#one">One</a> <a href="#two">Two</a>';
const CRASHES = `${LINKS}<script>document.querySelector("a[href='#two']").addEventListener("focus", () => fetch("/reached"), { once: true });</script>`;

test("the corpus walk attaches its browser's crash, and an empty note where it stayed", async ({}, info) => {
  test.info().skip(process.platform !== "linux", "a browser's processes are signalled");
  test.setTimeout(240_000);
  const got = await attachedByTheCorpusWalk(info.outputPath("corpus"), info.outputPath("pages.json"));
  expect(got).toEqual([[{ ended: "page", phase: "Tab walk" }], []]);
});

/** What the corpus project attaches as `test-browser-end.json` for the two served pages, run on its own into `output`, with their list written to `pages`. */
async function attachedByTheCorpusWalk(output: string, pages: string): Promise<Noted[]> {
  const run: ChildRun = {};
  const server = servePages(() => { endTabsUnder(run.pid ?? 0); });
  await new Promise<void>((listening) => { server.listen(0, "127.0.0.1", listening); });
  const { port } = server.address() as Listening;
  writeFileSync(pages, JSON.stringify(["crashes", "calm"].map((name) => ({ address: `http://127.0.0.1:${port}/${name}` }))));
  const running = startCorpusProject(output, pages);
  run.pid = running.child.pid;
  const { stdout } = await outputOf(running);
  server.close();
  return notedIn(JSON.parse(stdout) as JSONReport);
}

/** Serves a page that calls `reached` once the Tab walk is on its second link, and a calm one. */
function servePages(reached: Reached) {
  return createServer((request, response) => {
    if (request.url === "/reached") reached();
    response.writeHead(200, { "content-type": "text/html" });
    response.end(`<!doctype html><title>t</title>${request.url === "/crashes" ? CRASHES : LINKS}`);
  });
}

/** Starts the corpus project over `pages` into `output`, outside any Foresay run. */
function startCorpusProject(output: string, pages: string) {
  const outer = Object.entries(process.env).filter(([key]) => !key.startsWith("ANNOUNCEMENT_EMULATOR"));
  const environment = { ...Object.fromEntries(outer), CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=json", `--output=${output}`];
  return promisify(execFile)(process.execPath, commandLine, { cwd: suite, env: environment, maxBuffer: 1 << 26 });
}

/** What `running` printed: a run with a failed test ends with an error, and still reports. */

async function outputOf(running: Promise<WithStdout>): Promise<WithStdout> {
  try {
    return await running;
  } catch (error) {
    return error as WithStdout;
  }
}

function notedIn(report: JSONReport): Noted[] {
  return report.suites.flatMap((s) => s.specs).map((spec) => {
    const found = spec.tests[0]?.results.at(-1)?.attachments.find((a) => a.name === "test-browser-end.json");
    return found?.body ? endsIn(found.body) : "not attached";
  });
}

function endsIn(body: string): Noted {
  const ends = JSON.parse(Buffer.from(body, "base64").toString()) as BrowserEnd[];
  return ends.map(({ ended, phase }) => ({ ended, phase }));
}

/** Ends every tab under `top` as 18527's ends, by SIGTRAP. */
function endTabsUnder(top: number): void {
  const renderers = treeOf(processes(), top).filter((pid) => readOrEmpty(`/proc/${pid}/cmdline`).includes("--type=renderer"));
  for (const pid of renderers) process.kill(pid, "SIGTRAP");
}

function processes(): Processes {
  const listed = readdirSync("/proc").filter((entry) => /^\d+$/.test(entry));
  return new Map(listed.map((entry) => [Number(entry), { name: "", ppid: parentOf(entry) }]));
}

function parentOf(pid: string): number {
  const stat = readOrEmpty(`/proc/${pid}/stat`);
  return Number(stat.slice(stat.lastIndexOf(")") + 1).trim().split(" ", 2)[1] ?? 0);
}

function readOrEmpty(path: string): string {
  try {
    return readFileSync(path, "utf8");
  } catch {
    return "";
  }
}
