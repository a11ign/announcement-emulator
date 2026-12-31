import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { test } from "node:test";

import { DIALOG_EVENT_SCHEMA } from "@a11ign/screenreader-worker/capture-events";

/** A11-742: Foresay's `DialogEvent` is the fleet capture's (A11-743), defined once in the worker package. This runs the Python copy's own schema against the published one, so a change on either side fails here. */
const runtime = join(import.meta.dirname, "..", "runtime");

test("runtime/dialog_events.py prints the schema @a11ign/screenreader-worker/capture-events publishes", () => {
  const printed = execFileSync("python3", ["-I", join(runtime, "dialog_events.py"), "--schema"], { encoding: "utf8" });
  assert.deepEqual(JSON.parse(printed), JSON.parse(JSON.stringify(DIALOG_EVENT_SCHEMA)));
});
