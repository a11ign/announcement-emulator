import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

import type { Reached } from "./core.types.ts";

const NAMED = /(?:^(?:import|export)\b[^;]*?\bfrom|\bimport\()\s*"([^"]+)"/gm;

/** Adds to `found` every module reachable from `entry` by an import or a re-export, types included, and every package named on the way. */
function walk(entry: URL, found: Reached): Reached {
  if (found.files.has(entry.href)) return found;
  found.files.add(entry.href);
  for (const match of readFileSync(entry, "utf8").matchAll(NAMED)) follow(match[1] ?? "", entry, found);
  return found;
}

/** Walks on to the module `name`, as `from` names it, or notes the package in `found`. */
function follow(name: string, from: URL, found: Reached): void {
  if (!name.startsWith(".")) { found.packages.add(name); return; }
  const next = new URL(name, from);
  assert.ok(existsSync(next), `${from.pathname} names ${name}`);
  walk(next, found);
}

test("nothing reachable from the core entry imports Playwright, types included", () => {
  const { files, packages } = walk(new URL("../core.ts", import.meta.url), { files: new Set(), packages: new Set() });
  assert.ok([...files].some((name) => name.endsWith("/session/session.ts")), "the walk did not reach the session");
  assert.deepEqual([...packages].filter((name) => !name.startsWith("node:")), []);
});
