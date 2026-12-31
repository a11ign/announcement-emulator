/** A11-1062: the reporter of a corpus reading (sample-suite/tests/corpus/progress.ts) over made-up Playwright results: each kind of failure both ways, a page that must give it and a healthy one that must not. */
import assert from "node:assert/strict";
import { mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import type { TestResult } from "@playwright/test/reporter";

import ProgressReporter, { emptyLists, kindsOf, numberOf } from "../../sample-suite/tests/corpus/progress.ts";
import type { ReadingOptions, WithPanels, WithTitle } from "./progress.types.ts";

const failed = (message: string, status: TestResult["status"] = "failed") => ({ status, errors: [{ message }] });

test("each failure has its kind, and a page that passed has none", () => {
  assert.deepEqual(kindsOf({ status: "passed", errors: [] }, false), []);
  assert.deepEqual(kindsOf(failed("page.goto: Page crashed"), false), ["browser-crashed"]);
  assert.deepEqual(kindsOf(failed("keyboard.press: Target page, context or browser has been closed"), false), ["browser-crashed"]);
  assert.deepEqual(kindsOf(failed("browserType.launch: Failed to launch the browser process"), false), ["browser-not-started"]);
  assert.deepEqual(kindsOf(failed("Test timeout of 270000ms exceeded. Target page, context or browser has been closed", "timedOut"), false), ["page-timed-out"]);
  assert.deepEqual(kindsOf(failed("https://example.org: not read, over its memory limit of 2000 MB"), true), ["memory-limit"]);
  assert.deepEqual(kindsOf(failed("expect(received).toBe(expected)"), false), ["page-failed"]);
  assert.deepEqual(kindsOf({ status: "interrupted", errors: [] }, false), ["page-failed"]);
});

/** as Playwright words a failed check, colour codes and all */
const check = (matcher: string) => `Error: \u{1B}[2mexpect(\u{1B}[22m\u{1B}[31mlocator\u{1B}[39m\u{1B}[2m).\u{1B}[22m${matcher}\u{1B}[2m(\u{1B}[22m\u{1B}[32mexpected\u{1B}[39m\u{1B}[2m)\u{1B}[22m failed\n\nLocator: locator('input')`;

test("a test that fails only the check of its text field has read its page", () => {
  for (const matcher of ["toHaveValue", "toContainText"]) assert.deepEqual(kindsOf(failed(check(matcher)), false), [], matcher);
  const beside = (message: string) => ({ status: "failed" as const, errors: [{ message: check("toHaveValue") }, { message }] });
  assert.deepEqual(kindsOf(beside("page.goto: Page crashed"), false), ["browser-crashed"]);
  assert.deepEqual(kindsOf(beside("expect(received).toBe(expected)"), false), ["page-failed"]);
  assert.deepEqual(kindsOf(failed(check("toBeVisible")), false), ["page-failed"]);
  assert.deepEqual(kindsOf(failed("Error: page text says expect(locator).toHaveValue("), false), ["page-failed"]);
  assert.deepEqual(kindsOf({ status: "failed", errors: [] }, false), ["page-failed"]);
  assert.deepEqual(kindsOf(failed(check("toHaveValue"), "interrupted"), false), ["page-failed"]);
  assert.deepEqual(kindsOf(failed(check("toHaveValue"), "timedOut"), false), ["page-timed-out"]);
  assert.deepEqual(kindsOf(failed(check("toHaveValue")), true), ["memory-limit"]);
});

test("such a page is written as read", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-progress-"));
  const held = process.env.FORESAY_EVENTS;
  process.env.FORESAY_EVENTS = folder;
  new ProgressReporter().onTestEnd({ title: "keyboard walk of http://10.0.0.1:18515/" }, { status: "failed", duration: 1000, errors: [{ message: check("toHaveValue") }], attachments: [] } as unknown as TestResult);
  if (held === undefined) delete process.env.FORESAY_EVENTS; else process.env.FORESAY_EVENTS = held;
  const written = JSON.parse(readFileSync(join(folder, `reporter-${process.pid}.jsonl`), "utf8")) as Record<string, unknown>;
  assert.deepEqual([written.result, written.errors], ["read", []]);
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
  assert.deepEqual(emptyLists({ lists: { ...full, links: PHRASES.lists, headings: PHRASES.frames }, census }, true), [], "a list that is not empty");
  assert.deepEqual(emptyLists({ lists: { ...full, frames: [], links: PHRASES.frames }, census }, true), ["frames"]);
  assert.deepEqual(emptyLists({ lists: { ...full, frames: [], links: ["a framework, link", "Time frame, link"] }, census }, true), []);
  assert.deepEqual(emptyLists({ lists: { ...full, lists: [], links: ["Our list, with love, link"] }, census }, true), []);
});

test("a page is named by the port of a saved page, else by its place in the set, and never by its address", () => {
  const places = new Map([["https://example.org/a", 7]]);
  assert.equal(numberOf("http://10.0.0.1:18171/", places), 18_171);
  assert.equal(numberOf("https://example.org/a", places), 7);
  assert.equal(numberOf("https://example.org/b", places), undefined);
});

const attachment = (name: string, body: object) => ({ name, contentType: "application/json", body: Buffer.from(JSON.stringify(body)) });

test("a reading writes its start, each page, the empty lists and its end, with no address, error text or speech in any", async () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-progress-"));
  const pages = join(folder, "pages.json");
  writeFileSync(pages, JSON.stringify({ sample: [{ address: "https://example.org/secret", number: 3 }] }));
  const environment = { FORESAY_EVENTS: folder, FORESAY_RUN: "r1", CORPUS_PAGES: pages, ANNOUNCEMENT_EMULATOR_PATH: "/x/cache/160.0.8195.19" };
  const before = { ...process.env };
  Object.assign(process.env, environment);
  const unhurried = new ProgressReporter();      // the pace of a reading: no sign of life within this test
  unhurried.onBegin();
  await new Promise((resolve) => setTimeout(resolve, 40));
  unhurried.onEnd();
  assert.doesNotMatch(readFileSync(join(folder, `reporter-${process.pid}.jsonl`), "utf8"), /"alive"/);
  writeFileSync(join(folder, `reporter-${process.pid}.jsonl`), "");
  const reporter = new ProgressReporter(5);      // a sign of life every 5 ms here, every minute in a reading
  reporter.onBegin();
  await new Promise((resolve) => setTimeout(resolve, 40));
  const speech = attachment("predicted-nvda-speech.json", { sweeps: [{ trigger: "load", lists: { landmarks: [], links: ["private words, link"] }, census: { landmark: 2 } }] });
  const result = { status: "failed", duration: 1500, errors: [{ message: "https://example.org/secret broke: private words" }], attachments: [speech, attachment("test-memory.json", { peak: { copy: { mb: 900 } } })] } as unknown as TestResult;
  reporter.onTestEnd({ title: "keyboard walk of https://example.org/secret" }, result);
  reporter.onTestEnd({ title: "another project's test" }, result);
  reporter.onEnd();
  for (const key of Object.keys(environment)) { if (before[key] === undefined) delete process.env[key]; else process.env[key] = before[key]; }
  const text = readdirSync(folder).filter((f) => f.startsWith("reporter-")).map((f) => readFileSync(join(folder, f), "utf8")).join("");
  const written = text.trim().split("\n").map((line) => JSON.parse(line) as Record<string, unknown>);
  assert.deepEqual(written.map((e) => e.e).filter((e, n, all) => e !== "alive" || all[n - 1] !== "alive"), ["report-begin", "alive", "page", "list-empty", "report-end"]);
  assert.equal(reporter.printsToStdio(), false, "Playwright's own output stays");
  const [found, empty] = ["page", "list-empty"].map((kind) => written.find((e) => e.e === kind)!);
  const { t: at, ...page } = found!;
  assert.ok(Math.abs(Number(at) - Date.now() / 1000) < 600, "in seconds");
  assert.deepEqual(page, { e: "page", run: "r1", chromium: "160.0.8195.19", page: 3, result: "failed", seconds: 1.5, copyMb: 900, errors: ["page-failed"] });
  assert.deepEqual([empty!.page, empty!.list], [3, "landmarks"]);
  assert.doesNotMatch(text, /example\.org|private words/);
});

test("the dashboard asks for every figure the sender sends and for no other", () => {
  const dashboard = readFileSync(new URL("foresay.dashboard.json", import.meta.url), "utf8");
  const gate = readFileSync(new URL("gate.py", import.meta.url), "utf8");
  const sent = [.../^FIGURES = \(([^)]*)\)/ms.exec(gate)![1]!.matchAll(/'(foresay_\w+)'/g)].map((m) => m[1]).sort();
  const asked = [...new Set(dashboard.match(/foresay_\w+/g))].sort();
  assert.ok(sent.length > 10);
  assert.deepEqual(asked, sent);
  assert.equal((JSON.parse(dashboard) as WithTitle).title, "Foresay");
});

test("the dashboard shows the last score of each exam beside the last full pass's, as values, and no exam in a line", () => {
    const { panels } = JSON.parse(readFileSync(new URL("foresay.dashboard.json", import.meta.url), "utf8")) as WithPanels;
  const scores = panels.filter((p) => p.targets.some((t) => /foresay_(figure_percent|coverage_percent|misses)/.test(t.expr)));
  const values = scores.filter((p) => p.type === "stat");
  assert.deepEqual(values.map((p) => p.title), ["Last full pass: score and coverage", "Last score of each exam: score and coverage"]);
  assert.equal(values[0]!.gridPos.y, values[1]!.gridPos.y, "beside each other");
  for (const [panel, source] of [[values[0]!, "pass"], [values[1]!, "exam"]] as const) {
    assert.deepEqual(panel.targets.map((t) => [/foresay_(\w+?)_percent/.exec(t.expr)![1], t.expr.includes(`source="${source}"`), t.instant]), [["figure", true, true], ["coverage", true, true]]);
  }
  for (const panel of scores.filter((p) => p.type !== "stat")) assert.ok(panel.targets.every((t) => t.expr.includes('source="pass"')), panel.title);
});

/** the sweep of a page whose list of form fields is empty, and what the test says it reached; the sweeps as a file, the rest as Playwright's `attach` keeps them */
function reading(reached: string | undefined, { overLimit }: ReadingOptions): Record<string, unknown>[] {
  const folder = mkdtempSync(join(tmpdir(), "ae-progress-"));
  const sweeps = join(folder, "sweeps.json");
  writeFileSync(sweeps, JSON.stringify({ sweeps: [{ trigger: "focus", lists: { headings: [] }, census: { heading: 1 } }, { trigger: "load", lists: { formFields: [] } }] }));
  const attachments = [{ name: "predicted-nvda-speech.json", contentType: "application/json", path: sweeps }, ...(reached ? [attachment("test-field.json", { reached })] : []),
    ...(overLimit ? [attachment("test-memory.json", { overLimit: { mb: 2000 } })] : [])];
  const held = process.env.FORESAY_EVENTS;
  process.env.FORESAY_EVENTS = folder;
  const reporter = new ProgressReporter();
  reporter.onBegin();
  reporter.onTestEnd({ title: "keyboard walk of http://10.0.0.1:18171/" }, { status: overLimit ? "failed" : "passed", duration: 1000, errors: [], attachments } as unknown as TestResult);
  reporter.onEnd();
  if (held === undefined) delete process.env.FORESAY_EVENTS; else process.env.FORESAY_EVENTS = held;
  return readFileSync(join(folder, `reporter-${process.pid}.jsonl`), "utf8").trim().split("\n").map((line) => JSON.parse(line) as Record<string, unknown>);
}

test("an empty list of form fields is told only where the test reached a field, from the load sweep alone", () => {
  const lists = (events: Record<string, unknown>[]) => events.filter((e) => e.e === "list-empty").map((e) => e.list);
  assert.deepEqual(lists(reading("clicked", { overLimit: false })), ["formFields"]);
  assert.deepEqual(lists(reading("none", { overLimit: false })), []);
  assert.deepEqual(lists(reading(undefined, { overLimit: false })), []);
});

test("a page over its memory limit is told as that", () => {
  assert.deepEqual(reading(undefined, { overLimit: true }).find((e) => e.e === "page")!.errors, ["memory-limit"]);
});

test("a corpus reading that reports lists the reporter of its progress", async () => {
  const held = { events: process.env.FORESAY_EVENTS, port: process.env.SAMPLE_SUITE_PORT };
  Object.assign(process.env, { FORESAY_EVENTS: tmpdir(), SAMPLE_SUITE_PORT: "1" });
  const { config } = await import("../../sample-suite/base.config.ts");
  for (const [key, value] of [["FORESAY_EVENTS", held.events], ["SAMPLE_SUITE_PORT", held.port]] as const) { if (value === undefined) delete process.env[key]; else process.env[key] = value; }
  const listed = (config.reporter as [string][]).map(([name]) => name);
  assert.ok(listed.includes("./tests/corpus/progress.ts"), listed.join(", "));
  assert.ok(listed.includes("json"), "the report is still written");
});
