import assert from "node:assert/strict";
import { PassThrough } from "node:stream";
import { test } from "node:test";

import { outputTo } from "./output.ts";

/** What the command says and does when its stdout fails with `code`. */
function failingWith(code: string): { said: string; failures: boolean[]; } {
  const stdout = new PassThrough(), stderr = new PassThrough();
  const failures: boolean[] = [];
  outputTo({ stdout, stderr }, (isFailure) => { failures.push(isFailure); });
  stdout.emit("error", Object.assign(new Error(`write ${code}`), { code }));
  return { said: String(stderr.read() ?? ""), failures };
}

test("a reader that went is no failure and says nothing", () => {
  assert.deepEqual(failingWith("EPIPE"), { said: "", failures: [false] });
});

test("a stdout that cannot be written for another reason is a failure, and is said", () => {
  assert.deepEqual(failingWith("ENOSPC"), { said: "foresay: stdout could not be written: write ENOSPC\n", failures: [true] });
});
