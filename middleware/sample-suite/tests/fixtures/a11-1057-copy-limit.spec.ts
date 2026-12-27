import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { test, expect, type Page } from "@playwright/test";
import { copyLimitOf, watchMemory, type CopyLimit } from "../corpus/memory.ts";

// The corpus walk in a copy the kernel holds to a limit (A11-1057, ../corpus/memory.ts; agreement/copy_limit.py). The kernel's side is a file here: its count of kills is what a test writes into it, and a tab is
// ended by the browser's own `Page.crash`. The real limit is agreement/test_a11_1057_two_copies.py's.

function copy(over: string[] = []): CopyLimit & { kill: () => void; note: () => unknown } {
  const notes = mkdtempSync(join(tmpdir(), "notes-"));
  const events = join(notes, "memory.events");
  let kills = 2;      // what was killed before this test is not its own
  const write = () => writeFileSync(events, `oom 9\noom_kill ${kills}\n`);
  write();
  const path = join(notes, `${test.info().testId}.json`);
  return { limitMb: 700, events, notes, over, kill: () => { kills += 1; write(); }, note: () => (existsSync(path) ? JSON.parse(readFileSync(path, "utf8")) : null) };
}

const watched = (page: Page, held: CopyLimit, extra = {}) => watchMemory({ browser: page.context().browser()!, context: page.context(), info: test.info(), address: "a page", copy: held, everyMs: 50, ...extra });
const attached = () => JSON.parse(test.info().attachments.filter((a) => a.name === "test-memory.json").at(-1)!.body!.toString()) as { overLimit?: { mb: number } };
const crash = async (page: Page) => {
  const crashed = page.waitForEvent("crash");
  // never answered: the tab that would answer it is the one that ends
  (await page.context().newCDPSession(page)).send("Page.crash").catch(() => {});
  await crashed;
};

test("the copy's limit is read from what copy_limit.py sets, and there is none without it", () => {
  const env = { COPY_LIMIT_MB: "700", COPY_LIMIT_EVENTS: "/e", COPY_LIMIT_NOTES: "/n", COPY_LIMIT_OVER: '["a"]' };
  expect(copyLimitOf(env)).toEqual({ limitMb: 700, events: "/e", notes: "/n", over: ["a"] });
  expect(copyLimitOf({ ...env, COPY_LIMIT_MB: undefined })).toBeUndefined();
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

test("a crashed page that was closed and opened again is not what a kill is laid to", async ({ context, page }) => {
  const held = copy();
  const watch = await watched(page, held);
  held.kill();
  await crash(page);
  await page.close();
  await context.newPage();
  await watch.finish();
  expect(attached().overLimit).toBeUndefined();
  expect(held.note()).toEqual({ address: "a page", from: 2, to: 3, over: false });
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
