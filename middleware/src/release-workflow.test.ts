import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { accessSync, constants, cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { parse } from "yaml";

import type { PlanInputs, Planned, PlanStep, SparseStep, WithBuilds, WithCron, WithSha256File, Workflow } from "./release-workflow.types.ts";

// The release is rehearsed on every pull request that changes it (release-dry-run.yml), and the scripts it runs are tested here on scratch copies with fixture files: no network, no bundle, no browser.
// The workflows are read as YAML and never as words, so a comment that explains why there is no `id-token: write` cannot satisfy a search for one.

const REPOSITORY = fileURLToPath(new URL("../..", import.meta.url));
const read = (path: string) => readFileSync(join(REPOSITORY, path), "utf8");

const workflow = (name: string): Workflow => parse(read(`.github/workflows/${name}`)) as Workflow;

/** Every permissions block of a workflow: its own and each job's. */
const permissionBlocks = (w: Workflow): Record<string, string>[] => [w.permissions, ...Object.values(w.jobs ?? {}).map((job) => job.permissions)].filter((p) => p !== undefined);

for (const name of ["release-bundles.yml", "release-dry-run.yml"]) {
  test(`${name} holds no id-token: write and no contents: write, and no secret`, () => {
    const w = workflow(name);
    assert.deepEqual(w.permissions, { contents: "read" });      // the workflow's own: a job can only keep or reduce it
    for (const block of permissionBlocks(w)) {
      assert.notEqual(block["id-token"], "write");
      assert.notEqual(block.contents, "write");
      assert.ok(Object.values(block).every((level) => level !== "write"), JSON.stringify(block));
    }
    assert.doesNotMatch(read(`.github/workflows/${name}`), /secrets\.|secrets:|GH_TOKEN|NODE_AUTH_TOKEN|environment:/);
  });
}

test("release-bundles.yml is a reusable workflow that builds linux-x64, linux-arm64 and darwin-arm64, requires the linux builds to be reproducible and only reports darwin's, and uploads release-files", () => {
  const w = workflow("release-bundles.yml");
  assert.deepEqual(Object.keys(w.on ?? {}), ["workflow_call"]);
  const legs = w.jobs!.bundle!.strategy!.matrix!.include!;
  assert.deepEqual(legs.map((l) => [l.platform, l.required, l.runner]), [["linux-x64", true, "ubuntu-latest"], ["linux-arm64", true, "ubuntu-24.04-arm"], ["darwin-arm64", false, "macos-latest"]]);
  const uploads = Object.values(w.jobs!).flatMap((job) => job.steps ?? []).filter((s) => s.uses?.startsWith("actions/upload-artifact"));
  assert.ok(uploads.some((s) => s.with?.name === "release-files"));
  assert.deepEqual(w.jobs!.files!.needs, "bundle");
});

test("release-dry-run.yml rehearses on a pull request that changes the release machinery, by release.yml's call each night and on dispatch, calls release-bundles.yml, and installs on both platforms", () => {
  const w = workflow("release-dry-run.yml");
  assert.deepEqual(Object.keys(w.on ?? {}).sort(), ["pull_request", "workflow_call", "workflow_dispatch"]);
  const paths = w.on!.pull_request!.paths!;
  for (const path of [".github/workflows/release*.yml", "middleware/release/**", "middleware/bundle/write-pins.mjs", "middleware/pins.json"]) assert.ok(paths.includes(path), path);
  for (const path of ["middleware/bundle/**", "middleware/runtime/**", "middleware/src/**", "emu/**", "q1/**", "q2/**", "q3/**"]) assert.ok(!paths.includes(path), `${path} would build both platforms for a pull request that the nightly call covers`);
  assert.equal(w.jobs!.bundles!.uses, "./.github/workflows/release-bundles.yml");
  assert.deepEqual(w.jobs!.install!.strategy!.matrix!.include!.map((l) => l.platform), ["linux-x64", "linux-arm64", "darwin-arm64"]);
  assert.equal(w.jobs!.install!.strategy!.matrix!.include!.find((l) => l.platform === "linux-arm64")!.runner, "ubuntu-24.04-arm");
});

test("the dry run is not part of the merge gate", () => {
  const ci = workflow("ci.yml");
  assert.ok(!JSON.stringify(ci).includes("release"), "ci.yml names a release job");
});

// ---- release.yml: the real path, behind `private`

const RELEASE = workflow("release.yml");
const TOOLCHAIN_SHA = /^hey-proxie\/toolchain\/\.github\/workflows\/release-per-merge\.yml@[0-9a-f]{40}$/;

test("A11-1263: release.yml runs once a day on a schedule and no other way: no push, no dispatch, no pull request, no merge queue", () => {
  assert.deepEqual(Object.keys(RELEASE.on ?? {}), ["schedule"]);
  const crons = (RELEASE.on?.schedule as unknown as WithCron[]).map(({ cron }) => cron);
  assert.match(crons.join(" | "), /^\d+ \d+ \* \* \*$/, "one schedule, of one minute of one hour, so at most one run a day");
});

test("release.yml calls the org's release workflow pinned by a full 40-hex sha, with the lone package, the npm kind, the preview dist-tag, the release files and the after-version command", () => {
  const release = RELEASE.jobs!.release!;
  assert.match(release.uses ?? "", TOOLCHAIN_SHA);
  assert.deepEqual(release.with, { kind: "npm", "gate-check": "gate", "lone-package-dir": "middleware", "dist-tag": "preview", "release-files": "release-files", "after-version": "sh middleware/release/after-version.sh" });
  assert.deepEqual(release.concurrency, { group: "release", "cancel-in-progress": false });
});

test("the release job is the only job of release.yml that holds contents: write or id-token: write, and the workflow's own permissions are read", () => {
  assert.deepEqual(RELEASE.permissions, { contents: "read" });
  assert.deepEqual(RELEASE.jobs!.release!.permissions, { contents: "write", checks: "read", "id-token": "write", attestations: "write" });
  assert.deepEqual(RELEASE.jobs?.spike?.permissions, { contents: "read", actions: "write" }, "for the spike's end-<job> jobs, which a release skips");
  for (const [name, job] of Object.entries(RELEASE.jobs!).filter(([name]) => name !== "release" && name !== "spike")) assert.equal(job.permissions, undefined, `${name} widens the workflow's read permission`);
});

test("release.yml runs the spike in full mode and the dry run by calling them, and the release waits for plan and both, on the commit of that one run", () => {
  assert.equal(RELEASE.jobs!.spike!.uses, "./.github/workflows/middleware-spike.yml");
  assert.equal(RELEASE.jobs!.rehearsal!.uses, "./.github/workflows/release-dry-run.yml");
  for (const name of ["middleware-spike.yml", "release-dry-run.yml"]) assert.ok("workflow_call" in (workflow(name).on ?? {}), `${name} can be called`);
  assert.deepEqual([RELEASE.jobs!.release!.needs].flat().sort(), ["plan", "rehearsal", "spike"]);
});

test("the bundles release.yml attaches are the artifact release-bundles.yml uploads, in the run of the dry run that release.yml calls", () => {
  const uploads = Object.values(workflow("release-bundles.yml").jobs!).flatMap((job) => job.steps ?? []).filter((s) => s.uses?.startsWith("actions/upload-artifact")).map((s) => s.with?.name);
  assert.ok(uploads.includes(RELEASE.jobs!.release!.with!["release-files"]));
  assert.equal(workflow("release-dry-run.yml").jobs!.bundles!.uses, "./.github/workflows/release-bundles.yml");
});

/** The `plan` job's script run over each manifest: `core`, `addOn` and `facade`, each missing where there is none. `published` is the folders the workflow publishes. */
function plan({ core, addOn = '{ "private": true }', facade = addOn, published }: PlanInputs) {
  const root = mkdtempSync(join(tmpdir(), "ae-plan-"));
  writeManifest(root, "middleware", core);
  writeManifest(root, "foresay-playwright", addOn);
  writeManifest(root, "foresay-playwright/facade", facade);
  const output = join(root, "output"), summary = join(root, "summary");
  writeFileSync(output, ""); writeFileSync(summary, "");
  const step = planStep();
  const environment = { PATH: process.env.PATH, GITHUB_OUTPUT: output, GITHUB_STEP_SUMMARY: summary, PUBLISHED_FOLDERS: published ?? step.env.PUBLISHED_FOLDERS };
  const done = spawnSync("bash", ["-eo", "pipefail", "-c", step.run], { cwd: root, encoding: "utf8", env: environment });
  return { done, output: readFileSync(output, "utf8").trim(), summary: readFileSync(summary, "utf8") };
}

function writeManifest(root: string, folder: string, json: string | undefined) {
  if (json === undefined) return;
  mkdirSync(join(root, folder), { recursive: true });
  writeFileSync(join(root, folder, "package.json"), json);
}

const planSteps = () => RELEASE.jobs?.plan?.steps ?? assert.fail("release.yml has no job `plan` with steps");
const planStep = () => (planSteps().find((s) => s.id === "private") ?? assert.fail("plan has no step `private`")) as PlanStep;

/** All three folders, as the workflow would publish them once it publishes more than one. */
const ALL = "middleware foresay-playwright foresay-playwright/facade";

test("plan reports a dry run for a private package, and no release follows", () => {
  const { done, output, summary } = plan({ core: '{ "name": "x", "private": true }' });
  assert.equal(done.status, 0, done.stderr);
  assert.equal(output, "publish=false");
  assert.match(summary, /dry run only: middleware\/package\.json is private/);
  assert.equal(RELEASE.jobs!.plan!.outputs!.publish, "${{ steps.private.outputs.publish }}");
});

test("plan reports publish where no package is private and all three folders are published, whether the field is false or gone", () => {
  for (const json of ['{ "name": "x", "private": false }', '{ "name": "x" }']) {
    const { done, output, summary } = plan({ core: json, addOn: json, published: ALL });
    assert.equal(done.status, 0, done.stderr);
    assert.equal(output, "publish=true", json);
    assert.match(summary, /is not private: this run releases/);
  }
});

test("A11-1208: plan fails, and sets no output, where Foresay is not private and the add-on or the facade cannot be published with it: it is private, or the workflow does not publish its folder", () => {
  const open = '{ "name": "x" }', closed = '{ "private": true }';
  const withoutFacade = [{ core: open, addOn: open, facade: closed, published: ALL }, { core: open, addOn: open, published: "middleware foresay-playwright" }];
  for (const inputs of [{ core: open, published: ALL }, { core: open, addOn: open }, ...withoutFacade]) assertRefused(plan(inputs));
});

function assertRefused({ done, output, summary }: Planned) {
  assert.equal(done.status, 1, done.stdout);
  assert.equal(output, "");
  assert.match(summary, /foresay-playwright(\/facade)? cannot be published with it/);
}

test("A11-1208: the folders plan says are published are the release job's, and it checks out every manifest it reads", () => {
  assert.equal(planStep().env.PUBLISHED_FOLDERS, RELEASE.jobs?.release?.with?.["lone-package-dir"]);
  const [checkout] = planSteps() as unknown as SparseStep[];
  assert.deepEqual(checkout?.with["sparse-checkout"].trim().split("\n", Number.MAX_SAFE_INTEGER), ["middleware/package.json", "foresay-playwright/package.json", "foresay-playwright/facade/package.json"]);
});

test("plan fails, and sets no output, when a package.json is missing or unreadable, so a release never starts for want of an answer", () => {
  const unreadableAddOns = ["", "{ not json"].map((manifest) => ({ core: '{ "name": "x" }', addOn: manifest, published: ALL }));
  for (const inputs of [...[undefined, "{ not json"].map((core) => ({ core })), ...unreadableAddOns]) assertFailed(plan(inputs));
});

function assertFailed({ done, output }: Planned) {
  assert.notEqual(done.status, 0);
  assert.equal(output, "");
}

// ---- after-version.sh and gather.sh, on scratch copies

const SUMS = { "linux-x64": "ab".repeat(32), "darwin-arm64": "cd".repeat(32) };
const fileOf = (platform: string) => `announcement-emulator-bundle-${platform}.tar.xz`;

/** A copy of the files after-version.sh runs, with a changelog whose newest entry is 1.2.3, and a release-files directory laid out as release-bundles.yml lays it. `listed` are the sums SHA256SUMS holds. */
function scratch(listed: Record<string, string> = SUMS) {
  const root = mkdtempSync(join(tmpdir(), "ae-release-"));
  for (const path of ["middleware/release/after-version.sh", "middleware/bundle/write-pins.mjs", "middleware/src/release-notes.ts", "middleware/src/disputed-words.ts", "middleware/src/supported.ts", "middleware/supported-versions.json", "pins.env", "middleware/results/playwright-versions/fleet-readings.json"]) {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    cpSync(join(REPOSITORY, path), join(root, path));
  }
  writeFileSync(join(root, "middleware/package.json"), JSON.stringify({ name: "x", version: "1.2.3", private: true }));
  writeFileSync(join(root, "middleware/pins.json"), JSON.stringify({ version: "0.0.0", bundles: {} }, null, 2));
  writeFileSync(join(root, "middleware/CHANGELOG.md"), "# x\n\n## 1.2.3\n\n### Minor Changes\n\n- a: first\n");
  const files = join(root, "release-files");
  mkdirSync(join(files, "assets"), { recursive: true }); mkdirSync(join(files, "pins"));
  for (const [platform, sha256] of Object.entries(SUMS)) writeFileSync(join(files, "pins", `pin-${platform}.json`), JSON.stringify({ platform, file: fileOf(platform), sha256, bytes: 7 }));
  writeFileSync(join(files, "assets", "SHA256SUMS"), Object.entries(listed).map(([platform, sha]) => `${sha}  ${fileOf(platform)}\n`).join(""));
  return { root, files, run: (environment: Record<string, string> = { RELEASE_FILES: files }) => spawnSync("sh", [join(root, "middleware/release/after-version.sh")], { encoding: "utf8", env: { ...process.env, RELEASE_FILES: "", ...environment } }) };
}

test("after-version.sh pins the sums of the release files and appends the measured agreement to the entry of the version", () => {
  const { root, run } = scratch();
  const done = run();
  assert.equal(done.status, 0, done.stderr);
  const pins = JSON.parse(readFileSync(join(root, "middleware/pins.json"), "utf8"));
  assert.equal(pins.version, "1.2.3");
  assert.deepEqual(Object.fromEntries(Object.entries(pins.bundles as Record<string, WithSha256File>).map(([p, b]) => [p, [b.sha256, b.file]])), Object.fromEntries(Object.entries(SUMS).map(([p, s]) => [p, [s, fileOf(p)]])));
  const changelog = readFileSync(join(root, "middleware/CHANGELOG.md"), "utf8");
  assert.match(changelog, /- a: first\n\n### Measured agreement\n\n/);
  const [build] = (JSON.parse(read("middleware/supported-versions.json")) as WithBuilds).builds;
  assert.ok(changelog.includes(`Playwright ${build!.playwright.join(", ")}: Chromium ${build!.chromium}`));
  assert.ok(!existsSync(join(root, "middleware/pins.json.new")));
});

test("after-version.sh fails when a pin's sum is not the one SHA256SUMS lists, and leaves pins.json and the changelog as they were", () => {
  const { root, run } = scratch({ ...SUMS, "darwin-arm64": "ee".repeat(32) });
  const pinsBefore = readFileSync(join(root, "middleware/pins.json"), "utf8"), changelogBefore = readFileSync(join(root, "middleware/CHANGELOG.md"), "utf8");
  const done = run();
  assert.notEqual(done.status, 0);
  assert.match(done.stderr, /darwin-arm64 pins announcement-emulator-bundle-darwin-arm64\.tar\.xz at sha256 cdcd/);
  assert.equal(readFileSync(join(root, "middleware/pins.json"), "utf8"), pinsBefore);
  assert.equal(readFileSync(join(root, "middleware/CHANGELOG.md"), "utf8"), changelogBefore);
  assert.ok(!existsSync(join(root, "middleware/pins.json.new")));
});

test("after-version.sh fails when a pin has no line in SHA256SUMS", () => {
  const done = scratch({ "linux-x64": SUMS["linux-x64"] }).run();
  assert.notEqual(done.status, 0);
  assert.match(done.stderr, /no line for it/);
});

test("after-version.sh fails with no RELEASE_FILES", () => {
  const done = scratch().run({});
  assert.notEqual(done.status, 0);
  assert.match(done.stderr, /RELEASE_FILES/);
});

test("after-version.sh fails when no bundle was built", () => {
  const { files, run } = scratch();
  for (const pin of readdirSync(join(files, "pins"))) rmSync(join(files, "pins", pin));
  const done = run();
  assert.notEqual(done.status, 0);
  assert.match(done.stderr, /has no pin-<platform>\.json/);
});

/** Legs as the two build jobs upload them, merged into one directory: archives, their .sha256 files, pins and the reproducibility records. */
function legs(only?: string[]) {
  const directory = mkdtempSync(join(tmpdir(), "ae-legs-"));
  for (const platform of only ?? Object.keys(SUMS)) {
    writeFileSync(join(directory, fileOf(platform)), `bundle ${platform}`);
    const sha256 = spawnSync("sha256sum", [join(directory, fileOf(platform))], { encoding: "utf8" }).stdout.split(" ", 1)[0]!;
    writeFileSync(join(directory, `${fileOf(platform)}.sha256`), `${sha256}  ${fileOf(platform)}\n`);
    writeFileSync(join(directory, `pin-${platform}.json`), JSON.stringify({ platform, file: fileOf(platform), sha256, bytes: 8 }));
    writeFileSync(join(directory, `reproducible-${platform}.json`), JSON.stringify({ platform, reproducible: true, required: platform === "linux-x64" }));
  }
  return directory;
}
const gather = (directory: string, out = mkdtempSync(join(tmpdir(), "ae-files-"))) => ({ out, done: spawnSync("sh", [join(REPOSITORY, "middleware/release/gather.sh"), directory, out], { encoding: "utf8" }) });

test("gather.sh lays the legs out as the release-files artifact, with a SHA256SUMS that names every bundle and that sha256sum accepts", () => {
  const { out, done } = gather(legs());
  assert.equal(done.status, 0, done.stderr);
  const sums = readFileSync(join(out, "assets", "SHA256SUMS"), "utf8").trim().split("\n");
  assert.deepEqual(sums.map((l) => l.split("  ", 2)[1]), [fileOf("darwin-arm64"), fileOf("linux-x64")]);
  for (const platform of Object.keys(SUMS)) for (const path of [`assets/${fileOf(platform)}`, `assets/${fileOf(platform)}.sha256`, `pins/pin-${platform}.json`, `report/reproducible-${platform}.json`]) assert.ok(existsSync(join(out, path)), path);
  assert.equal(spawnSync("sha256sum", ["-c", "SHA256SUMS"], { cwd: join(out, "assets") }).status, 0);
});

test("gather.sh fails for a bundle that has no pin and for a pin that is not its bundle's sum", () => {
  const unpinned = legs();
  rmSync(join(unpinned, "pin-darwin-arm64.json"));
  assert.notEqual(gather(unpinned).done.status, 0);
  const wrong = legs();
  writeFileSync(join(wrong, "pin-linux-x64.json"), JSON.stringify({ platform: "linux-x64", file: fileOf("linux-x64"), sha256: "ff".repeat(32), bytes: 8 }));
  const { done } = gather(wrong);
  assert.notEqual(done.status, 0);
  assert.match(done.stderr, /linux-x64 pins/);
});

// ---- install-check.sh, with npm and Playwright stubbed

/** `uname -s` and `uname -m` on each platform that has a bundle. */
const MACHINES = { "linux-x64": ["Linux", "x86_64"], "linux-arm64": ["Linux", "aarch64"], "darwin-arm64": ["Darwin", "arm64"] } as const;
const [NEWEST] = (JSON.parse(read("middleware/supported-versions.json")) as WithBuilds).builds;

/** The steps of the check in the order they must run; `expectation` is what the sample suite's report is held to. */
const steps = (expectation: string) => ["npx foresay install", "npx foresay doctor", "npx playwright test --project=fixtures", `node check-report.mjs ${expectation} ${NEWEST!.chromium}`];

/**
 * Runs install-check.sh on `platform` with npm, npx, uname and the suite's checker stubbed: each call is recorded, and the call named `failing` exits 1. The mirror and the curl that waits for it are real, on this machine.
 * `playwright test` also fails outside a copy of the sample suite. The caller here has a `PORT` set, which the suite no longer minds: it serves on a port of its own and gives its server that one (A11-654).
 */
function installCheck({ platform = "linux-x64" as keyof typeof MACHINES, failing = "", copyFails = false } = {}) {
  const root = mkdtempSync(join(tmpdir(), "ae-install-"));
  const bin = join(root, "bin"), dry = join(root, "dry"), files = join(root, "files"), calls = join(root, "calls"), log = join(root, "log");
  for (const directory of [bin, dry, join(files, "assets")]) mkdirSync(directory, { recursive: true });
  writeFileSync(join(dry, "version"), "1.2.3\n"); writeFileSync(join(files, "assets", "SHA256SUMS"), "");
  const stub = (name: string, body: string) => writeFileSync(join(bin, name), `#!/bin/sh\n${body}\n`, { mode: 0o755 });
  const record = (name: string) => `call="${name} $*"; echo "$call" >> "${calls}"; [ "$call" != "${failing}" ] || exit 1`;
  const [system, machine] = MACHINES[platform];
  stub("uname", `[ "$1" = -s ] && echo ${system} || echo ${machine}`);
  stub("npm", record("npm"));
  stub("npx", `${record("npx")}
case "$call" in
  "npx foresay install") echo "sha256 ${"a".repeat(64)} matches the pin" ;;
  "npx playwright test"*) [ -d tests/fixtures ] && [ "$(pwd -P)" != "$(cd "${REPOSITORY}middleware/sample-suite" && pwd -P)" ] ;;
esac`);
  if (copyFails) stub("cp", `case "$*" in *sample-suite*) exit 1 ;; *) exec /bin/cp "$@" ;; esac`);
  stub("node", `[ "$1" = check-report.mjs ] || exec "${process.execPath}" "$@"\n${record("node")}\n[ -f check-report.mjs ]`);
  const done = spawnSync("sh", [join(REPOSITORY, "middleware/release/install-check.sh"), dry, files, log], { encoding: "utf8", env: { ...process.env, MIRROR_PORT: "", PORT: "3000", PATH: `${bin}:${process.env.PATH}` } });
  return { done, calls: existsSync(calls) ? readFileSync(calls, "utf8").trim().split("\n") : [] };
}

test("install-check.sh installs the packed package and then runs the sample suite's fixtures project and its check of the report, on every platform with a bundle", () => {
  for (const platform of Object.keys(MACHINES) as (keyof typeof MACHINES)[]) {
    const { done, calls } = installCheck({ platform });
    assert.equal(done.status, 0, `${platform}: ${done.stderr}${done.stdout}`);
    // the Linux figures are x64 readings: a report on Linux arm64 says "not measured", and the check holds it to that
    const expected = steps(platform === "linux-arm64" ? "--expect-unmeasured" : "--expect-measured");
    assert.deepEqual(calls.filter((call) => expected.includes(call)), expected, platform);
    const installed = calls.find((call) => call.startsWith("npm i -D ")) ?? "";
    assert.ok(installed.endsWith(`-1.2.3.tgz @playwright/test@${NEWEST!.playwright.at(-1)}`), installed);
  }
});

test("install-check.sh fails when any step fails, so that a later step that passes cannot hide it", () => {
  for (const failing of steps("--expect-measured")) {
    const { done, calls } = installCheck({ failing });
    assert.notEqual(done.status, 0, `${failing} failed and the check passed`);
    assert.equal(calls.at(-1), failing, "nothing runs after the step that failed");
  }
});

test("install-check.sh installs nothing when the sample suite cannot be copied, rather than installing into the caller's directory", () => {
  const { done, calls } = installCheck({ copyFails: true });
  assert.notEqual(done.status, 0);
  assert.deepEqual(calls, []);
});

test("the release scripts are executable", () => {
  for (const script of ["after-version.sh", "dry-run.sh", "gather.sh", "install-check.sh"]) assert.doesNotThrow(() => accessSync(join(REPOSITORY, "middleware/release", script), constants.X_OK), script);
});
