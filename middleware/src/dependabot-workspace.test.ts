import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join, matchesGlob, posix } from "node:path";
import { fileURLToPath } from "node:url";
import { parse } from "yaml";

// A11-1087: two npm folders of one pnpm workspace get the same update as two pull requests, and the one for the member folder leaves the lock file as it was, so
// `--frozen-lockfile` refuses it for ever (a11ign/announcement-emulator#412). `.github/dependabot.yml` names each workspace once.

const REPOSITORY = fileURLToPath(new URL("../..", import.meta.url));

type Update = { "package-ecosystem": string; directory?: string; directories?: string[] };
type Dependabot = { updates: Update[] };

const read = (path: string): unknown => parse(readFileSync(join(REPOSITORY, path), "utf8"));
const npmFolders = (config: Dependabot): string[] =>
  config.updates.filter((update) => update["package-ecosystem"] === "npm").flatMap((update) => [...(update.directory ? [update.directory] : []), ...(update.directories ?? [])]);

function membersOf(root: string): string[] {
  const file = join(root, "pnpm-workspace.yaml");
  return existsSync(join(REPOSITORY, file)) ? ((read(file) as { packages?: string[] }).packages ?? []) : [];
}

/** The root of the pnpm workspace a folder is installed with: the nearest one above it that names it, or else the folder itself. Both from the repository's root (`.`). */
function workspaceOf(directory: string): string {
  assert.ok(!directory.includes("*"), `${directory}: this check reads no wildcard, so name each folder`);
  const folder = posix.join(".", directory, ".");
  for (let root = posix.dirname(folder); root !== folder; root = posix.dirname(root)) {
    const member = posix.relative(root, folder);
    if (membersOf(root).some((pattern) => matchesGlob(member, pattern))) return root;
    if (root === ".") break;
  }
  return folder;
}

/** The folders of each workspace that `config` asks Dependabot to update more than once. */
function coveredTwice(config: Dependabot): string[][] {
  const byWorkspace = new Map<string, string[]>();
  for (const folder of npmFolders(config)) byWorkspace.set(workspaceOf(folder), [...(byWorkspace.get(workspaceOf(folder)) ?? []), folder]);
  return [...byWorkspace.values()].filter((folders) => folders.length > 1);
}

const entry = (folders: Pick<Update, "directory" | "directories">): Update => ({ "package-ecosystem": "npm", ...folders });

test("two entries that cover one workspace are named", () => {
  assert.deepEqual(coveredTwice({ updates: [entry({ directory: "/" }), entry({ directory: "/middleware" })] }), [["/", "/middleware"]]);
});

test("one entry with two folders of one workspace is named too", () => {
  assert.deepEqual(coveredTwice({ updates: [entry({ directories: ["/", "/middleware/"] })] }), [["/", "/middleware/"]]);
});

test("one entry for the workspace passes, and so does a folder outside it beside it", () => {
  assert.deepEqual(coveredTwice({ updates: [entry({ directory: "/" })] }), []);
  assert.deepEqual(coveredTwice({ updates: [entry({ directory: "/" }), entry({ directory: "/middleware/sample-suite" })] }), []);
});

test("a folder named by a wildcard is refused, as it could hide a second cover", () => {
  assert.throws(() => coveredTwice({ updates: [entry({ directories: ["/*"] })] }), /reads no wildcard/);
});

test("an entry of another ecosystem covers no workspace", () => {
  assert.deepEqual(coveredTwice({ updates: [entry({ directory: "/" }), { "package-ecosystem": "github-actions", directory: "/" }] }), []);
});

test("the committed file covers no workspace twice, and its npm folder holds the one lock file of every package", () => {
  const config = read(".github/dependabot.yml") as Dependabot;
  assert.deepEqual(coveredTwice(config), []);
  assert.deepEqual(npmFolders(config), ["/"]);
  const lock = read("pnpm-lock.yaml") as { importers: Record<string, unknown> };
  assert.deepEqual(Object.keys(lock.importers).sort(), [".", ...membersOf(".")].sort());
  assert.deepEqual(membersOf(".").filter((member) => existsSync(join(REPOSITORY, member, "pnpm-lock.yaml"))), []);
});
