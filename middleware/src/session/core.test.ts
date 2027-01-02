import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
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

/** The files, by their paths under `src`, that leave for `@a11ign/foresay-playwright` (A11-1208): core reaches none of them, and they reach core through its two entries alone. */
const MOVES = /^(?:(?:assign|config|format|index|late-dialog|lists-as-nvda|playwright-chromium|playwright-doctor|reached|record-store|reporter|reporter-memory|run|scroll-as-nvda|silence|worker-runtime|wrapper)(?:\.test)?(?:\.types)?|commands\/test)\.ts$/;
/** What a file that leaves may name of what stays. `commands/test.ts` keeps the shape of a command beside it. */
const ENTRIES = new Set(["core.ts", "integration.ts", "commands/commands.types.ts"]);
const SOURCE = new URL("../", import.meta.url);
const underSource = (href: string) => href.slice(SOURCE.href.length);

for (const entry of ["core.ts", "integration.ts"]) {
  test(`nothing reachable from ${entry} imports Playwright, types included, or is a file that leaves for the add-on`, () => {
    const { files, packages } = walk(new URL(entry, SOURCE), { files: new Set(), packages: new Set() });
    assert.ok(files.size > 5, "the walk did not go on from the entry");
    assert.deepEqual([...packages].filter((name) => !name.startsWith("node:")), []);
    assert.deepEqual([...files].map(underSource).filter((name) => MOVES.test(name)), []);
  });
}

test("the walk from the core entry reaches the session", () => {
  const { files } = walk(new URL("core.ts", SOURCE), { files: new Set(), packages: new Set() });
  assert.ok([...files].some((name) => name.endsWith("/session/session.ts")));
});

test("a file that leaves for the add-on names core only through its two entries", () => {
  const moving = readdirSync(SOURCE, { recursive: true, encoding: "utf8" }).filter((name) => MOVES.test(name));
  assert.ok(moving.length > 30, "the files that leave were not found");
  const named = moving.flatMap((file) => Array.from(readFileSync(new URL(file, SOURCE), "utf8").matchAll(NAMED), (match) => match[1] ?? "")
    .filter((name) => name.startsWith("."))
    .map((name) => [file, underSource(new URL(name, new URL(file, SOURCE)).href)] as const));
  assert.deepEqual(named.filter(([, to]) => !MOVES.test(to) && !ENTRIES.has(to)), []);
});
