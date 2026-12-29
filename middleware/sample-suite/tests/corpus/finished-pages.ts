// A11-1125: how each page of a corpus reading ended, one small file a page, for the check that ends a reading whose first pages all fail alike (agreement/same_failure.py). A reporter of the development suite, listed
// (base.config.ts) only where $CORPUS_FINISHED names the folder. The files hold an error's words, so the folder is under the loop's home and never in an out dir (ADR 0047). A write that fails is ignored.
import { renameSync, writeFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";
import { stripVTControlCharacters } from "node:util";
import type { Reporter, TestCase, TestResult } from "@playwright/test/reporter";
import { attached, kindsOf } from "./progress.ts";

const TITLE = "keyboard walk of ";
// the suite's `tests` folder, of the copy that runs: each shard has a copy of its own, so a file is named from here
const TESTS = fileURLToPath(new URL("..", import.meta.url));
// `at name (file:line:column)`, or `at file:line:column`
const FRAME = /^\s+at (?:.*? \()?(.+?):(\d+):\d+\)?$/;
// a page's own failure although the stack names a test's line: a time limit, or a load that failed
const OF_THE_PAGE = /TimeoutError|Timeout \d+ms exceeded|Timed out \d+ms|Timeout:\s+\d+ms|net::ERR_/;

export type Ended = { kind: "read" } | { kind: "page" } | { kind: "own-code"; error: string; at: string };

/** The first line of the stack that is in the suite's own tests, as `corpus/field.ts:97`. Playwright's `error.location` is not this: for an error thrown inside the page it is a line of the injected script. */
function raisedAt(stack: string, tests: string): string | undefined {
  for (const line of stack.split("\n")) {
    const frame = FRAME.exec(line);
    if (!frame) continue;
    const file = frame[1]!.startsWith("file://") ? fileURLToPath(frame[1]!) : frame[1]!;
    if (file.startsWith(tests) && !file.includes(`${sep}node_modules${sep}`)) return `${relative(tests, file)}:${frame[2]}`;
  }
  return undefined;
}

/** The error's first line, with the page's address and its host left out: so that two pages' errors can be alike, and so that this host's address is not printed. */
function firstLine(message: string, address: string): string {
  const line = stripVTControlCharacters(message).split("\n")[0]!.replaceAll(address, "<page>");
  return URL.canParse(address) ? line.replaceAll(new URL(address).hostname, "<host>") : line;
}

export function endedAs(result: Pick<TestResult, "status" | "errors" | "attachments">, address: string, tests = TESTS): Ended {
  const overLimit = !!attached<{ overLimit?: unknown }>(result, "test-memory.json")?.overLimit;
  const kinds = kindsOf(result, overLimit);
  if (kinds.length === 0) return { kind: "read" };
  const [first] = result.errors;
  const mayBeTheTests = kinds[0] === "page-failed" && !result.errors.some((e) => OF_THE_PAGE.test(stripVTControlCharacters(e.message ?? "")));
  const at = mayBeTheTests ? raisedAt(first?.stack ?? "", tests) : undefined;
  return at ? { kind: "own-code", error: firstLine(first!.message ?? "", address), at } : { kind: "page" };
}

export default class FinishedPagesReporter implements Reporter {
  private readonly chromium = (process.env.ANNOUNCEMENT_EMULATOR_PATH ?? "").split("/").filter(Boolean).at(-1) ?? "unknown";

  printsToStdio(): boolean { return false; }

  onTestEnd(test: Pick<TestCase, "id" | "title">, result: TestResult): void {
    const folder = process.env.CORPUS_FINISHED;
    if (!folder || !test.title.startsWith(TITLE)) return;
    // by build and page: a page that is read again writes over its own file
    const file = join(folder, `${this.chromium}-${test.id}.json`);
    try {
      writeFileSync(`${file}.part`, JSON.stringify(endedAs(result, test.title.slice(TITLE.length))));
      renameSync(`${file}.part`, file);      // half a file is never read
    } catch { /* a reading never fails for this */ }
  }
}
