import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import * as core from "@a11ign/foresay";

import type { FacadeManifest, HeldCommands, HeldSurface } from "./facade.test.types.ts";
import * as facade from "./facade.ts";
import * as rootEntry from "./index.ts";

/**
 * The facade, the earlier version line of `@a11ign/foresay` (A11-1208), against what that package gave just before its Playwright files moved out: `facade/public-surface/` holds the copies made then.
 * A change there is a change of what an old project finds, so the copies are not edited with the code.
 */
const FACADE = new URL("../facade/", import.meta.url);
const read = (name: string) => readFileSync(new URL(name, FACADE), "utf8");
const manifest = JSON.parse(read("package.json")) as FacadeManifest;
const held = JSON.parse(read("public-surface/exports.json")) as HeldSurface;
const sorted = (names: string[]) => names.toSorted((a, b) => a.localeCompare(b, "en"));

test("the facade has the subpaths, command, peer and Node range the package had", () => {
  assert.deepEqual(Object.keys(manifest.exports), Object.keys(held.targets));
  assert.deepEqual(Object.keys(manifest.bin), Object.keys(held.bins));
  assert.deepEqual([manifest.peerDependencies, manifest.peerDependenciesMeta, manifest.engines], [held.peers, held.peerNotes, held.engines]);
  assert.deepEqual([manifest.name, manifest.private, Object.keys(manifest.dependencies)], ["@a11ign/foresay", true, ["@a11ign/foresay-playwright"]]);
});

test("each subpath of the facade gives the names it gave, in what runs and in what is declared", () => {
  for (const [subpath, names] of Object.entries(held.exports)) assertGives(subpath, names);
});

/** That the files `subpath` of the facade points at declare `names` and run the values among them. */
function assertGives(subpath: string, names: string[]): void {
  const { types, default: runs } = manifest.exports[subpath] as Record<"types" | "default", string>;
  assert.deepEqual(sorted(namesIn(types)), sorted(names), `${subpath} declared`);
  assert.deepEqual(sorted(namesIn(runs)), sorted(names.filter((name) => !name.startsWith("type "))), `${subpath} run`);
}

/** The names the `export` statements of `file` give, a type's with `type ` before it. */
function namesIn(file: string): string[] {
  return Array.from(read(file).matchAll(/^export (type )?\{([^}]*)\}/gm), ([, type = "", names = ""]) => namesListed(type, names)).flat();
}

/** The names of one statement's list, `names`, each after `type`, which is empty for a value's. */
function namesListed(type: string, names: string): string[] {
  return names.split(",", Number.MAX_SAFE_INTEGER).map((name) => name.trim()).filter(Boolean).map((name) => `${type}${name.split(" as ", 2).at(-1) ?? ""}`);
}

test("every name the facade takes from the add-on is there, and is core's or the add-on's own object", () => {
  const given = facade as Record<string, unknown>;
  const taken = Object.keys(held.exports).filter((subpath) => subpath !== "./reporter").flatMap((subpath) => namesIn((manifest.exports[subpath] as Record<"default", string>).default));
  assert.deepEqual(taken.filter((name) => given[name] === undefined), []);
  assert.equal(facade.withAnnouncements, rootEntry.withAnnouncements);
  assert.equal(facade.readListsAsNvda, rootEntry.readListsAsNvda);
  assert.equal(facade.foresay, core.foresay);
  assert.equal(facade.ForesayError, core.ForesayError);
});

test("the facade's reporter is the add-on's own, taken from its public subpath and not through `./facade`, which would add a name to it in the built package", () => {
  for (const file of ["reporter.mjs", "reporter.d.ts"]) assert.equal(read(file), 'export { default, NOTHING_ASKED } from "@a11ign/foresay-playwright/reporter";\n');
});

/** `foresay` of the facade over `argv`, from source, with a stand-in for core's command that prints what it was given. */
function run(argv: string[]) {
  const directory = mkdtempSync(join(tmpdir(), "ae-facade-"));
  const stand = join(directory, "cli.mjs");
  writeFileSync(stand, "console.log(`core: ${process.argv.slice(2).join(' ')}`);\n");
  const program = `const { runForesay } = await import(${JSON.stringify(new URL("facade.ts", import.meta.url).href)}); const code = await runForesay(${JSON.stringify(argv)}, ${JSON.stringify(stand)}); console.log("code", code ?? "none");`;
  const from = fileURLToPath(new URL("../../middleware/test-setup/core-from-source.mjs", import.meta.url));
  return spawnSync(process.execPath, ["--import", from, "--input-type=module", "-e", program, "foresay", ...argv], { encoding: "utf8", cwd: directory });
}

test("`foresay`'s commands are the ones the package had: `test` and `doctor` are the add-on's, and every other is core's", () => {
  const { dispatched } = JSON.parse(read("public-surface/commands.json")) as HeldCommands;
  const own = dispatched.filter((name) => !run([name]).stdout.startsWith("core: "));
  assert.deepEqual(own, ["doctor", "test"]);
  assert.match(run(["open", "http://x/", "--lists"]).stdout, /^core: open http:\/\/x\/ --lists\ncode none$/m);
  assert.match(run(["test"]).stderr, /@playwright\/test is not installed here/);
});
