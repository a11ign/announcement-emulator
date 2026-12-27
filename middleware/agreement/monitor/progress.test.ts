// A11-1062: the reporter of a corpus reading (sample-suite/tests/corpus/progress.ts) over made-up Playwright results: each kind of failure both ways, a page that must give it and a healthy one that must not.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { TestResult } from "@playwright/test/reporter";
import ProgressReporter, { emptyLists, kindsOf, numberOf } from "../../sample-suite/tests/corpus/progress.ts";

const failed = (message: string, status: TestResult["status"] = "failed") => ({ status, errors: [{ message }] });

test("each failure has its kind, and a page that passed has none", () => {
  assert.deepEqual(kindsOf({ status: "passed", errors: [] }, false), []);
  assert.deepEqual(kindsOf(failed("page.goto: Page crashed"), false), ["browser-crashed"]);
  assert.deepEqual(kindsOf(failed("keyboard.press: Target page, context or browser has been closed"), false), ["browser-crashed"]);
  assert.deepEqual(kindsOf(failed("browserType.launch: Failed to launch the browser process"), false), ["browser-not-started"]);
  assert.deepEqual(kindsOf(failed("Test timeout of 270000ms exceeded. Target page, context or browser has been closed", "timedOut"), false), ["page-timed-out"]);
  assert.deepEqual(kindsOf(failed("http://example.org: not read, over its memory limit of 2000 MB"), true), ["memory-limit"]);
  assert.deepEqual(kindsOf(failed("expect(received).toBe(expected)"), false), ["page-failed"]);
  assert.deepEqual(kindsOf({ status: "interrupted", errors: [] }, false), ["page-failed"]);
});

const PHRASES = { lists: ["main landmark, list, with 4 items, Home, link"], frames: ["main landmark, video, frame"] };
const full = { headings: ["h"], links: ["l"], graphics: ["g"], landmarks: ["m"], formFields: ["f"], ...PHRASES };
const census = { heading: 1, link: 1, graphic: 1, landmark: 1 };

test("a list is found empty only where the same report shows the page has such elements", () => {
  assert.deepEqual(emptyLists({ lists: full, census }, true), []);
  for (const list of ["headings", "links", "graphics", "landmarks"]) {
    assert.deepEqual(emptyLists({ lists: { ...full, [list]: [] }, census }, true), [list], list);
    assert.deepEqual(emptyLists({ lists: { ...full, [list]: [] }, census: {} }, true), [], `${list}, and the page has none`);
  }
  assert.deepEqual(emptyLists({ lists: { ...full, formFields: [] }, census }, true), ["formFields"]);
  assert.deepEqual(emptyLists({ lists: { ...full, formFields: [] }, census }, false), []);
  assert.deepEqual(emptyLists({ lists: { ...full, lists: [], links: PHRASES.lists }, census }, true), ["lists"]);
  assert.deepEqual(emptyLists({ lists: { ...full, lists: [] }, census }, true), []);
  assert.deepEqual(emptyLists({ lists: { ...full, frames: [], links: PHRASES.frames }, census }, true), ["frames"]);
  assert.deepEqual(emptyLists({ lists: { ...full, frames: [], links: ["a framework, link", "Time frame, link"] }, census }, true), []);
  assert.deepEqual(emptyLists({ lists: { ...full, lists: [], links: ["Our list, with love, link"] }, census }, true), []);
});

test("a page is named by the port of a saved page, else by its place in the set, and never by its address", () => {
  const places = new Map([["https://example.org/a", 7]]);
  assert.equal(numberOf("http://10.0.0.1:18171/", places), 18171);
  assert.equal(numberOf("https://example.org/a", places), 7);
  assert.equal(numberOf("https://example.org/b", places), undefined);
});

const attachment = (name: string, body: object) => ({ name, contentType: "application/json", body: Buffer.from(JSON.stringify(body)) });

test("a reading writes its start, each page, the empty lists and its end, with no address, error text or speech in any", async () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-progress-"));
  const pages = join(folder, "pages.json");
  writeFileSync(pages, JSON.stringify({ sample: [{ address: "https://example.org/secret", number: 3 }] }));
  const env = { FORESAY_EVENTS: folder, FORESAY_RUN: "r1", CORPUS_PAGES: pages, ANNOUNCEMENT_EMULATOR_PATH: "/x/cache/160.0.8195.19" };
  const before = { ...process.env };
  Object.assign(process.env, env);
  const reporter = new ProgressReporter(5);      // a sign of life every 5 ms here, every minute in a reading
  reporter.onBegin();
  await new Promise((resolve) => setTimeout(resolve, 40));
  const speech = attachment("predicted-nvda-speech.json", { sweeps: [{ trigger: "load", lists: { landmarks: [], links: ["private words, link"] }, census: { landmark: 2 } }] });
  const result = { status: "failed", duration: 1500, errors: [{ message: "https://example.org/secret broke: private words" }], attachments: [speech, attachment("test-memory.json", { peak: { copy: { mb: 900 } } })] } as unknown as TestResult;
  reporter.onTestEnd({ title: "keyboard walk of https://example.org/secret" }, result);
  reporter.onTestEnd({ title: "another project's test" }, result);
  reporter.onEnd();
  for (const key of Object.keys(env)) { if (before[key] === undefined) delete process.env[key]; else process.env[key] = before[key]; }
  const text = readdirSync(folder).filter((f) => f.startsWith("reporter-")).map((f) => readFileSync(join(folder, f), "utf8")).join("");
  const written = text.trim().split("\n").map((line) => JSON.parse(line) as Record<string, unknown>);
  assert.deepEqual(written.map((e) => e.e).filter((e, n, all) => e !== "alive" || all[n - 1] !== "alive"), ["report-begin", "alive", "page", "list-empty", "report-end"]);
  const [found, empty] = ["page", "list-empty"].map((kind) => written.find((e) => e.e === kind)!);
  const { t: at, ...page } = found!;
  assert.equal(typeof at, "number");
  assert.deepEqual(page, { e: "page", run: "r1", chromium: "160.0.8195.19", page: 3, result: "failed", seconds: 1.5, copyMb: 900, errors: ["page-failed"] });
  assert.deepEqual([empty!.page, empty!.list], [3, "landmarks"]);
  assert.doesNotMatch(text, /example\.org|private words/);
});

test("the dashboard asks for every figure the sender sends and for no other", () => {
  const dashboard = readFileSync(new URL("./foresay.dashboard.json", import.meta.url), "utf8");
  const gate = readFileSync(new URL("./gate.py", import.meta.url), "utf8");
  const sent = [.../^FIGURES = \(([^)]*)\)/ms.exec(gate)![1]!.matchAll(/'(foresay_\w+)'/g)].map((m) => m[1]).sort();
  const asked = [...new Set(dashboard.match(/foresay_\w+/g))].sort();
  assert.ok(sent.length > 10);
  assert.deepEqual(asked, sent);
  assert.equal((JSON.parse(dashboard) as { title: string }).title, "Foresay");
});
