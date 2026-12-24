import { test } from "node:test";
import assert from "node:assert/strict";
import { LAG_MS } from "./format.ts";
import { notReached, openedBrowser, type Ran } from "./reached.ts";

const PAGE = [{ title: "Before Hooks", steps: [{ title: 'Fixture "page"' }] }];

function ran(workerIndex: number, start: number, more: { steps?: Ran["result"]["steps"]; use?: object } = {}): Ran {
  return { test: { parent: { project: () => ({ use: more.use ?? {} }) } }, result: { workerIndex, steps: more.steps ?? PAGE }, window: { title: `t${start}`, start, end: start + 100 } };
}
const reachedAt = (t: number) => ({ kind: "start", what: "tree-source", t });
const missedTitles = (tests: Ran[], records: { kind: string; t: number }[]) => { const missed = notReached(tests, records); return tests.filter((r) => missed.has(r.result)).map((r) => r.window.title); };

test("each title Playwright gives an opened browser or page is known, at any depth", () => {
  for (const title of ["Launch browser", "Launch persistent context", "Create page", 'Fixture "page"', "fixture: page", "browserType.launch", "browserType.launchPersistentContext", "browser.newPage", "browserContext.newPage"]) {
    assert.equal(openedBrowser([{ title: "Before Hooks", steps: [{ title }] }]), true, title);
  }
  assert.equal(openedBrowser([{ title: 'Fixture "request"', steps: [{ title: "Create request context" }] }, { title: "Create context" }]), false);
});

test("the tests of a worker process whose browser was never reached are all told of", () => {
  assert.deepEqual(missedTitles([ran(0, 0), ran(0, 1000)], []), ["t0", "t1000"]);
});

test("one browser reached serves every test of its worker process, the lag after the last one included", () => {
  assert.deepEqual(missedTitles([ran(0, 0), ran(0, 1000)], [reachedAt(50)]), []);
  assert.deepEqual(missedTitles([ran(0, 0)], [reachedAt(100 + LAG_MS)]), []);
  assert.deepEqual(missedTitles([ran(0, 0)], [reachedAt(101 + LAG_MS)]), ["t0"]);
});

test("a restarted worker process is judged by its own browser, and not by the one of the process before", () => {
  assert.deepEqual(missedTitles([ran(0, 0), ran(1, 10_000)], [reachedAt(50)]), ["t10000"]);
});

test("a firefox or webkit project, and a test that opened no browser, are not judged", () => {
  const tests = [ran(0, 0, { use: { browserName: "firefox" } }), ran(0, 1000, { use: { defaultBrowserType: "webkit" } }), ran(0, 2000, { steps: [{ title: 'Fixture "request"' }] })];
  assert.deepEqual(missedTitles(tests, []), []);
});
