import assert from "node:assert/strict";
import { PassThrough } from "node:stream";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

import { ForesayError } from "../session/errors.ts";
import type { ForesayErrorCode } from "../session/errors.types.ts";
import type { Session } from "../session/session.types.ts";
import { drive, navigating } from "./drive.ts";
import { outputTo } from "./output.ts";
import { listenForStop } from "./stop.ts";

/** The exit code of `drive` over a session failing with `code`, and what it wrote for a person. */
async function driven(code: ForesayErrorCode | undefined): Promise<[number, string]> {
  const stdout = new PassThrough(), stderr = new PassThrough();
  let said = "";
  stderr.on("data", (data: Buffer) => { said += data.toString(); });
  const stop = listenForStop();
  const asked = { lists: false, jsonl: false };
  const manner = { first: navigating("http://a/"), since: "it loaded", keepsBlank: false, last: () => "the session has ended" };
  const exit = await drive({ session: failing(code), asked, stop, output: outputTo({ stdout, stderr }, stop.readerGone) }, manner);
  stop.release();
  return [exit, said];
}

/** A session whose first navigation fails with `code`, and that the browser's close ends a moment later. */
function failing(code: ForesayErrorCode | undefined): Session {
  const closed = { kind: "status", status: "closed", reason: "browser-closed", t: 0, page: null };
  const session = {
    navigate: () => Promise.reject(code ? new ForesayError(code, "the navigation failed") : new SyntaxError("not JSON")),
    pages: () => [{ id: 0, url: "http://a/", managed: true }],
    async *events() { await sleep(100); yield closed; },
    history: () => [closed],
    drain: () => Promise.resolve({ complete: true, incomplete: [] }),
    close: () => Promise.resolve(),
  };
  return session as unknown as Session;
}

test("a first load that does not finish in time leaves the session running until the browser is closed", async () => {
  const [exit, said] = await driven("navigation-timeout");
  assert.equal(exit, 0);
  assert.match(said, /the page has not finished loading/);
});

test("a navigation cut by the browser's end is no failure", async () => {
  const [exit, said] = await driven("browser-closed");
  assert.equal(exit, 0);
  assert.doesNotMatch(said, /the navigation failed/);
});

test("a failure with no code is said as it is", async () => {
  const [exit, said] = await driven(undefined);
  assert.equal(exit, 1);
  assert.match(said, /not JSON\nforesay: `npx foresay doctor`/);
});
