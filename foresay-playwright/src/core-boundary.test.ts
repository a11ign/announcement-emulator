import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

/** The add-on's source. It uses only what Foresay supports for it: the package's root and `./integration` (A11-1208). A file of Foresay's named by its path would be built into the add-on, and be a second copy of it. */
const SOURCE = new URL(".", import.meta.url);
const NAMED = /(?:^(?:import|export)\b[^;]*?\bfrom|\bimport\(|^import)\s*"([^"]+)"/gm;
const ENTRIES = new Set(["@a11ign/foresay", "@a11ign/foresay/integration"]);

/** Each module a file of the add-on's names that is not a test's: the package, or the path it resolves to. */
const named = readdirSync(SOURCE, { recursive: true, encoding: "utf8" }).filter((name) => name.endsWith(".ts") && !name.includes(".test."))
  .flatMap((file) => Array.from(readFileSync(new URL(file, SOURCE), "utf8").matchAll(NAMED), (match) => match[1] ?? "").map((name) => [file, name] as const));

test("a file of the add-on names Foresay by its root or its integration entry, and no file of Foresay's by a path", () => {
  assert.ok(named.some(([, name]) => name === "@a11ign/foresay/integration"), "the add-on's imports were not found");
  assert.deepEqual(named.filter(([, name]) => name.startsWith("@a11ign/") && !ENTRIES.has(name)), []);
  assert.deepEqual(named.filter(([file, name]) => name.startsWith(".") && !new URL(name, new URL(file, SOURCE)).href.startsWith(SOURCE.href)), []);
});

test("the add-on's package names the repository by its current name, not one GitHub only redirects (A11-1270)", () => {
  const { repository } = JSON.parse(readFileSync(new URL("../package.json", SOURCE), "utf8")) as Record<"repository", Record<"url", string>>;
  assert.equal(repository.url, "git+https://github.com/a11ign/foresay.git");
});
