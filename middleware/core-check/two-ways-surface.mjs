/**
 * The part of two-ways-check.sh that holds the names (A11-1208), run in a user's project: each subpath of the package `name` gives, when it runs, the values that the held surface lists for it, and
 * `types.ts`, written beside it, imports every type of theirs for the project's type check.
 *
 *     node two-ways-surface.mjs <package name> <held exports.json>
 */
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";

const [name, file] = process.argv.slice(2);
const sorted = (names) => names.toSorted((a, b) => a.localeCompare(b, "en"));
const imports = [];
const held = Object.entries(JSON.parse(readFileSync(file, "utf8")).exports);
for (const [subpath, names] of held) await hold(`${name}${subpath.slice(1)}`, names);
writeFileSync("types.ts", `${imports.join("\n")}
import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "${name}";

export default withAnnouncements(defineConfig({ testDir: "./tests" }), { sweeps: true });
`);
console.log(`two-ways: ${name} gives the names held`);

async function hold(specifier, names) {
  const values = names.filter((each) => !each.startsWith("type "));
  assert.deepEqual(sorted(Object.keys(await import(specifier))), sorted(values), specifier);
  const types = names.filter((each) => each.startsWith("type ")).map((each) => each.slice("type ".length));
  const named = [...types.map((each) => `${each} as T${imports.length}_${each}`), ...values.filter((each) => each !== "default").map((each) => `${each} as V${imports.length}_${each}`)];
  imports.push(`export type { ${named.join(", ")} } from "${specifier}";`);
}
