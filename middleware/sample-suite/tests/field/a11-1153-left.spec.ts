import { execFile } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";
import { test, expect, type Page } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";
import { takeNotes } from "../corpus/left.ts";
import { openPage } from "../corpus/open.ts";
import { loadAgainAsTheBoxDid } from "../corpus/walk-start.ts";
import { tabThrough } from "../corpus/walk.ts";

// A11-1153: what the corpus walk notes of a page that goes away between the end of its load and its last Tab (../corpus/left.ts).
// npx playwright test --config playwright.plain.config.ts --project=field a11-1153
const START = "/a11-1153-left/start.html";

test.beforeEach(async ({ page }) => {
  takeNotes();
  // `gone.html` is answered 404 with an empty body, as a saved page's server answers an address it does not have
  await page.route("**/a11-1153-left/*", (route) => route.request().url().includes("gone.html")
    ? route.fulfill({ status: 404, body: "" })
    : route.fulfill({ contentType: "text/html", body: `<!doctype html><h1>Stock room</h1><a href="#one">One</a> <a href="#two">Two</a>` }));
  await openPage(page, START, { restMs: 100 });
});

/** The kinds noted once the page has had time to tell what happened to it. */
async function noted(page: Page): Promise<string[]> {
  if (!page.isClosed()) await page.waitForTimeout(500).catch(() => undefined);      // a crashed page cannot be waited on
  return takeNotes().map((note) => note.kind);
}

const goTo = (page: Page, address: string) => page.evaluate((to) => { setTimeout(() => { location.href = to; }, 0); }, address);

test("another document is noted", async ({ page }) => {
  await goTo(page, "/a11-1153-left/other.html");
  await page.waitForURL("**/other.html");
  expect(await noted(page)).toEqual(["another-document"]);
});

test("an address answered 404 with an empty body is noted", async ({ page }) => {
  await goTo(page, "/a11-1153-left/gone.html");
  await page.waitForTimeout(1000);
  expect(await noted(page)).toEqual(["another-document"]);
});

test("a page that closed is noted", async ({ page }) => {
  await page.close();
  expect(await noted(page)).toEqual(["closed"]);
});

test("a page that crashed is noted", async ({ page }) => {
  const session = await page.context().newCDPSession(page);
  const crashed = page.waitForEvent("crash");
  void session.send("Page.crash").catch(() => undefined);      // never answered
  await crashed;
  expect(takeNotes().map((note) => note.kind)).toEqual(["crashed"]);
});

test("a change of address within one document is not noted", async ({ page }) => {
  await page.evaluate(() => { history.pushState(null, "", "?q=a"); history.replaceState(null, "", "?q=ab"); location.hash = "two"; });
  expect(await noted(page)).toEqual([]);
});

test("the loop's own second load is not noted", async ({ page }) => {
  const again = await loadAgainAsTheBoxDid(page, START, { scrollY: 0, loadAgain: true });
  expect(await noted(again)).toEqual([]);
});

test("the second load is watched in its turn, and what went before it is kept", async ({ page }) => {
  await goTo(page, "/a11-1153-left/other.html");
  await page.waitForURL("**/other.html");
  await page.waitForTimeout(500);
  const again = await loadAgainAsTheBoxDid(page, START, { scrollY: 0, loadAgain: true });
  await goTo(again, "/a11-1153-left/other.html");
  await again.waitForURL("**/other.html");
  expect(await noted(again)).toEqual(["another-document", "another-document"]);
});

test("a document that comes in the middle of the Tab walk is noted", async ({ page }) => {
  await page.evaluate(() => { addEventListener("keyup", () => { location.href = "/a11-1153-left/gone.html"; }, { once: true }); });
  // the walk itself may throw where its own question meets the page as it leaves
  await tabThrough(page, { tabs: 4, waitForReading: false }).catch(() => undefined);
  expect(await noted(page)).toEqual(["another-document"]);
});

const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

/** What the corpus project attaches as `test-left.json` for each of `addresses`, run on its own as a11-940-memory-walk.spec.ts runs it. */
async function attachedBy(addresses: string[], pages: string, output: string): Promise<string[][]> {
  writeFileSync(pages, JSON.stringify(addresses.map((address) => ({ address }))));
  const env = { ...process.env, CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const args = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=json", `--output=${output}`];
  const { stdout } = await promisify(execFile)(process.execPath, args, { cwd: suite, env, maxBuffer: 1 << 26 }).catch((error: { stdout: string }) => error);
  const specs = (JSON.parse(stdout) as JSONReport).suites.flatMap((s) => s.specs);
  return specs.map((spec) => {
    const body = spec.tests[0]!.results.at(-1)!.attachments.find((a) => a.name === "test-left.json")!.body!;
    return (JSON.parse(Buffer.from(body, "base64").toString()) as { kind: string }[]).map((note) => note.kind);
  });
}

// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none, since the walk is a run of its own
test("the corpus walk attaches what left before its last Tab, and nothing that left after it", async ({}, info) => {
  test.setTimeout(240_000);      // two walks in full
  const got = await attachedBy(["/a11-1153/leaves-before-the-walk.html", "/a11-1153/leaves-when-typed-into.html"], info.outputPath("pages.json"), info.outputPath("corpus"));
  expect(got).toEqual([["another-document"], []]);
});
