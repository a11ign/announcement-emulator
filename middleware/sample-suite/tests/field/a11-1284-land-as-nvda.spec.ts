import { execFile } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

import { expect, type Page, test, type TestInfo } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";

import { reachField, walkField } from "../corpus/field.ts";
import { ASKED_AFTER_MS, LIMIT_MS, QUIET_MS } from "../corpus/landing/landing.ts";
import { controlHomeBeforeField, holdKeysFromThePage } from "../corpus/start.ts";
import type { WithStdout } from "./a11-1123-reach-as-nvda.types.ts";
import type { Moments, Noted } from "./a11-1284-land-as-nvda.types.ts";

/**
 * A11-1284: the walk lands on its field as the box does: `Control+Home` before the field is chosen, and no focus while the page still answers the scroll to it.
 * npx playwright test --config playwright.plain.config.ts --project=field a11-1284
 * The `Control+Home` is the corpus walk's own, so its test runs that project itself, over a page whose field takes no text where it is focused with the page scrolled, which the walk's last Tab leaves it.
 * The words NVDA's code says of these pages are in middleware/runtime/test_a11_1284_land_as_nvda.py.
 */
const WINDOW = { width: 1912, height: 948 };
const pageFile = (address: string) => fileURLToPath(new URL(`../../pages${new URL(address).pathname}`, import.meta.url));
test.use({ viewport: WINDOW });
test.beforeEach(async ({ page }) => {
  await page.route("**/a11-1284/*.html", (route) => route.fulfill({ path: pageFile(route.request().url()) }));
});

/** Reaches the walk's field of `page` as an agreement run does. */
const reach = async (page: Page) => reachField(await walkField(page), { waitForReading: true });

/** Goes in `page` to `name`, reaches its field, and gives what was reached and how long after the scroll the focus came (0 where nothing scrolled). */
async function land(page: Page, name: string) {
  await page.goto(`/a11-1284/${name}.html`);
  await page.evaluate(() => {
    const moments: Moments = {};
    Object.assign(globalThis, { moments });
    addEventListener("scroll", () => { moments.scrolledAt ??= performance.now(); });
    addEventListener("focusin", () => { moments.focusedAt ??= performance.now(); });
  });
  const reached = await reach(page);
  const { scrolledAt, focusedAt } = await page.evaluate(() => (globalThis as unknown as Noted).moments);
  return { reached, waitedMs: Number(focusedAt) - Number(scrolledAt ?? focusedAt) };
}

const isInView = (page: Page) => page.locator("#field").evaluate((field) => { const { top, bottom } = field.getBoundingClientRect(); return top >= 0 && bottom <= innerHeight; });

test("a page that puts content in above the field it is scrolled to has done so before the focus, which brings the field back", async ({ page }) => {
  const { reached, waitedMs } = await land(page, "grows");
  await sleep(500);

  expect(reached).toEqual({ reached: "focused" });
  expect(await isInView(page)).toBe(true);
  expect(waitedMs).toBeGreaterThanOrEqual(QUIET_MS);
});

test("a page that changes nothing is focused with no wait for quiet", async ({ page }) => {
  const { reached, waitedMs } = await land(page, "still");

  expect(reached).toEqual({ reached: "focused" });
  expect(waitedMs, "less than any wait for quiet takes").toBeLessThan(ASKED_AFTER_MS + QUIET_MS);
});

test("a page that never stops changing is focused at the limit, and the walk says so", async ({ page }) => {
  await page.goto("/a11-1284/restless.html");
  const started = Date.now();

  expect(await reach(page)).toEqual({ reached: "focused", isAtLimit: true });
  expect(Date.now() - started).toBeGreaterThanOrEqual(LIMIT_MS);
});

test("outside an agreement run nothing is waited for", async ({ page }) => {
  await page.goto("/a11-1284/restless.html");
  const started = Date.now();

  expect(await reachField(await walkField(page), { waitForReading: false })).toEqual({ reached: "focused" });
  expect(Date.now() - started).toBeLessThan(LIMIT_MS);
});

/** Shows `html` in `page`, on an address of its own. */
const show = async (page: Page, html: string) => {
  await page.goto("/a11-1284/still.html");
  await page.setContent(`<!doctype html>${html}`);
};

for (const [what, html] of [
  ["a change in a shadow root", `<div id="host"></div><input><script>const root = host.attachShadow({ mode: "open" }); root.innerHTML = "<p>0</p>"; setInterval(() => { root.firstChild.textContent += "."; }, 20);</script>`],
  ["an image that does not come", `<input><img src="/a11-1284/never.png" alt="" width="10" height="10">`],
] as const) {
  test(`what is waited for: ${what}`, async ({ page }) => {
    await page.route("**/never.png", () => {});
    await page.goto("/a11-1284/still.html");
    await page.setContent(`<!doctype html>${html}`, { waitUntil: "domcontentloaded" });

    const { isAtLimit } = await reach(page);

    expect(isAtLimit).toBe(true);
  });
}

for (const [what, html, isWaitedFor] of [
  ["one in view that does not come", `<input><img src="/a11-1284/never.png" loading="lazy" alt="" width="10" height="10">`, true],
  ["one that has come", `<input><img src="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg'/>" loading="lazy" alt="" width="10" height="10">`, false],
  ["an eager one far below, which does not wait to be scrolled to", `<input><div style="height: 9000px"></div><img src="/a11-1284/never.png" alt="" width="10" height="10">`, true],
  ["one with no box", `<input><img src="/a11-1284/never.png" loading="lazy" alt="" style="display: none">`, false],
  ["one far above the field", `<img src="/a11-1284/never.png" loading="lazy" alt="" width="10" height="10"><div style="height: 9000px"></div><input>`, false],
] as const) {
  test(`an image: ${what}`, async ({ page }) => {
    await page.route("**/never.png", () => {});
    await page.goto("/a11-1284/still.html");
    await page.setContent(`<!doctype html>${html}`, { waitUntil: "domcontentloaded" });

    const { isAtLimit } = await reach(page);

    expect(Boolean(isAtLimit)).toBe(isWaitedFor);
  });
}

test("a field that never comes to rest is focused once the limit has passed", async ({ page }) => {
  await show(page, `<style>@keyframes slide { to { transform: translateX(300px) } } input { animation: slide 170ms linear infinite alternate }</style><input>`);

  const { reached } = await reach(page);

  expect(reached).toBe("focused");
});

test("a lazy image far below the window is not waited for", async ({ page }) => {
  await page.route("**/never.png", () => {});
  await show(page, `<input><div style="height: 9000px"></div><img src="/a11-1284/never.png" loading="lazy" alt="" width="10" height="10">`);

  expect(await reach(page)).toEqual({ reached: "focused" });
});

test("a smooth scroll to the field has ended before the focus, which would end it at the window's edge", async ({ page }) => {
  await show(page, `<style>html { scroll-behavior: smooth }</style><div style="height: 2000px"></div><input id="field"><div style="height: 2000px"></div>`);

  await reach(page);

  const top = await page.locator("#field").evaluate((field) => field.getBoundingClientRect().top);
  expect(Math.abs(top - 464), "centred, to the pixel the scroll is rounded to").toBeLessThan(2);
});

test("a focused frame hears nothing of the Control+Home before the field", async ({ page }) => {
  await holdKeysFromThePage(page);
  await show(page, `<iframe srcdoc="<textarea></textarea><script>onkeydown = (event) => { parent.heard.push(event.key); };</script>"></iframe><script>var heard = [];</script>`);
  await page.frameLocator("iframe").locator("textarea").focus();

  await controlHomeBeforeField(page);

  expect(await page.evaluate(() => (globalThis as unknown as Noted).heard)).toEqual([]);
});

test("a smooth scroll of the page around a field's frame has ended before the focus", async ({ page }) => {
  await show(page, `<style>html { scroll-behavior: smooth }</style><div style="height: 2000px"></div><iframe srcdoc="<input>"></iframe><div style="height: 2000px"></div>`);

  await reach(page);

  const top = await page.locator("iframe").evaluate((frame) => frame.getBoundingClientRect().top);
  expect(top).toBeGreaterThan(0);
  expect(top).toBeLessThan(WINDOW.height - 150);
});

test("a page that leaves while it is waited for has its new document's field focused", async ({ page }) => {
  await page.route("**/next.html", (route) => route.fulfill({ contentType: "text/html", body: "<input>" }));
  await show(page, `<div style="height: 3000px"></div><input><div style="height: 3000px"></div><script>onscroll = () => { setInterval(() => document.body.append("."), 20); setTimeout(() => location.assign("/a11-1284/next.html"), 150); };</script>`);

  const { reached } = await reach(page);

  expect(reached).toBe("focused");
});

test("a look that fails partway through the wait ends the wait, and the field is focused", async ({ page }) => {
  await show(page, `<div style="height: 3000px"></div><input><div style="height: 3000px"></div><script>let looks = 0; onscroll = () => document.body.append("."); Object.defineProperty(document.documentElement, "outerHTML", { get() { if (++looks === 3) throw new Error("gone"); return this.innerHTML; } });</script>`);

  const { reached } = await reach(page);

  expect(reached).toBe("focused");
});

test("a field that no scroll brings into the window stays outside it", async ({ page }) => {
  const { reached } = await land(page, "fixed-above");

  expect(reached).toEqual({ reached: "focused" });
  expect(await isInView(page)).toBe(false);
});

const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

/** Runs the corpus project over the page at `address`, in an agreement run on a server of its own, and gives the errors of its walk. Its results are kept under `info`'s. */
async function walkCorpus(address: string, info: TestInfo): Promise<(string | undefined)[]> {
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify([{ address }]));
  const environment = { ...process.env, ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=json", `--output=${info.outputPath("corpus")}`];
  const { stdout } = await outputOf(commandLine, environment);
  const report = JSON.parse(stdout) as JSONReport;
  const results = report.suites.flatMap((s) => s.specs.flatMap((spec) => spec.tests.flatMap((t) => t.results.slice(-1))));
  return results.flatMap((result) => result.errors.map((error) => error.message));
}

/** What a run of `commandLine` in `environment` printed, also where it failed. */
async function outputOf(commandLine: string[], environment: NodeJS.ProcessEnv): Promise<WithStdout> {
  try {
    return await promisify(execFile)(process.execPath, commandLine, { cwd: suite, env: environment, maxBuffer: 1 << 26 });
  } catch (error) {
    return error as WithStdout;
  }
}

test("the corpus walk itself goes to the document's start before it scrolls to its field", async ({}, info) => {
  test.setTimeout(240_000);

  expect(await walkCorpus("/a11-1284/header.html", info)).toEqual([]);
});
