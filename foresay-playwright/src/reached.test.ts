import assert from "node:assert/strict";
import { test } from "node:test";

import { LAG_MS } from "./format.ts";
import { notReached, openedBrowser, type Ran, startedLate } from "./reached.ts";
import type { MissedTitlesRecord, RanMore, StartRecord } from "./reached.types.ts";

const PAGE = [{ title: "Before Hooks", steps: [{ title: 'Fixture "page"' }] }];

function stepping(title: string) { return ran(0, 0, { steps: [at(title, 10)] }); }

function ran(workerIndex: number, start: number, more: RanMore = {}): Ran {
  return { test: { parent: { project: () => ({ use: more.use ?? {} }) } }, result: { workerIndex, steps: more.steps ?? PAGE }, window: { title: `t${start}`, start, end: start + 100 } };
}
const reachedAt = (t: number) => ({ kind: "start", what: "tree-source", t });
const missedTitles = (tests: Ran[], records: MissedTitlesRecord[]) => { const missed = notReached(tests, records); return tests.filter((r) => missed.has(r.result)).map((r) => r.window.title); };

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

test("a later test that uses the page an earlier one of its process opened is told of too, and an API test or one with no step is not (A11-945)", () => {
  const api = [{ category: "pw:api", title: "Create request context" }, { category: "pw:api", title: 'GET "/x"' }];
  const tests = [ran(0, 0, { steps: [{ category: "pw:api", title: 'Press "Tab"' }] }), ran(0, 1000), ran(0, 2000, { steps: [{ category: "pw:api", title: 'Press "Tab"' }] }), ran(0, 3000, { steps: api }), ran(0, 4000, { steps: [] })];
  assert.deepEqual(missedTitles(tests, []), ["t1000", "t2000"]);
});

test("a test.step of the team's own that is titled as Playwright titles a launch is no launch, and a launch inside one is", () => {
  assert.equal(openedBrowser([{ category: "test.step", title: "Create page" }]), false);
  assert.equal(openedBrowser([{ category: "test.step", title: "open the shop", steps: [{ category: "pw:api", title: "Create page" }] }]), true);
});

const at = (title: string, t: number, category = "pw:api") => ({ category, title, startTime: new Date(t) });
const listeningAt = (t: number) => ({ kind: "start", what: "devtools", t });
const lateBy = (tests: Ran[], records: StartRecord[]) => { const late = startedLate(tests, records); return tests.map((r) => late.get(r.result) ?? null); };

test("a test that pressed a key, typed or loaded a page before Foresay was listening is late by the time from the first such step (A11-1233)", () => {
  for (const title of ['Press "Tab"', 'Type "Ada"', 'Key down "Shift"', "Navigate", "Set content", "keyboard.press(Tab)", "locator.pressSequentially(a)", "keyboard.type(a)", "page.goto(/x)", "Reload", "Go back", "Go forward", "page.reload()", "page.goBack()"]) {
    assert.deepEqual(lateBy([stepping(title)], [listeningAt(50)]), [40], title);
  }
});

test("a step nested in the team's own is judged, the team's own title is not, and the first such step counts", () => {
  const own = { ...at("Press the button", 5, "test.step"), steps: [at('Press "Tab"', 20), at('Press "Tab"', 30)] };
  assert.deepEqual(lateBy([ran(0, 0, { steps: [own] })], [listeningAt(50)]), [30]);
});

test("a test that only began before Foresay was listening, made a page or filled a field, is not late", () => {
  const steps = [at("Create page", 10), at('Fill "x"', 20), at("Click", 30), at('Press "Tab"', 50), at("Navigate", 60)];
  assert.deepEqual(lateBy([ran(0, 0, { steps })], [listeningAt(50)]), [null]);
});

test("each worker process is judged by the first time its own browser was reached, and one never reached is not called late", () => {
  const first = ran(0, 0, { steps: [at('Press "Tab"', 10)] }), later = ran(0, 1000, { steps: [at('Press "Tab"', 1010)] });
  const restarted = ran(1, 10_000, { steps: [at('Press "Tab"', 10_010)] }), unreached = ran(2, 20_000, { steps: [at('Press "Tab"', 20_010)] });
  assert.deepEqual(lateBy([first, later, restarted, unreached], [listeningAt(50), listeningAt(1050), listeningAt(10_060)]), [40, null, 50, null]);
});

test("a firefox project is not judged", () => {
  const firefox = ran(0, 0, { use: { browserName: "firefox" }, steps: [at('Press "Tab"', 10)] });
  assert.deepEqual(lateBy([firefox], [listeningAt(50)]), [null]);
});

test("an expect titled by the team's message as a call is titled is no call", () => {
  const steps = [at("Type field is empty", 10, "expect"), at('Press "Tab" moved on', 20, "expect")];
  assert.deepEqual(lateBy([ran(0, 0, { steps })], [listeningAt(50)]), [null]);
});

test("only the devtools start record from within its process's tests says when Foresay began to listen", () => {
  const tests = [stepping("Reload")];
  assert.deepEqual(lateBy(tests, [listeningAt(50)]), [40]);
  assert.deepEqual(lateBy(tests, [reachedAt(50)]), [null], "a tree read is not the runtime reaching the browser");
  assert.deepEqual(lateBy(tests, [listeningAt(100_000)]), [null], "a later process's runtime");
  assert.deepEqual(lateBy(tests, [listeningAt(0)]), [null], "reached as the first test began: nothing was missed");
});
