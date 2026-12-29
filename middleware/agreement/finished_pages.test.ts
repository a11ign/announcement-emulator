// A11-1125: the reporter that says how each page of a corpus reading ended (sample-suite/tests/corpus/finished-pages.ts), over made-up Playwright results.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { TestResult } from "@playwright/test/reporter";
import FinishedPagesReporter, { endedAs } from "../sample-suite/tests/corpus/finished-pages.ts";

const ADDRESS = "http://10.1.2.3:18500/";
const TESTS = "/loop/batches/project-1/tests/";
// A11-1123's stack as its log has it: the frames of the script inside the page first, then the test's
const IN_PAGE = [
  "Error: locator.count: TypeError: Cannot read properties of undefined (reading 'queryAll')",
  "    at InjectedScript._queryEngineAll (<anonymous>:7386:48)",
  "    at eval (eval at evaluate (:377:30), <anonymous>:2:42)",
  "    at UtilityScript.<anonymous> (<anonymous>:1:47)",
].join("\n");
const STACK = `${IN_PAGE}\n    at fieldIn (${TESTS}corpus/field.ts:97:39)\n    at walkField (${TESTS}corpus/field.ts:120:17)\n    at ${TESTS}corpus/corpus.spec.ts:81:19`;

type Result = Pick<TestResult, "status" | "errors" | "attachments">;
const failed = (message: string, stack = `Error: ${message}\n    at ${TESTS}corpus/walk.ts:5:1`, status: TestResult["status"] = "failed"): Result => ({ status, errors: [{ message, stack }], attachments: [] });
const ended = (result: Result, address = ADDRESS) => endedAs(result, address, TESTS);
const overLimit = { name: "test-memory.json", contentType: "application/json", body: Buffer.from(JSON.stringify({ overLimit: { mb: 1200 } })) };

test("an error raised in the test's own code is named by its first line and the test's line, not the injected script's", () => {
  assert.deepEqual(ended(failed(IN_PAGE, STACK)), { kind: "own-code", error: "Error: locator.count: TypeError: Cannot read properties of undefined (reading 'queryAll')", at: "corpus/field.ts:97" });
  assert.deepEqual(ended(failed("broke")), { kind: "own-code", error: "broke", at: "corpus/walk.ts:5" });
  assert.deepEqual(ended(failed("broke", `Error: broke\n    at walk (${pathToFileURL(TESTS).href}corpus/walk.ts:7:2)`)), { kind: "own-code", error: "broke", at: "corpus/walk.ts:7" });
  assert.deepEqual(ended(failed("broke", `Error: broke\n    at x (${TESTS}node_modules/a/b.js:1:1)\n    at ${TESTS}corpus/walk.ts:9:1`)), { kind: "own-code", error: "broke", at: "corpus/walk.ts:9" });
});

test("two pages' errors are alike whatever their addresses, and no address of this host is said", () => {
  const of = (address: string) => ended(failed(`\u001b[31mError:\u001b[39m no field on ${address} (${new URL(address).hostname})\nmore`), address);
  assert.deepEqual(of(ADDRESS), of("http://10.1.2.3:18501/"));
  assert.equal((of(ADDRESS) as { error: string }).error, "Error: no field on <page> (<host>)");
  assert.equal((ended(failed("broke at not-an-address"), "not-an-address") as { error: string }).error, "broke at <page>");
});

test("a page's own failure is not the test's, although the stack names a line of the test", () => {
  for (const message of ["page.goto: Page crashed", "page.evaluate: Target crashed", "browserType.launch: Failed to launch", "locator.click: TimeoutError: waiting", "locator.click: Timeout 30000ms exceeded.",
    "Timed out 5000ms waiting for expect(locator).toBeVisible()", "expect(locator).toBeVisible() failed\n\nTimeout:  5000ms", "page.goto: net::ERR_CONNECTION_REFUSED"]) {
    assert.deepEqual(ended(failed(message)), { kind: "page" }, message);
  }
  assert.deepEqual(ended(failed("broke", undefined, "timedOut")), { kind: "page" });
  assert.deepEqual(ended({ ...failed("broke"), attachments: [overLimit] }), { kind: "page" });
  // a later error says so too
  assert.deepEqual(ended({ ...failed("broke"), errors: [...failed("broke").errors, { message: "TimeoutError: slow" }] }), { kind: "page" });
  assert.deepEqual(ended(failed("broke", "Error: broke\n    at /elsewhere/x.js:1:1")), { kind: "page" });
  assert.deepEqual(ended({ status: "interrupted", errors: [], attachments: [] }), { kind: "page" });
});

test("a page that was read, one that failed only its typing check among them, is read", () => {
  assert.deepEqual(ended({ status: "passed", errors: [], attachments: [] }), { kind: "read" });
  assert.deepEqual(ended(failed("Error: expect(locator).toHaveValue(expected) failed\n\nTimeout: 5000ms")), { kind: "read" });
});

test("each page is written once, by build and page, and only for a walk and where a folder is named", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-finished-"));
  const held = { folder: process.env.CORPUS_FINISHED, path: process.env.ANNOUNCEMENT_EMULATOR_PATH };
  process.env.ANNOUNCEMENT_EMULATOR_PATH = "/loop/cache/160.0.1";
  const report = (title: string) => new FinishedPagesReporter().onTestEnd({ id: "abc", title }, { status: "passed", errors: [], attachments: [] } as unknown as TestResult);
  delete process.env.CORPUS_FINISHED;
  report(`keyboard walk of ${ADDRESS}`);
  process.env.CORPUS_FINISHED = folder;
  report("another test");
  assert.deepEqual(readdirSync(folder), []);
  report(`keyboard walk of ${ADDRESS}`);
  report(`keyboard walk of ${ADDRESS}`);
  assert.deepEqual(readdirSync(folder), ["160.0.1-abc.json"]);
  assert.deepEqual(JSON.parse(readFileSync(join(folder, "160.0.1-abc.json"), "utf8")), { kind: "read" });
  rmSync(folder, { recursive: true });
  report(`keyboard walk of ${ADDRESS}`);      // a write that fails is ignored
  for (const [name, value] of [["CORPUS_FINISHED", held.folder], ["ANNOUNCEMENT_EMULATOR_PATH", held.path]] as const) if (value === undefined) delete process.env[name]; else process.env[name] = value;
});

test("the suite's configuration lists the reporter only where $CORPUS_FINISHED names a folder", () => {
  const config = fileURLToPath(new URL("../sample-suite/base.config.ts", import.meta.url));
  const reporters = (folder: string) => execFileSync(process.execPath, ["--input-type=module", "-e", `const { config } = await import(${JSON.stringify(pathToFileURL(config).href)}); console.log(JSON.stringify(config.reporter));`],
    { env: { ...process.env, CORPUS_FINISHED: folder, CORPUS_PAGES: "", SAMPLE_SUITE_PORT: "1" }, encoding: "utf8" });
  assert.match(reporters("/somewhere"), /finished-pages\.ts/);
  assert.doesNotMatch(reporters(""), /finished-pages/);
});

test("an error with no message or no stack is the page's own, and does not break the reporter", () => {
  assert.deepEqual(ended({ status: "failed", errors: [{ value: "thrown" }], attachments: [] }), { kind: "page" });
  assert.deepEqual(ended({ status: "failed", errors: [{ message: "broke" }], attachments: [] }), { kind: "page" });
  assert.deepEqual(ended({ status: "failed", errors: [{ stack: `Error\n    at ${TESTS}corpus/walk.ts:5:1` }], attachments: [] }), { kind: "own-code", error: "", at: "corpus/walk.ts:5" });
});

test("the reporter leaves the output to the others, names a build it cannot tell, and leaves the page's address out of what it writes", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-finished-"));
  const held = { folder: process.env.CORPUS_FINISHED, path: process.env.ANNOUNCEMENT_EMULATOR_PATH };
  process.env.CORPUS_FINISHED = folder;
  delete process.env.ANNOUNCEMENT_EMULATOR_PATH;
  const reporter = new FinishedPagesReporter();
  assert.equal(reporter.printsToStdio(), false);
  const here = fileURLToPath(new URL("../sample-suite/tests/corpus/walk.ts", import.meta.url));
  reporter.onTestEnd({ id: "abc", title: `keyboard walk of ${ADDRESS}` }, { status: "failed", errors: [{ message: `no field on ${ADDRESS}`, stack: `Error\n    at ${here}:5:1` }], attachments: [] } as unknown as TestResult);
  assert.deepEqual(JSON.parse(readFileSync(join(folder, "unknown-abc.json"), "utf8")), { kind: "own-code", error: "no field on <page>", at: "corpus/walk.ts:5" });
  rmSync(folder, { recursive: true });
  for (const [name, value] of [["CORPUS_FINISHED", held.folder], ["ANNOUNCEMENT_EMULATOR_PATH", held.path]] as const) if (value === undefined) delete process.env[name]; else process.env[name] = value;
});
