import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

import type { Reached } from "./core.types.ts";

const NAMED = /(?:^(?:import|export)\b[^;]*?\bfrom|\bimport\(|^import)\s*"([^"]+)"/gm;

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

const SOURCE = new URL("../", import.meta.url);

for (const entry of ["core.ts", "integration.ts"]) {
  test(`nothing reachable from ${entry} imports Playwright or the add-on, types included`, () => {
    const { files, packages } = walk(new URL(entry, SOURCE), { files: new Set(), packages: new Set() });
    assert.ok(files.size > 5, "the walk did not go on from the entry");
    assert.deepEqual([...packages].filter((name) => !name.startsWith("node:")), []);
    assert.deepEqual([...files].filter((name) => !name.startsWith(SOURCE.href)), [], "a file outside Foresay's source, as the add-on's is, was reached");
  });
}

test("the walk from the core entry reaches the session", () => {
  const { files } = walk(new URL("core.ts", SOURCE), { files: new Set(), packages: new Set() });
  assert.ok([...files].some((name) => name.endsWith("/session/session.ts")));
});
