import assert from "node:assert/strict";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

import { listenForStop } from "./stop.ts";

test("the same signal again at once is the same press; one later skips the drain", async () => {
  const stop = listenForStop();
  process.emit("SIGINT");
  process.emit("SIGINT");
  assert.deepEqual([stop.first.reason, stop.second.aborted], [130, false]);
  await sleep(600);
  process.emit("SIGINT");
  assert.equal(stop.second.aborted, true);
  stop.release();
});

test("another signal at once is a second ask", () => {
  const stop = listenForStop();
  process.emit("SIGINT");
  process.emit("SIGTERM");
  assert.deepEqual([stop.first.reason, stop.second.aborted], [130, true]);
  stop.release();
});
