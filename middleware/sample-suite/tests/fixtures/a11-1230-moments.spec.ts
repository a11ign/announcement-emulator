import { execFile } from "node:child_process";
import { cpSync, existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import type { AddressInfo } from "node:net";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import { expect, test, type TestInfo } from "@playwright/test";

import type { Both, Made, Note, Reading, Serving, ShownAt } from "./a11-1230-moments.types.ts";

/**
 * A11-1230: the corpus walk makes each step at the age of the page at which the box made it. Made pages (../../pages/a11-1230) show a counter, a text that types itself and a carousel, and tell what they showed at each
 * step; the corpus project walks them with made ages, without them, and with no held clock.
 */
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

/** Each test starts another Playwright on the corpus project, to check how the repository measures Foresay. A copy of the suite outside it (the packed demo) has its own node_modules, which the old walk's copy would load twice. */
const isInRepository = existsSync(join(suite, "..", "agreement", "production_exam.sh"));
test.beforeEach(() => {
  test.info().skip(!isInRepository, "tests how the repository measures Foresay, so it runs in the repository alone");
});

const TABS = [8500, 11_500, 13_500, 15_500];
const LINKS = ["one", "two", "three", "four"];
/** past the 160 presses of the walk at its own pace, which go on from the last age at `tabGap` and so wait for nothing */
const WALKED = { lists: 6000, tabs: TABS, tabGap: 50, escape: 65_500, typing: 68_500 };
const COUNTER: Made = { name: "counter", moments: WALKED };
const TYPED: Made = { name: "typed", moments: WALKED };
const CAROUSEL: Made = { name: "carousel", moments: { ...WALKED, escape: 4500, typing: 6500, reloadedBeforeEscape: true } };
/** the reading of the second link ends after the third press was due, and before the fourth is */
const SLOW: Made = { name: "slow", moments: { ...WALKED, tabs: [8000, 8600, 9200, 12_000] } };
/** never rests, and the box read its lists while it still turned */
const TURNING: Made = { name: "turning", moments: { ...WALKED, lists: 7000 } };
/** how near the box's age a step is to be made */
const NEAR_MS = 100;

const SLIDES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"];
const SHOWN: Record<string, ShownAt> = {
  counter: (age) => String(Math.floor(age / 1000)),
  turning: (age) => String(Math.floor(age / 1000)),
  typed: (age) => "abcdefghijklmnopqrstuvwxyz".slice(0, Math.floor(age / 1000)),
  carousel: (age) => SLIDES[Math.floor(age / 2000) % SLIDES.length],
};

test("a walk with the page's clock held makes each step at the box's age of the page, and without the ages it does not", async ({}, info) => {
  test.info().skip(process.platform !== "linux", "Chromium lets nobody else draw its frames on macOS");
  test.setTimeout(900_000);
  const paced = await walk(info, { clock: "1", pages: [COUNTER, TYPED, CAROUSEL, SLOW, TURNING], holdsMoments: true });
  const unpaced = await walk(info, { clock: "1", pages: [COUNTER, TYPED, CAROUSEL], holdsMoments: false });
  for (const made of [COUNTER, TYPED, CAROUSEL]) assertAtTheBoxsAges(made, { paced, unpaced });
  expect(toldBy(paced.notes, TURNING).map((note) => Math.abs(note.age - (stepsOf(TURNING).find(([step]) => step === note.step)?.[1] ?? 0))).filter((off) => off > NEAR_MS), "a page that never rests is waited for no longer than the box's lists").toEqual([]);
  expect([loadsOf(paced, CAROUSEL), loadsOf(unpaced, CAROUSEL), loadsOf(paced, COUNTER)], "loaded again before Escape only where the box did").toEqual([2, 1, 1]);
  assertWaitsForTheReading(paced.notes);
});

test("a walk by the real clock waits for no age", async ({}, info) => {
  test.setTimeout(300_000);
  const unheld = await walk(info, { clock: "", pages: [CAROUSEL, COUNTER], holdsMoments: true });
  const [first = Infinity, second = Infinity] = toldBy(unheld.notes, CAROUSEL).map((note) => note.age);
  const [firstAsked = 0, secondAsked = 0] = TABS;
  expect(first, "the first Tab does not wait for its age").toBeLessThan(firstAsked - NEAR_MS);
  expect(second - first, "nor does the next one").toBeLessThan((secondAsked - firstAsked) / 2);
  expect(loadsOf(unheld, CAROUSEL), "loaded no more often than the page the box did not load again").toBe(loadsOf(unheld, COUNTER));
});

/** A walk.ts as it was before it took a wait before a press: what production_exam.sh puts in the suite for its old-walk side. */
const OLD_WALK = `export const TAB_PACE_MS = 300;
export async function tabThrough(page) {
  for (let press = 0; press < 5; press += 1) {
    await page.keyboard.press("Tab");
    await page.waitForTimeout(TAB_PACE_MS);
  }
  return { stops: [], ended: "cap", hasLeft: false };
}
`;

test("the corpus test still loads with the earlier walk of the old-walk side, which keeps no ages", async ({}, info) => {
  test.setTimeout(300_000);
  const old = info.outputPath("old-walk-suite");
  for (const entry of readdirSync(suite)) if (entry !== "test-results") cpSync(join(suite, entry), join(old, entry), { recursive: true });
  writeFileSync(join(old, "tests", "corpus", "walk.ts"), OLD_WALK);
  const clock = process.platform === "linux" ? "1" : "";
  const walked = await walk(info, { clock, pages: [COUNTER], holdsMoments: true, from: old });
  rmSync(old, { recursive: true, force: true });
  const typing = toldBy(walked.notes, COUNTER).find((note) => note.step === "typing");
  expect(typing?.age, "typed, and waited for no age of the box's").toBeLessThan(COUNTER.moments.typing - NEAR_MS);
});

/** The page of `made` showed, at each step of the `paced` walk, what it shows at the box's age, and other things in the `unpaced` one. */
function assertAtTheBoxsAges(made: Made, { paced, unpaced }: Both): void {
  const expected = stepsOf(made).map(([step, age]) => [step, SHOWN[made.name]?.(age)]);
  const told = toldBy(paced.notes, made);
  expect(shownBy(told), `${made.name}, at the box's ages`).toEqual(expected);
  expect(told.map((note, at) => Math.abs(note.age - (stepsOf(made)[at]?.[1] ?? 0))).filter((off) => off > NEAR_MS), `${made.name}: ms off the box's ages`).toEqual([]);
  expect(shownBy(toldBy(unpaced.notes, made)), `${made.name}, with the pace taken out`).not.toEqual(expected);
}

const shownBy = (notes: Note[]) => notes.map((note) => [note.step, note.shown]);

/** Among `notes`, the key after a reading that outlasts the box's gap comes once the reading has ended, and the one after it is back on its age. */
function assertWaitsForTheReading(notes: Note[]): void {
  expect(notes.filter((note) => note.step === "early"), "no Tab was pressed while a reading was under way").toEqual([]);
  const [, second = 0, third = 0, fourth = 0] = toldBy(notes, SLOW).map((note) => note.age);
  expect(third - second).toBeGreaterThanOrEqual(1500);
  expect(Math.abs(fourth - (SLOW.moments.tabs.at(-1) ?? 0)), `the fourth Tab at ${fourth} ms`).toBeLessThanOrEqual(NEAR_MS);
}

/** Each step the page of `made` tells of, with the age its walk was given in its `moments`. */
function stepsOf({ moments }: Made): [string, number][] {
  const links = LINKS.map((link, at): [string, number] => [link, moments.tabs[at] ?? 0]);
  return [...links, ["escape", moments.escape], ["typing", moments.typing]];
}

/** What the page of `made` told, among `notes`, at its links, at the first Escape of the walk's two after it, and at the typing. */
function toldBy(notes: Note[], made: Made): Note[] {
  const ofPage = notes.filter((note) => note.page === `/${made.name}.html`);
  const links = LINKS.map((link) => ofPage.find((note) => note.step === link));
  const escape = ofPage.filter((note) => note.step === "escape").at(-2);
  return [...links, escape, ofPage.find((note) => note.step === "typing")].filter((note) => note !== undefined);
}

const loadsOf = ({ loads }: Serving, made: Made) => loads.filter((path) => path === `/${made.name}.html`).length;

/** The corpus project over the made pages of `reading`, into the output folder of `info`: an agreement run as the walk sees one, with no Foresay attached. */
async function walk(info: TestInfo, reading: Reading): Promise<Serving> {
  const serving = await servePages();
  await closingAfter(serving, runCorpusProject(info, reading, serving.origin));
  return serving;
}

async function closingAfter({ server }: Serving, work: Promise<void>): Promise<void> {
  try {
    await work;
  } finally {
    server.close();
  }
}

async function runCorpusProject(info: TestInfo, { clock, pages, holdsMoments, from = suite }: Reading, origin: string): Promise<void> {
  const name = `${clock || "unheld"}-${holdsMoments}`;
  const listed = info.outputPath(`pages-${name}.json`);
  const entries = pages.map((made) => ({ address: `${origin}/${made.name}.html`, ...(holdsMoments && { moments: made.moments }) }));
  writeFileSync(listed, JSON.stringify(entries));
  const outer = Object.entries(process.env).filter(([key]) => !key.startsWith("ANNOUNCEMENT_EMULATOR"));
  const environment = { ...Object.fromEntries(outer), AE_PAGE_CLOCK: clock, ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: listed, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const output = info.outputPath(`walk-${name}`);
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=2", "--reporter=line", `--output=${output}`];
  await promisify(execFile)(process.execPath, commandLine, { cwd: from, env: environment, maxBuffer: 1 << 26 });
}

/** Serves the made pages, and keeps what they tell and how often each is asked for. */
async function servePages(): Promise<Serving> {
  const notes: Note[] = [];
  const loads: string[] = [];
  const server = createServer((request, response) => {
    const { pathname, searchParams } = new URL(request.url ?? "/", "http://made");
    if (pathname === "/note") notes.push(noteOf(searchParams));
    const isPage = pathname.endsWith(".html");
    if (isPage) loads.push(pathname);
    response.writeHead(200, { "content-type": "text/html", "cache-control": "no-store" }).end(isPage ? pageAt(pathname) : "");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address() as AddressInfo;
  return { server, notes, loads, origin: `http://127.0.0.1:${port}` };
}

const pageAt = (pathname: string) => readFileSync(join(suite, "pages", "a11-1230", pathname.slice(1)));

const noteOf = (told: URLSearchParams): Note => ({ page: told.get("page") ?? "", step: told.get("step") ?? "", age: Number(told.get("age")), shown: told.get("shown") ?? "" });
