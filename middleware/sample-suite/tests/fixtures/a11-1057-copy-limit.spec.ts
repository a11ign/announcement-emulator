import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";

import { expect, type Page, test } from "@playwright/test";

import { copyLimitOf, kernelEnd, watchMemory } from "../corpus/memory.ts";
import type { CopyLimit } from "../corpus/memory.types.ts";
import { openPage } from "../corpus/open.ts";
import { waitForSettle } from "../corpus/settle.ts";
import type { AttachedResult, CopyResult } from "./a11-1057-copy-limit.types.ts";

// The corpus walk in a copy the kernel holds to a limit (A11-1057, ../corpus/memory.ts; agreement/copy_limit.py). The kernel's side is a file here: its count of kills is what a test writes into it, and a tab is
// ended by the browser's own `Page.crash`. The real limit is agreement/test_a11_1057_two_copies.py's.

function copy(over: string[] = []): CopyLimit & CopyResult {
  const notes = mkdtempSync(join(tmpdir(), "notes-"));
  const events = join(notes, "memory.events");
  let kills = 2;      // what was killed before this test is not its own
  const write = () => writeFileSync(events, `oom 9\noom_kill ${kills}\n`);
  write();
  const path = join(notes, `${test.info().testId}.json`);
  return { limitMb: 700, events, notes, over, kill: () => { kills += 1; write(); }, note: () => (existsSync(path) ? JSON.parse(readFileSync(path, "utf8")) : null) };
}

const watched = (page: Page, held: CopyLimit, extra = {}) => watchMemory({ browser: page.context().browser()!, context: page.context(), info: test.info(), address: "a page", copy: held, everyMs: 50, ...extra });
const attached = () => JSON.parse(test.info().attachments.findLast((a) => a.name === "test-memory.json")!.body!.toString()) as AttachedResult;
const crash = async (page: Page) => {
  const crashed = page.waitForEvent("crash");
  // never answered: the tab that would answer it is the one that ends
  (await page.context().newCDPSession(page)).send("Page.crash").catch(() => {});
  await crashed;
};

test("the copy's limit is read from what copy_limit.py sets, and there is none without it", () => {
  const environment = { COPY_LIMIT_MB: "700", COPY_LIMIT_EVENTS: "/e", COPY_LIMIT_NOTES: "/n", COPY_LIMIT_OVER: '["a"]' };
  expect(copyLimitOf(environment)).toEqual({ limitMb: 700, events: "/e", notes: "/n", over: ["a"] });
  expect(copyLimitOf({ ...environment, COPY_LIMIT_MB: undefined })).toBeUndefined();
});

test("a page is noted while it is open, and the note goes where nothing was killed", async ({ page }) => {
  const held = copy();
  const watch = await watched(page, held);
  expect(held.note()).toEqual({ address: "a page", from: 2 });
  await watch.finish();
  expect(held.note()).toBeNull();
  expect(attached().overLimit).toBeUndefined();
});

test("a tab the kernel ended fails its test as not read, over the limit", async ({ page }) => {
  const held = copy();
  const watch = await watched(page, held);
  held.kill();
  await crash(page);
  await expect(watch.finish()).rejects.toThrow("a page: not read, over its memory limit of 700 MB");
  expect(attached().overLimit!.mb).toBe(700);
  expect(held.note()).toEqual({ address: "a page", from: 2, to: 3, over: true });
});

test("a page opened after the watch began is watched too", async ({ context, page }) => {
  const held = copy();
  const watch = await watched(page, held);
  const second = await context.newPage();
  held.kill();
  await crash(second);
  await expect(watch.finish()).rejects.toThrow(/over its memory limit/);
});

test("where something else was ended the test passes, and its note stays for copy_limit.py", async ({ page }) => {
  const held = copy();
  const watch = await watched(page, held);
  held.kill();
  await watch.finish();
  expect(held.note()).toEqual({ address: "a page", from: 2, to: 3, over: false });
  expect(attached().overLimit).toBeUndefined();
});

test("a page the kernel ended is closed at once, and a call that waits on it is over", async ({ page }) => {
  const held = copy();
  const watch = await watched(page, held);
  const session = await page.context().newCDPSession(page);
  // a CDP session's call is one that the crash alone does not fail
  const waiting = expect(session.send("Runtime.evaluate", { expression: "new Promise(() => {})", awaitPromise: true })).rejects.toThrow();
  const closed = new Promise((done) => page.once("close", done));      // `waitForEvent` would fail on the crash before it
  held.kill();
  await crash(page);
  await waiting;
  await closed;
  expect(page.isClosed()).toBe(true);
  await expect(watch.finish()).rejects.toThrow("a page: not read, over its memory limit of 700 MB");
});

test("a page that crashed before anything was killed is not what a later kill is laid to", async ({ context, page }) => {
  const held = copy();
  const watch = await watched(page, held);
  await crash(page);
  expect(page.isClosed()).toBe(false);
  held.kill();
  await page.close();
  await context.newPage();
  await watch.finish();
  expect(attached().overLimit).toBeUndefined();
  expect(held.note()).toEqual({ address: "a page", from: 2, to: 3, over: false });
});

test("the end of one test's tab is not the next test's, also where the next copy has no limit", async ({ context, page }) => {
  const held = copy();
  const watch = await watched(page, held);
  held.kill();
  await crash(page);
  await expect(watch.finish()).rejects.toThrow(/over its memory limit/);
  expect(kernelEnd.ended).toBe(true);
  const next = await watchMemory({ browser: context.browser()!, context, info: test.info(), address: "the next page", copy: undefined });
  expect(kernelEnd.ended).toBe(false);
  await next.finish();
});

test("a tab the kernel ended while its page loads is not opened again", async ({ context, page }) => {
  const held = copy();
  const watch = await watched(page, held);
  let asked = 0;
  await context.route("**/a11-1181/loading.html", (route) => { asked += 1; return route.fulfill({ contentType: "text/html", body: '<title>t</title><img src="never.png">' }); });
  await context.route("**/a11-1181/never.png", async () => {      // never answered: the tab ends while its load is not over
    held.kill();
    await crash(page);
  });
  await expect(openPage(page, "/a11-1181/loading.html")).rejects.toThrow("Page crashed");      // the error open.ts opens a page again for
  expect(asked).toBe(1);
  await expect(watch.finish()).rejects.toThrow(/over its memory limit/);
});

test("the wait for a page to rest ends where its page is closed", async ({ page }) => {
  await page.route("**/a11-1181/still.html", async (route) => {
    await route.fulfill({ contentType: "text/html", body: "<title>t</title><p>t</p>" });
    setTimeout(() => void page.close(), 300);
  });
  await expect(openPage(page, "/a11-1181/still.html", { restMs: 60_000, restCapMs: 20_000 })).rejects.toThrow("was closed before it came to rest");
});

test("a tab that crashes while the walk waits for it to settle ends the wait with its own error", async ({ page }) => {
  await page.goto("/a11-1181/still.html");
  const settling = expect(waitForSettle(page, { capMs: 60_000 })).rejects.toThrow(/crash/i);
  await crash(page);
  await settling;
});

test("a tab that crashed with nothing killed is not over the limit", async ({ page }) => {
  const held = copy();
  const watch = await watched(page, held);
  await crash(page);
  await watch.finish();
  expect(attached().overLimit).toBeUndefined();
});

test("a browser that cannot be read still says its tab was ended", async ({ page }) => {
  const held = copy();
  const watch = await watched(page, held, { root: join(tmpdir(), "no-such-proc") });
  held.kill();
  await crash(page);
  await expect(watch.finish()).rejects.toThrow(/over its memory limit/);
  expect(attached().overLimit!.mb).toBe(700);
});

test("a page an earlier run of the copy could not hold is reported over the limit, and not watched", async ({ page }) => {
  const held = copy(["a page"]);
  await expect(watched(page, held)).rejects.toThrow("a page: not read, over its memory limit of 700 MB");
  expect(attached().overLimit!.mb).toBe(700);
  expect(held.note()).toBeNull();
});

test("in a limited copy the poll ends no tab: the kernel does", async ({ page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  await page.goto("/a11-1057/still.html");
  const watch = await watched(page, copy(), { limitMb: 1 });
  await page.waitForTimeout(300);
  await watch.finish();
  expect(page.isClosed()).toBe(false);
  expect(attached().overLimit).toBeUndefined();
});
