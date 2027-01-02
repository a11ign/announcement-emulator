import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, matchesGlob } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { parse } from "yaml";

import type { BuildsOfResult, Claims, Expressed, Job, NamedExamOver, Narrowed, Policy, PullRequestEventOver, ReviewEventOver, Row, Step, StepShape, Strategy, TraceRunsOver, Tsconfig, WithDirectoryUse, WithEnv as WithEnvironment, WithInclude, WithMatrix, WithName, WithOn, WithOutputs, WithPermissions, WithScripts, WithShard, WithTextEnvironment, WithTimeout, Workflow } from "./ci-shape.types.ts";
import { COMPARE_STEP } from "./wait-for-trace.ts";

// CI runs only what a change needs (A11-260). Every workflow in .github/workflows is read as YAML and never as words, so a comment that explains a rule cannot satisfy a search for it. The spike's matrices are made by
// its `mode` job, so that job's script is run here, once for each kind of pull request and once for the other events, and the rows it prints are what is counted.

const REPOSITORY = fileURLToPath(new URL("../..", import.meta.url));
const WORKFLOWS = join(REPOSITORY, ".github", "workflows");

const names = readdirSync(WORKFLOWS).filter((file) => /\.ya?ml$/.test(file));
const workflows = new Map(names.map((name) => [name, parse(readFileSync(join(WORKFLOWS, name), "utf8")) as Workflow]));
const workflow = (name: string): Workflow => workflows.get(name) ?? assert.fail(`${name} is not in .github/workflows`);
const jobsOf = (name: string): [string, Job][] => Object.entries(workflow(name).jobs ?? {});
const stepsOf = (job: Job): Step[] => job.steps ?? [];
/** Whether the job named `name` is one that only ends a pull request's run when the job it is named for fails (HEY-680). `workflow-check` holds its shape. */
const isEnder = (name: string) => name.startsWith("end-");
/**
 * The jobs of the workflow `name` that do its work. An `end-<job>` runs on a draft too, as the shape `workflow-check` asks for names no draft: it checks out nothing and finds nothing to end.
 */
const ownJobsOf = (name: string): [string, Job][] => jobsOf(name).filter(([job]) => !isEnder(job));
/** The job of the workflow `file` whose id is `id`. */
const jobOf = (file: string, id: string): Job => workflow(file).jobs?.[id] ?? assert.fail(`${file} has no job ${id}`);

const DRAFT = "github.event_name != 'pull_request' || !github.event.pull_request.draft";
const SPIKE = "middleware-spike.yml";
/** The `if` of the spike's jobs that no pull request runs, draft or not. */
const NOT_ON_PULL_REQUEST = "github.event_name != 'pull_request'";
const RELEASE = "release.yml";
const AUTO_ARM = "auto-arm.yml";
const END_STALE = "end-stale-runs.yml";
/** The workflows that a fleet capture window starts by committing a stamp file (A11-229, A11-230, A11-234). */
const MEASUREMENTS = names.filter((name) => workflow(name).on?.push?.paths?.some((path) => path.startsWith("middleware/results/")));

/** Whether the workflow, or a workflow it calls from this repository, names a macOS runner. */
function usesMacos(name: string, seen: string[] = []): boolean {
  if (seen.includes(name)) return false;
  const document = workflow(name);
  const called = jobsOf(name).flatMap(([, job]) => (job.uses?.startsWith("./.github/workflows/") ? [job.uses.split("/").pop()!] : []));
  return strings(document).some((text) => /macos-/.test(text)) || called.some((callee) => usesMacos(callee, [...seen, name]));
}

/** Every string in the parsed document: what the workflow says, with its comments left out. */
function strings(value: unknown): string[] {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.flatMap(strings);
  if (value && typeof value === "object") return Object.values(value).flatMap(strings);
  return [];
}

const modeRuns = new Map<string, Record<string, WithInclude>>();

/** The macOS jobs of the spike that a pull request runs, one for each row. */
const macosRows = (): Row[] => jobsOf(SPIKE).filter(([, job]) => job.if !== NOT_ON_PULL_REQUEST)
  .flatMap(([, job]) => (/macos/.test(job["runs-on"] ?? "") ? [{}] : rowsOf(job, "pull_request").filter((row) => String(row.runner).startsWith("macos"))));

/** The rows a job of the spike runs for an event: its matrix is `fromJSON(needs.mode.outputs.<name>)`. A job with no matrix is one row. */
function rowsOf(job: Job, event: string): Row[] {
  const matrix = job.strategy?.matrix;
  if (matrix === undefined) return [{}];
  const output = /needs\.mode\.outputs\.([\w-]+)/.exec(matrix)?.[1] ?? assert.fail(`the matrix ${matrix} is not made by the mode job`);
  return modeOutputs(event)[output]!.include;
}

/** What the spike's `mode` job prints for an event, as parsed JSON by output name. The script is run once for each event. */
function modeOutputs(event: string): Record<string, WithInclude> {
  if (!modeRuns.has(event)) modeRuns.set(event, runModeJob(event));
  return modeRuns.get(event)!;
}

function runModeJob(event: string): Record<string, WithInclude> {
  const step = stepsOf(workflow(SPIKE).jobs!.mode!).find((s) => s.id === "mode") ?? assert.fail("the mode job has no step `mode`");
  const directory = mkdtempSync(join(tmpdir(), "ae-mode-"));
  const output = join(directory, "output"), summary = join(directory, "summary");
  const ran = spawnSync("bash", ["-c", step.run!], { encoding: "utf8", env: { PATH: process.env.PATH, EVENT_NAME: event, GITHUB_OUTPUT: output, GITHUB_STEP_SUMMARY: summary } });
  assert.equal(ran.status, 0, ran.stderr);
  const lines = readFileSync(output, "utf8").trim().split("\n");
  return Object.fromEntries(lines.map((line) => [line.slice(0, line.indexOf("=")), JSON.parse(line.slice(line.indexOf("=") + 1))]));
}

// ---- 1: a new push cancels the run it supersedes

test("every workflow with a pull_request trigger has a concurrency group of the pull request that cancels on pull_request", () => {
  // auto-arm.yml (A11-536) and end-stale-runs.yml (A11-1263) are the exceptions: the first's `pull_request` run only starts `relay`, which holds its own per-pull-request group on the JOB (pinned in section 7), and each run of the second looks at every pull request's runs.
  const withPullRequest = names.filter((name) => name !== AUTO_ARM && name !== END_STALE && "pull_request" in (workflow(name).on ?? {}));
  assert.ok(withPullRequest.includes("ci.yml") && withPullRequest.includes(SPIKE) && withPullRequest.includes("release-dry-run.yml"), withPullRequest.join(", "));
  for (const name of withPullRequest) {
    const concurrency = workflow(name).concurrency ?? assert.fail(`${name} has no concurrency`);
    assert.match(concurrency.group ?? "", /github\.event\.pull_request\.number/, `${name}: the group names the pull request`);
    const cancel = concurrency["cancel-in-progress"];
    assert.ok(cancel === true || /github\.event_name == 'pull_request'/.test(String(cancel)), `${name}: cancel-in-progress is ${String(cancel)}`);
  }
});

test("A11-342: ci.yml starts on a push and not on an edit of the pull request, so a push and the edit of its body that follows it start one run of a head and not two, one of them cancelled", () => {
  const types = workflow("ci.yml").on?.pull_request?.types ?? assert.fail("ci.yml has no pull_request types");
  assert.deepEqual([...types].sort(), ["opened", "ready_for_review", "reopened", "synchronize"]);
  // auto-arm.yml starts on an edit of a pull request's BASE only (its `relay`'s `if:`, pinned in section 7); it is no CI run.
  for (const name of names.filter((file) => file !== AUTO_ARM)) assert.ok(!(workflow(name).on?.pull_request?.types ?? []).includes("edited"), `${name} starts on an edit`);
});

test("A11-1263: every job of a scheduled workflow ends by saying what failed and what merged since the last green night", () => {
  const silent = [SPIKE, "release-dry-run.yml", "release-bundles.yml"].flatMap((name) => ownJobsOf(name)
    .filter(([job, definition]) => !definition.uses && !isEnder(job) && !isReport(stepsOf(definition).at(-1)))
    .map(([job]) => `${name}: ${job}`));
  assert.deepEqual(silent, []);
});

test("A11-1263: release.yml's own jobs report a failed night too: plan in its last step, and release, which can hold no step, in a job that runs only when it fails", () => {
  const jobs = Object.fromEntries(jobsOf(RELEASE));
  assert.ok(isReport(jobsOf(RELEASE).filter(([name]) => name === "plan").flatMap(([, job]) => stepsOf(job)).at(-1)), "plan does not end with the report");
  const report = jobs["release-report"] ?? assert.fail("release.yml has no job release-report");
  assert.deepEqual([report.needs, report.if], [["release"], "failure() && needs.release.result == 'failure'"]);
  const last = stepsOf(report).at(-1) as Step & WithTextEnvironment;
  assert.deepEqual([last.run, last.env?.NIGHTLY_JOB], ["node middleware/src/nightly-report.ts", "release"]);
});

/** Whether `step` is the one that reports a failed night. */
const isReport = (step?: Step) => step?.run === "node middleware/src/nightly-report.ts" && step.if === "failure() && github.event_name == 'schedule'";

/** `text` with each `${{ a || (b == 1 && c) }}` in it replaced by the first of its alternatives that holds in `context`. */
const filled = (text: string, context: object): string =>
  text.replaceAll(/\$\{\{ (.*?) \}\}/g, (_, expression: string) => String(expression.split(" || ").map((alternative) => allOf(context, alternative)).find(Boolean) ?? ""));

/** What the `&&` chain `chain` gives in `context`, as Actions reads it: its last term, or the first one that does not hold. */
function allOf(context: object, chain: string): unknown {
  const values = chain.replaceAll(/[()]/g, "").split(" && ").map((term) => termOf(context, term));
  return values.find((value) => !value) ?? values.at(-1);
}

/** The value in `context` of the path `term`, or whether it equals what follows `==` in it. */
function termOf(context: object, term: string): unknown {
  const [path = "", expected] = term.split(" == ", 2);
  const value = valueAt(context, path);
  return expected === undefined ? value : String(value) === expected;
}

/** What `context` holds at the dotted `path`. */
function valueAt(context: unknown, path: string): unknown {
  let at = context;
  for (const key of path.split(".")) at = (at as Record<string, unknown> | undefined)?.[key];
  return at;
}

test("A11-1263: two builds of one merge-queue entry are in one concurrency group of ci.yml that cancels, and two entries are not", () => {
  const { group = "", "cancel-in-progress": cancel } = workflow("ci.yml").concurrency ?? {};
  const build = (number: number, base: string, attempt = 1) => filled(group, {
    github: { run_attempt: attempt, event: { merge_group: { head_commit: { message: `Merge pull request #${number} from a11ign/b\n\ntitle` } } }, ref: `refs/heads/gh-readonly-queue/main/pr-${number}-${base}` },
  });
  assert.equal(build(541, "50c132a4"), build(541, "aebd9205"));
  assert.notEqual(build(541, "50c132a4"), build(533, "50c132a4"));
  assert.notEqual(build(541, "50c132a4", 2), build(541, "aebd9205"), "an old build run again by hand must not end the current one");
  assert.match(String(cancel), /github\.event_name == 'merge_group'/);
});

test("A11-1263: end-stale-runs.yml starts when a pull request closes or leaves the queue, and by hand, and one sweep runs at a time", () => {
  const { on = {}, concurrency } = workflow(END_STALE);
  assert.deepEqual(Object.keys(on).toSorted((a, b) => a.localeCompare(b)), ["pull_request", "workflow_dispatch"]);
  assert.deepEqual(on.pull_request, { types: ["closed", "dequeued"] });
  assert.deepEqual(concurrency, { group: "end-stale-runs", "cancel-in-progress": false });
});

test("A11-1263: end-stale-runs.yml runs the default branch's script with the right to cancel and read only, writes no value into a script, and has a time limit", () => {
  assert.deepEqual((workflow(END_STALE) as WithPermissions).permissions, {});
  const job = jobOf(END_STALE, "sweep");
  assert.deepEqual(job.permissions, { actions: "read", contents: "read", "pull-requests": "read" });
  assert.equal(job["timeout-minutes"], 5);
  const [first] = stepsOf(job);
  const checkout = (first?.with ?? {}) as Record<string, unknown>;
  assert.equal(checkout.ref, "${{ github.event.repository.default_branch }}");
  assert.equal(checkout["persist-credentials"], false);
  assert.deepEqual(stepsOf(job).flatMap((step) => step.run ?? []), ["node middleware/src/end-stale-runs.ts --cancels-to-output"]);
  assert.match(String(checkout["sparse-checkout"]), /src\/end-stale-runs\.ts\n.*src\/rerun-no-runner\.ts/s, "a module the script loads is not checked out");
});

/** The one step of `cancel`, run over the run ids `runs` with a `gh` that has run 2 finished already and cannot end run 3. */
function cancelOf(runs: string): number | null {
  const script = stepsOf(jobOf(END_STALE, "cancel"))[0]?.run ?? assert.fail("cancel runs nothing");
  return withDirectory((directory) => {
    writeFileSync(join(directory, "gh"), `#!/bin/sh\ncase "$4" in */runs/2/*) echo "gh: Conflict (HTTP 409)" >&2; exit 1 ;; */runs/3/*) echo "gh: Server Error (HTTP 502)" >&2; exit 1 ;; esac\n`, { mode: 0o755 });
    return spawnSync("bash", ["-e", "-c", script], { env: { PATH: `${directory}:${process.env.PATH}`, REPOSITORY: "o/r", RUNS: runs } }).status;
  });
}

test("HEY-680: the job that ends stale runs holds actions: write alone, checks out nothing, and fails only for a run that it could not end and that had not finished", () => {
  const job = jobOf(END_STALE, "cancel");
  assert.deepEqual(job.permissions, { actions: "write" });
  assert.deepEqual(stepsOf(job).map((step) => step.uses), [undefined]);
  assert.deepEqual([cancelOf("1 2"), cancelOf("3 1")], [0, 1]);
});

test("a nightly, a dispatch and a release run of the spike and of the dry run are never cancelled", () => {
  for (const name of [SPIKE, "release-dry-run.yml"]) assert.match(String(workflow(name).concurrency!["cancel-in-progress"]), /github\.event_name == 'pull_request'/, name);
});

test("the night's calls of the spike and of the dry run are in concurrency groups of their own, not a dispatch's, so a dispatch cannot drop one as the older pending run", () => {
  for (const name of [SPIKE, "release-dry-run.yml"]) assert.match(workflow(name).concurrency!.group!, /github\.workflow/, name);
});

// ---- 2: macOS runs only for a relevant pull request

test("a workflow with a macOS job, or one that calls a workflow with one, filters its pull_request by paths, filters its push to the stamp that asks for it, and is not run by the merge queue", () => {
  const costly = names.filter((name) => usesMacos(name));
  assert.deepEqual(costly.sort(), ["agreement-round-2.yml", "agreement-round-3.yml", "agreement-round-4.yml", "agreement-round.yml", "devtools-source-agreement.yml", "load-sweep-macos.yml", "playwright-versions-agreement.yml", "production-exam.yml", "release-bundles.yml", "release-dry-run.yml", "release.yml", "middleware-spike.yml", "tab-stops-macos.yml", "tree-source-agreement.yml"].sort());
  for (const name of costly) {
    const on = workflow(name).on ?? {};
    assert.ok(!("merge_group" in on), `${name}: not on the merge queue`);
    if ("pull_request" in on) assert.ok(on.pull_request?.paths?.length, `${name}: pull_request has no paths`);
    if ("push" in on) assert.ok(on.push?.paths?.length && on.push.paths.every((path) => path.startsWith("middleware/results/")), `${name}: push is not a stamp file`);
  }
});

test("A11-1263: release.yml is the nightly run of the spike and of the dry run, which have no schedule of their own, and only its release job waits for the package not to be private", () => {
  assert.deepEqual(Object.keys(workflow(RELEASE).on ?? {}), ["schedule"]);
  for (const name of [SPIKE, "release-dry-run.yml"]) assert.ok(!("schedule" in (workflow(name).on ?? {})), `${name}: a second run each night, of a commit that may not be the released one`);
  const jobs = Object.fromEntries(jobsOf(RELEASE));
  assert.deepEqual(Object.keys(jobs).toSorted((a, b) => a.localeCompare(b)), ["plan", "rehearsal", "release", "release-report", "spike"]);
  const conditions = jobsOf(RELEASE).filter(([name]) => name === "spike" || name === "rehearsal").map(([, job]) => [job.if, job.needs]);
  assert.deepEqual(conditions, [[undefined, undefined], [undefined, undefined]], "the checks of the night run while the package is private");
  assert.equal(jobs.release?.if, "needs.plan.outputs.publish == 'true'", "no status function, so a red need skips it");
  assert.deepEqual([jobs.release?.needs ?? []].flat().toSorted((a, b) => a.localeCompare(b)), ["plan", "rehearsal", "spike"]);
});

test("an ordinary pull request runs nothing in the spike, and one that changes a keep input runs bundle and trace only (A11-1263)", () => {
  const { paths = [] } = workflow(SPIKE).on?.pull_request ?? {};
  assert.deepEqual(ORDINARY_FILES.filter((file) => paths.some((path) => matchesGlob(file, path))), []);
  assert.deepEqual(["transcripts", "bundle-format", "demo"].map((job) => new Map(jobsOf(SPIKE)).get(job)?.if), Array.from({ length: 3 }, () => NOT_ON_PULL_REQUEST));
  assert.deepEqual(modeOutputs("pull_request").demo?.include, []);
});

test("the nightly and a dispatch run the spike on every platform, with a bundle and a trace row for each and demo rows for the two that have a measured Playwright list, and the macOS demo rows take the bundle job's bundle", () => {
  for (const event of ["schedule", "workflow_dispatch"]) {
    const modeOut = modeOutputs(event);
    for (const output of ["bundle", "trace"]) assert.deepEqual([...new Set(modeOut[output]!.include.map((row) => row.platform))].sort(), ["darwin-arm64", "linux-arm64", "linux-x64"], `${event}: ${output}`);
    assert.deepEqual([...new Set(modeOut.demo!.include.map((row) => row.platform))].sort(), ["darwin-arm64", "linux-x64"], `${event}: demo`);
    assert.equal(modeOut.demo!.include.filter((row) => row.platform === "darwin-arm64").length, 4, `${event}: every macOS demo row`);
  }
  assert.deepEqual(buildsOf("schedule").filter(({ job }) => job === "demo"), [], "no demo row builds a bundle of its own");
  assert.equal(modeOutputs("schedule").demo!.include.filter((row) => row.platform === "linux-x64").length, 5, "the nightly run takes every Linux row");
});

test("a workflow that serves its own bundle to `foresay install` lays the mirror out as a Release is, <host>/v<version>/<file>: the directory alone answers 404", () => {
  for (const name of [SPIKE, "agreement-round-2.yml", "agreement-round-3.yml", "agreement-round-4.yml", "load-sweep-macos.yml", "production-exam.yml", "tab-stops-macos.yml"]) {
    const serving = jobsOf(name).flatMap(([, job]) => stepsOf(job)).filter((step) => /ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST=/.test(step.run ?? ""));
    assert.ok(serving.length > 0, `${name} names a mirror`);
    for (const step of serving) assert.match(step.run!, /ln -s "\$RUNNER_TEMP\/bundle" "\$RUNNER_TEMP\/mirror\/v\$\(node -p[\s\S]*cd "\$RUNNER_TEMP\/mirror" && python3 -m http\.server/, name);
  }
});

// ---- 3: one build of the bundle for each platform

/** The platform of each build of the bundle that `build.sh` makes in a run of the spike for `event`, with the job that makes it. */
function buildsOf(event: string): BuildsOfResult[] {
  return jobsOf(SPIKE).flatMap(([job, definition]) => stepsOf(definition)
    .filter((step) => /bundle\/build\.sh \$\{\{ matrix\.platform/.test(step.run ?? ""))
    .flatMap(() => rowsOf(definition, event).map((row) => ({ platform: String(row.platform), job }))));
}

test("build.sh is never run as a layout-only rebuild, and trace.sh takes the full layout it is given", () => {
  for (const [name, job] of jobsOf(SPIKE)) for (const step of stepsOf(job)) {
    assert.doesNotMatch(step.run ?? "", /--layout-only/, `${name}: a layout-only rebuild`);
    if (/trace\.sh/.test(step.run ?? "")) assert.match(step.run!, /--full-dir/, `${name}: trace.sh builds a layout of its own`);
  }
});

test("a run of the spike builds the bundle once for each platform it runs on, and for no other", () => {
  for (const event of ["pull_request", "schedule"]) {
    const builds = buildsOf(event).map(({ job, platform }) => `${job} ${platform}`).toSorted((a, b) => a.localeCompare(b));
    assert.deepEqual(builds, ["bundle darwin-arm64", "bundle linux-arm64", "bundle linux-x64"], event);
  }
});

test("linux-arm64 (A11-232) is built, replayed and traced on GitHub's free arm runner in a pull request and in a full run, and has no demo row: no Playwright list is measured on arm", () => {
  for (const event of ["pull_request", "schedule", "workflow_dispatch", "push"]) {
    const modeOut = modeOutputs(event);
    for (const output of ["bundle", "trace"]) {
      const rows = modeOut[output]!.include.filter((row) => row.platform === "linux-arm64");
      assert.deepEqual(rows.map((row) => row.runner), ["ubuntu-24.04-arm"], `${event}: ${output}`);
    }
    assert.deepEqual(modeOut.trace!.include.filter((row) => row.platform === "linux-arm64").map((row) => row.deps), ["--with-deps"], `${event}: the arm trace installs the browser's system libraries`);
    assert.ok(modeOut.demo!.include.every((row) => row.platform !== "linux-arm64"), `${event}: a demo row on arm`);
  }
  assert.equal(macosRows().length, 2, "bundle and trace: the arm rows are not macOS minutes");
  assert.equal(workflow(SPIKE).jobs!.transcripts!.strategy!.matrix, workflow(SPIKE).jobs!.bundle!.strategy!.matrix, "transcripts replays every platform that is built");
});

test("the spike does not build the archive twice to compare: that check is release-bundles.yml's, which the dry run calls", () => {
  const compares = (name: string) => strings(workflow(name)).some((text) => /cmp -s/.test(text));
  assert.equal(compares(SPIKE), false);
  assert.equal(compares("release-bundles.yml"), true);
  assert.equal(workflow("release-dry-run.yml").jobs!.bundles!.uses, "./.github/workflows/release-bundles.yml");
  assert.equal(new Map(jobsOf(RELEASE)).get("rehearsal")?.uses, "./.github/workflows/release-dry-run.yml", "the dry run is nightly");
});

/** The name of an artifact with the matrix platform left as a placeholder, so that an upload and a download of one platform's file are the same name. */
const artifactName = (step: Step) => (step.with?.name ?? "").replace(/\$\{\{ matrix\.platform \}\}/, "<platform>");

test("the spike still proves what it proved: no browser in the archive, the transcripts, the format choice, the lists, and the live comparison of the lean bundle with the full layout", () => {
  const ran = (job: string, command: RegExp) => stepsOf(workflow(SPIKE).jobs![job]!).some((step) => command.test(step.run ?? ""));
  assert.ok(ran("bundle", /check_no_browser\.py/), "bundle: no browser");
  assert.ok(ran("transcripts", /compare_bundles\.py replay/), "transcripts: replay");
  assert.ok(ran("bundle-format", /sizes\.py"? choose/), "bundle-format: the format is the measured one");
  assert.ok(ran("trace", /trace\.sh/), "trace: the lists");
  assert.ok(ran("demo", /compare_bundles\.py"? misses/) && ran("demo", /compare_live\.py/), "demo: the live comparison");
});

test("every artifact a job of the spike downloads is uploaded by a job it needs", () => {
  const jobs = new Map(jobsOf(SPIKE));
  const uploadedBy = (name: string) => [...jobs].filter(([, job]) => stepsOf(job).some((step) => step.uses?.startsWith("actions/upload-artifact") && artifactName(step) === name)).map(([job]) => job);
  let downloads = 0;
  for (const [name, job] of jobs) for (const step of stepsOf(job).filter((s) => s.uses?.startsWith("actions/download-artifact") && artifactName(s) !== "")) {
    downloads++;
    const needs = [job.needs ?? []].flat();
    assert.ok(uploadedBy(artifactName(step)).some((uploader) => needs.includes(uploader)), `${name} downloads ${artifactName(step)}, which none of ${needs.join(", ")} uploads`);
  }
  assert.ok(downloads >= 5, "the downloads are found");
});

test("every matrix key a job of the spike reads is in every row the mode job makes for it", () => {
  for (const [name, job] of jobsOf(SPIKE).filter(([, j]) => j.strategy?.matrix)) {
    const keys = [...new Set([...JSON.stringify(job).matchAll(/matrix\.([\w-]+)/g)].map((match) => match[1]!))];
    const rows = ["pull_request", "schedule"].flatMap((event) => rowsOf(job, event));
    for (const row of rows) assert.deepEqual(keys.filter((key) => !(key in row)), [], `${name}: ${JSON.stringify(row)}`);
  }
});

// ---- 4: the spike runs on a dispatch and by release.yml's nightly call, and on a pull request only for a keep input

test("the spike runs for a pull request that changes a keep input, on dispatch and by call, and not on a push or the merge queue", () => {
  const on = workflow(SPIKE).on ?? {};
  assert.deepEqual(Object.keys(on).toSorted((a, b) => a.localeCompare(b)), ["pull_request", "workflow_call", "workflow_dispatch"]);
  assert.deepEqual(on.pull_request?.paths, ["pins.env", "middleware/bundle/keep/**", "middleware/bundle/trace.sh", "middleware/bundle/keep.py", "middleware/bundle/compare_bundles.py", "middleware/runtime/import_trace.py"]);
  assert.ok(on.pull_request?.types?.includes("ready_for_review"), "a draft that is marked ready runs");
});

/** Whether `job` of the workflow `name` is one that no pull request runs, draft or not. */
const isNeverForAPullRequest = (name: string, job: string) => name === SPIKE && ["transcripts", "bundle-format", "demo"].includes(job);

test("a draft pull request runs none of the spike's jobs and none of the dry run's", () => {
  const costly = [SPIKE, "release-dry-run.yml"];
  for (const name of costly) for (const [job, definition] of ownJobsOf(name)) {
    if (name === SPIKE && job === "trace") assert.equal(traceRuns({ draft: true }), false, "trace");
    else assert.equal(definition.if, isNeverForAPullRequest(name, job) ? NOT_ON_PULL_REQUEST : DRAFT, `${name}: ${job}`);
  }
});

test("the dry run is for a pull request that changes the release machinery, for a dispatch and for release.yml's call", () => {
  const on = workflow("release-dry-run.yml").on ?? {};
  assert.deepEqual(Object.keys(on).sort(), ["pull_request", "workflow_call", "workflow_dispatch"]);
  assert.deepEqual(on.pull_request!.paths, [".github/workflows/release*.yml", "middleware/release/**", "middleware/bundle/write-pins.mjs", "middleware/pins.json"]);
});

test("A11-1263: a failed night of release-bundles.yml names its file, as the spike has a `bundle` job too and both run under release.yml", () => {
  const named = jobsOf("release-bundles.yml").flatMap(([, job]) => stepsOf(job)).map((step) => (step as Step & WithTextEnvironment).env?.NIGHTLY_JOB).filter(Boolean);
  assert.deepEqual(named.map((name) => String(name).startsWith("release-bundles ${{ github.job }}")), [true, true]);
});

// ---- 5: the measurements run when somebody asks

test("the ten measurement workflows are found, so that the tests below hold each of them", () => {
  assert.deepEqual([...MEASUREMENTS].sort(), ["agreement-round-2.yml", "agreement-round-3.yml", "agreement-round-4.yml", "agreement-round.yml", "devtools-source-agreement.yml", "load-sweep-macos.yml", "playwright-versions-agreement.yml", "production-exam.yml", "tab-stops-macos.yml", "tree-source-agreement.yml"]);
});

test("the agreement workflows run when their stamp file is pushed and on dispatch, never on a schedule or a pull request, and a measurement is never cancelled", () => {
  for (const name of MEASUREMENTS) {
    const on = workflow(name).on ?? {};
    assert.deepEqual(Object.keys(on).sort(), ["push", "workflow_dispatch"], name);
    assert.equal(workflow(name).concurrency!["cancel-in-progress"], false, name);
  }
});

test("round four's matrix deals the pages into as many shards as shard_pages.py is asked for, so no page is left out of the readings", () => {
  const round = workflow("agreement-round-4.yml");
  const matrix = round.jobs!.reading!.strategy!.matrix as unknown as WithShard;
  const asked = (round as WithEnvironment).env!.SHARDS;
  assert.deepEqual(matrix.shard, Array.from({ length: asked }, (_, i) => i + 1));
});

test("A11-665: the production exam deals each build's pages into 4 shards, so 8 jobs, at most 5 of them at once", () => {
  const exam = workflow("production-exam.yml");
  const strategy = exam.jobs!.reading!.strategy as unknown as Strategy;
  assert.equal(strategy["max-parallel"], 5);
  assert.deepEqual(strategy.matrix.shard, [1, 2, 3, 4]);
  assert.equal(strategy.matrix.build.length * strategy.matrix.shard.length, 8);
});

test("A11-641: the production exam runs at most 5 macOS jobs at once, and deals its pages into as many shards as it asks shard_pages.py for", () => {
  const exam = workflow("production-exam.yml");
  const strategy = exam.jobs!.reading!.strategy as unknown as WithMatrix;
  assert.ok(strategy["max-parallel"] <= 5, `max-parallel is ${strategy["max-parallel"]}`);
  const asked = (exam as WithEnvironment).env!.SHARDS;
  assert.deepEqual(strategy.matrix.shard, Array.from({ length: asked }, (_, i) => i + 1));
});

/** The production exam's step that names the exam, run as the runner runs it, with a `gh` that answers any request from a list of pushed files, through jq. */
function namedExam(pushed: string[], over: NamedExamOver = {}) {
  const step = stepsOf(workflow("production-exam.yml").jobs!.draft!).find((s) => s.id === "exam") ?? assert.fail("the draft job has no step `exam`");
  const directory = mkdtempSync(join(tmpdir(), "ae-exam-"));
  const output = join(directory, "output"), files = join(directory, "files.json"), requests = join(directory, "requests");
  writeFileSync(files, JSON.stringify({ files: pushed.map((filename) => ({ filename })) }));
  writeFileSync(output, "");
  writeFileSync(requests, "");
  writeFileSync(join(directory, "gh"), `#!/bin/sh\necho "$2" >> "${requests}"\nexec jq -r "$4" "${files}"\n`, { mode: 0o755 });
  const environment = { PATH: `${directory}:${process.env.PATH}`, GITHUB_OUTPUT: output, REPOSITORY: "o/r", ASKED: "", BEFORE: "a1", SHA: "b2", ...over };
  const ran = spawnSync("bash", ["-c", step.run!], { encoding: "utf8", env: environment });
  return { status: ran.status, output: readFileSync(output, "utf8").trim(), asked: readFileSync(requests, "utf8").trim() };
}

test("A11-642: a push names the exam by the stamp it changed among its other files, a dispatch by its input, and anything but one known exam is refused", () => {
  const stamp = (exam: string) => `middleware/results/${exam}/macos-run.txt`;
  const beside = ["README.md", "middleware/agreement/round.py", "middleware/results/production-exam-2/rule.md"];
  assert.deepEqual(namedExam([...beside, stamp("production-exam-2")]), { status: 0, output: "exam=production-exam-2", asked: "repos/o/r/compare/a1...b2" });
  assert.deepEqual(namedExam([stamp("production-exam"), ...beside], { BEFORE: "0000000000" }), { status: 0, output: "exam=production-exam", asked: "repos/o/r/commits/b2" });
  assert.deepEqual(namedExam([], { ASKED: "production-exam-2" }), { status: 0, output: "exam=production-exam-2", asked: "" });
  assert.deepEqual(namedExam([...beside, stamp("production-exam-3")]), { status: 0, output: "exam=production-exam-3", asked: "repos/o/r/compare/a1...b2" });
  assert.deepEqual(namedExam([], { ASKED: "production-exam-3" }), { status: 0, output: "exam=production-exam-3", asked: "" });
  for (const refused of [namedExam(beside), namedExam([stamp("production-exam"), stamp("production-exam-2")]), namedExam([stamp("production-exam-9")]), namedExam([], { ASKED: "../x" })]) {
    assert.notEqual(refused.status, 0);
    assert.equal(refused.output, "");
  }
});

test("a dispatch of a measurement is not refused by the guard that keeps the merge of its stamp from running it again", () => {
  for (const name of MEASUREMENTS.filter((measurement) => workflow(measurement).jobs!.reading!.if !== undefined)) {
    const guard = workflow(name).jobs!.reading!.if!;
    assert.match(guard, /github\.event_name == 'workflow_dispatch'/, name);
    assert.match(guard, /github\.ref_name != github\.event\.repository\.default_branch/, name);
  }
});

test("the macOS load sweep, the macOS Tab-stop reading round four's readings and the production exam's are not started by a stamp pushed to the branch of a draft pull request, and a dispatch still is", () => {
  for (const name of ["load-sweep-macos.yml", "tab-stops-macos.yml", "agreement-round-4.yml", "production-exam.yml"]) {
    const load = workflow(name);
    const ask = stepsOf(load.jobs!.draft!)[0]!;
    assert.match(ask.run!, /gh api "repos\/\$\{REPOSITORY\}\/pulls\?state=open&head=\$\{OWNER\}:\$\{BRANCH\}" --jq 'any\(\.\[\]; \.draft\)'/, "it asks for the branch's own pull requests");
    assert.match(ask.run!, /^set -eu$/m, "and a failed question fails the job, so the matrix does not run");
    assert.equal(load.jobs!.draft!["runs-on"], "ubuntu-latest", "the question is not asked on a macOS runner");
    assert.deepEqual([load.jobs!.reading!.needs].flat(), ["draft"]);
    const guard = load.jobs!.reading!.if!;
    assert.match(guard, /github\.event_name == 'workflow_dispatch' \|\| \(.*needs\.draft\.outputs\.draft != 'true'\)/, "a dispatch is not refused, a draft's branch is");
  }
});

// ---- 6: the gate passes when the heavy jobs are not run

/** What reach.py prints for `event` over the `changed` files. */
function reached(event: string, changed: string[]): string {
  const ran = spawnSync("python3", [join(REPOSITORY, "middleware", "ci-plan", "reach.py"), event], { encoding: "utf8", input: changed.map((path) => `${path}\n`).join("") });
  assert.equal(ran.status, 0, ran.stderr);
  return ran.stdout.trim();
}

const byName = (a: string, b: string) => a.localeCompare(b);

/** The jobs of ci.yml that `changes` can ask to be skipped, with the `if` each has and what it needs. */
const UNLESS_DOCUMENTS = "needs.changes.outputs.documents-only != 'true'";
const NARROWED: Record<string, Narrowed> = {
  middleware: { if: UNLESS_DOCUMENTS, needs: ["changes"] },
  python: { if: UNLESS_DOCUMENTS, needs: ["changes"] },
  "runtime-nvda": { if: UNLESS_DOCUMENTS, needs: ["changes"] },
  "two-ways": { if: UNLESS_DOCUMENTS, needs: ["changes"] },
  "runtime-browser": { if: "needs.changes.outputs.browser == 'true'", needs: ["changes", "middleware"] },
  "sample-suite": { if: "needs.changes.outputs.sample-suite-parts != '[]'", needs: ["changes", "middleware"] },
};

test("gate needs every job of ci.yml: it has no path filter, no job but what `changes` can skip has a condition, and no job of it is another workflow", () => {
  const ci = workflow("ci.yml");
  for (const trigger of Object.values(ci.on ?? {})) assert.equal(trigger?.paths, undefined);
  const needs = [ciJob("gate").needs ?? []].flat();
  assert.deepEqual([...needs, "gate"].toSorted(byName), jobsOf("ci.yml").map(([name]) => name).toSorted(byName));
  assert.deepEqual(needs.filter((need) => !isEnder(need) && need !== "keep-lists" && ciJob(need).if !== NARROWED[need]?.if), []);
  assert.deepEqual(jobsOf("ci.yml").map(([, job]) => job).filter((job) => job.uses !== undefined), []);
});

test("A11-1263: every job waits for what changes says, and the browser jobs for the quick checks too", () => {
  const waits = jobsOf("ci.yml").map(([name, job]) => [name, [job.needs ?? []].flat()] as const).filter(([name, needs]) => name !== "gate" && name !== "keep-lists" && !isEnder(name) && needs.length > 0);
  assert.deepEqual(waits, Object.entries(NARROWED).map(([name, job]) => [name, job.needs]));
});

const asks = (): Step => stepsOf(ciJob("changes")).find((step) => step.id === "reach") ?? assert.fail("changes asks nothing");

const askScript = (): string => asks().run ?? assert.fail("the asking step runs nothing");

/** What `changes`, running the script `run`, prints for the `event` of a merge-queue entry or a pull request, over a repository whose `main` is behind the commits of `queued`, each a file changed. */
function askedOverQueue(queued: string[], event = "merge_group", run = askScript()): string {
  return withDirectory((directory) => {
    const git = (...arguments_: string[]): void => {
      const done = spawnSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", ...arguments_], { cwd: directory, encoding: "utf8" });
      assert.equal(done.status, 0, done.stderr);
    };
    put(directory, "middleware/ci-plan/reach.py", readFileSync(join(REPOSITORY, "middleware", "ci-plan", "reach.py"), "utf8"));
    git("init", "-q");
    git("add", ".");
    git("commit", "-qm", "main");
    git("update-ref", "refs/remotes/origin/main", "HEAD");
    const commit = (path: string): void => {
      put(directory, path, "changed\n");
      git("add", ".");
      git("commit", "-qm", path);
    };
    for (const path of queued) commit(path);
    const done = spawnSync("bash", ["-e", "-c", run], { cwd: directory, encoding: "utf8", env: { PATH: process.env.PATH, GITHUB_EVENT_NAME: event, GITHUB_OUTPUT: join(directory, "output") } });
    assert.equal(done.status, 0, done.stderr);
    return done.stdout;
  });
}

test("A11-1263: documents queued behind code run everything, as the group holds the code, and documents alone run nothing", () => {
  const document = ".acceptance/a.md";
  assert.match(askedOverQueue([document]), /^documents-only=true$/m);
  const behindCode = askedOverQueue(["pins.env", document]);
  assert.match(behindCode, /^documents-only=false$/m);
  assert.match(behindCode, /^browser=true$/m);
  assert.match(askedOverQueue(["pins.env", document], "pull_request"), /^documents-only=true$/m);
});

test("A11-1263: where the changed files cannot be read, everything runs", () => {
  const unreadable = askScript().replace("origin/main...HEAD", "no-such-ref...HEAD");
  const printed = askedOverQueue([".acceptance/a.md"], "merge_group", unreadable);
  assert.match(printed, /^documents-only=false$/m);
  assert.match(printed, /^browser=true$/m);
});

test("A11-1263: changes is the one job that reads the changed files, with the whole history, and passes on all it prints", () => {
  const asking = jobsOf("ci.yml").filter(([, job]) => stepsOf(job).some((step) => step.run?.includes("ci-plan/reach.py")));
  assert.deepEqual(asking.map(([name]) => name), ["changes"]);
  assert.equal(stepsOf(ciJob("changes"))[0]?.with?.["fetch-depth"], 0);
  const names = Array.from(askedOverQueue([]).matchAll(/^([\w-]+)=/gm), (match) => match[1] ?? "");
  assert.deepEqual(Object.keys((ciJob("changes") as unknown as WithOutputs).outputs), names);
});

/** How many jobs an ordinary change to Foresay's runtime starts: `changes`, which the Decision on documents asks for, the others that always run, `keep-lists`, which is not a step of `gate` because `gate` may cancel the run and so checks out nothing (HEY-680), and one for each shard of the browser tests. An `end-<job>` starts only after a failure. A new check replaces one, or argues here for its place. `two-ways` argues this (A11-1208): it runs the sample suite's fixtures in three projects made from packed packages, which in `runtime-nvda` would pass that job's limit. */
const JOBS_OF_A_RUNTIME_CHANGE = 10;

test("A11-1263: the job that runs the emulator's gate tests has the whole history, as one of them reads a frozen commit and skips where the clone has none", () => {
  const runs = jobsOf("ci.yml").filter(([, job]) => stepsOf(job).some((step) => step.run?.includes("-s q3/gate")));
  assert.deepEqual(runs.map(([name, job]) => [name, stepsOf(job)[0]?.with?.["fetch-depth"]]), [["middleware", 0]]);
});

test("A11-1263: a pull request starts no more jobs than its place allows", () => {
  const changed = reached("pull_request", ["middleware/runtime/predictor/predictor.py"]);
  assert.match(changed, /^sample-suite-parts=\[\]$/m, "the sample suite is not reached");
  const started = jobsOf("ci.yml").filter(([name]) => name !== "sample-suite" && !isEnder(name))
    .reduce((count, [name, job]) => count + (name === "python" ? 1 : (job.strategy?.matrix as unknown as WithShard | undefined)?.shard.length ?? 1), 0);
  assert.equal(started, JOBS_OF_A_RUNTIME_CHANGE);
});

const IN_THE_QUEUE_TEN = "${{ github.event_name == 'merge_group' && 10 || 30 }}";

/** The steps of ci.yml's job `name` that run its tests. */
const testStepsOf = (name: string): Step[] => stepsOf(ciJob(name)).filter((step) => /side_by_side\.py|test:sample-suite|unittest/.test(step.run ?? ""));

test("A11-1263: a merge-queue entry has 10 minutes for python and each part of sample-suite, and deals python over two shards, where a pull request has one job", () => {
  for (const name of ["python", "sample-suite"]) {
    assert.equal(ciJob(name)["timeout-minutes"], 30, name);
    assert.deepEqual(testStepsOf(name).map((step) => (step as Step & WithTimeout)["timeout-minutes"]), testStepsOf(name).map(() => IN_THE_QUEUE_TEN), name);
  }
  const python = ciJob("python");
  assert.equal((python.strategy?.matrix as unknown as Expressed | undefined)?.shard, "${{ fromJSON(github.event_name == 'merge_group' && '[1, 2]' || '[1]') }}");
  assert.equal(stepsOf(python).at(-1)?.run, "python3 middleware/agreement/side_by_side.py --shard ${{ matrix.shard }}/${{ strategy.job-total }}");
});

test("A11-1263: the two memory tests of about 5 minutes run in parts of their own, and the suite's tests on 3 workers", () => {
  const steps = stepsOf(ciJob("sample-suite"));
  const partOf = (text: string) => steps.find((step) => step.run?.includes(text))?.if;
  assert.equal(partOf("test_a11_1057_two_copies.py"), "matrix.part == 'memory-limit'");
  assert.equal(partOf("test_a11_1181_tab_ended.py"), "matrix.part == 'readings-and-keys'");
  assert.equal(steps.find((step) => step.run === "pnpm run test:sample-suite")?.env?.WORKERS, "3");
});

/** The names of the sample suite's projects, as `base.config.ts` gives them to Playwright. */
function sampleSuiteProjects(): string[] {
  const config = join(REPOSITORY, "middleware", "sample-suite", "base.config.ts");
  const print = `import(${JSON.stringify(config)}).then(({ config }) => console.log(JSON.stringify(config.projects.map(({ name }) => name))))`;
  const run = spawnSync(process.execPath, ["-e", print], { encoding: "utf8", env: { ...process.env, SAMPLE_SUITE_PORT: "1" } });
  assert.equal(run.status, 0, run.stderr);
  return JSON.parse(run.stdout) as string[];
}

test("the sample suite is held by the gate: its job runs its tests, and its types and lint are in the middleware job's config (A11-775)", () => {
  const ci = workflow("ci.yml");
  const runs = stepsOf(ci.jobs!["sample-suite"]!).map((step) => step.run);
  assert.ok(runs.includes("pnpm run test:sample-suite"));
  assert.ok([ci.jobs!.gate!.needs].flat().includes("sample-suite"));
  assert.equal(gateEnvironment().SAMPLE_SUITE, "${{ needs['sample-suite'].result }}");
  const scripts = (JSON.parse(readFileSync(join(REPOSITORY, "middleware", "package.json"), "utf8")) as WithScripts).scripts;
  // Every project of the suite runs here or is named below as one a runner cannot run: `fixtures` ran in no job of the gate, and then `contexts`, `misses`, `site-isolation` and `fields` in none (A11-921).
  const command = scripts["test:sample-suite"]!;
  const run = [...command.matchAll(/--project[= ](\S+)/g)].map((match) => match[1]!);
  const byHand = [
    "corpus", "banner-setup", "banner", "structure", "large",   // walks of live sites
    "paced",   // its walks are of live sites too
    "heavy",   // takes minutes
  ];
  assert.deepEqual([...run, ...byHand].sort(), sampleSuiteProjects().sort());
  assert.match(command, /--config[= ]playwright\.plain\.config\.ts(\s|$)/);
  const tsconfig = JSON.parse(readFileSync(join(REPOSITORY, "middleware", "tsconfig.json"), "utf8")) as Tsconfig;
  assert.ok(tsconfig.include.includes("sample-suite/**/*.ts"));
  const eslint = readFileSync(join(REPOSITORY, "middleware", "eslint.config.ts"), "utf8");
  const ignores = /ignores:\s*(\[[^\]]*\])/.exec(eslint);
  assert.ok(ignores, "the config has an ignores list");
  assert.deepEqual((JSON.parse(ignores[1]!) as string[]).filter((entry) => entry.includes("sample-suite")), []);
});

test("no spec of the fixtures project holds a page's clock: the demo runs that project with Foresay attached, and only an agreement run serves the clock (A11-1235)", () => {
  const fixtures = join(REPOSITORY, "middleware", "sample-suite", "tests", "fixtures");
  const holding = readdirSync(fixtures).filter((file) => file.endsWith(".ts") && /from "\.\.\/corpus\/clock\/page-clock\.ts"/.test(readFileSync(join(fixtures, file), "utf8")));
  assert.deepEqual(holding, []);
});

test("in CI the sample suite's log names each test it runs: Playwright adds only dots to reporters that print nothing (A11-921)", () => {
  const config = join(REPOSITORY, "middleware", "sample-suite", "base.config.ts");
  const print = `import(${JSON.stringify(config)}).then(({ config }) => console.log(JSON.stringify(config.reporter.map(([name]) => name))))`;
  const reportersWith = (CI: string): string[] => {
    const run = spawnSync(process.execPath, ["-e", print], { encoding: "utf8", env: { ...process.env, CI, SAMPLE_SUITE_PORT: "1" } });
    assert.equal(run.status, 0, run.stderr);
    return JSON.parse(run.stdout) as string[];
  };
  assert.deepEqual(reportersWith("true"), ["list", "html", "json"]);
  assert.deepEqual(reportersWith(""), ["html", "json"]);
});

test("A11-1202: the gate holds the benchmark's counts, which compares the change with its base by counts alone, never by a time", () => {
  const jobs = new Map(jobsOf("ci.yml"));
  const commandsOf = (name: string): string[] => stepsOf(jobs.get(name) ?? assert.fail(`ci.yml has no job ${name}`)).map((step) => step.run ?? "");
  const commands = commandsOf("runtime-nvda");
  const compared = commands.find((command) => command.includes("middleware/benchmark/compare.py")) ?? assert.fail("runtime-nvda compares nothing");
  assert.match(compared, /compare\.py HEAD\^1 --counts-only /);
  assert.ok(commands.some((command) => /unittest discover .*middleware\/benchmark/.test(command) && command.includes("skipped")), "the benchmark's tests do not run, or a skip passes");
  assert.equal(gateEnvironment()["RUNTIME_NVDA"], "${{ needs['runtime-nvda'].result }}");
});

test("A11-1202: the whole benchmark is started by hand only, keeps its result, and takes what was typed as variables and not as script", () => {
  const benchmark = workflow("benchmark.yml");
  assert.deepEqual(Object.keys(benchmark.on ?? {}), ["workflow_dispatch"]);
  const steps = stepsOf(new Map(jobsOf("benchmark.yml")).get("full") ?? assert.fail("benchmark.yml has no job full"));
  const compared = steps.find((step) => step.run?.includes("middleware/benchmark/compare.py"))?.run ?? assert.fail("benchmark.yml compares nothing");
  assert.match(compared, /compare\.py "\$BASE" .* --full /);
  assert.ok(steps.every((step) => !step.run?.includes("inputs.")), "an input is written into a script");
  assert.ok(steps.some((step) => step.uses?.startsWith("actions/upload-artifact@")), "the result is not kept");
});

/** The job of ci.yml whose id is `name`. */
const ciJob = (name: string): Job => workflow("ci.yml").jobs?.[name] ?? assert.fail(`ci.yml has no job ${name}`);

/** The gate's step over the results of the jobs it needs, and what it reads of them. */
const gateStep = (): Step => stepsOf(ciJob("gate")).find((step) => step.run !== undefined) ?? assert.fail("the gate reads no result");
const gateEnvironment = (): Record<string, string> => gateStep().env ?? assert.fail("the gate's first step reads nothing");

/** The gate's first step, run as Actions runs it over jobs that all succeeded on a pull request whose change reaches every job, but for what `over` says. */
function gateOver(over: Record<string, string> = {}): number | null {
  const succeeded = Object.fromEntries(["MIDDLEWARE", "PYTHON", "RUNTIME_NVDA", "TWO_WAYS", "RUNTIME_BROWSER", "SAMPLE_SUITE", "KEEP_LISTS"].map((job) => [job, "success"]));
  const environment = { PATH: process.env.PATH, ...succeeded, EVENT_NAME: "pull_request", DOCUMENTS_ONLY: "false", BROWSER_ASKED: "true", CHANGES: "success", SAMPLE_SUITE_PARTS: '["suite"]', ...over };
  return spawnSync("bash", ["-e", "-c", gateStep().run!], { env: environment }).status;
}

test("gate accepts success only, so a heavy job added to its needs later that a path filter skips would fail it", () => {
  const ci = workflow("ci.yml");
  const needs = [ciJob("gate").needs ?? []].flat();
  const read = Object.values(gateEnvironment()).flatMap((value) => [.../needs(?:\.|\[')([\w-]+)(?:'\])?\.result/g[Symbol.matchAll](value)].map((match) => match[1] ?? ""));
  assert.deepEqual(read.toSorted(byName), needs.filter((need) => !isEnder(need)).toSorted(byName), "the gate reads the result of every job it needs, and of no other");
  assert.equal(gateOver(), 0);
  for (const job of ["CHANGES", "MIDDLEWARE", "PYTHON", "RUNTIME_NVDA", "TWO_WAYS", "RUNTIME_BROWSER", "SAMPLE_SUITE", "KEEP_LISTS"]) for (const result of ["failure", "cancelled", "skipped"]) assert.equal(gateOver({ [job]: result }), 1, `${job} ${result}`);
  assert.ok(ci.on?.pull_request?.types?.includes("ready_for_review"), "a draft marked ready runs the sample suite");
  assert.equal(ciJob("gate").if, "${{ always() && (!cancelled() || (github.actor != 'dependabot[bot]' && github.event.pull_request.head.repo.fork != true)) }}");
});

/** The browser jobs, each with the environment that tells the gate `changes` left it out, for a draft or a change that does not reach it. */
const SKIPPABLE: [string, Record<string, string>][] = [["RUNTIME_BROWSER", { BROWSER_ASKED: "false" }], ["SAMPLE_SUITE", { SAMPLE_SUITE_PARTS: "[]" }]];

/** For a browser job that was left out: its skip on a pull request, its failure, and its skip in the merge queue. */
const SKIP_CASES = SKIPPABLE.map(([job, unreached]) => [
  { [job]: "skipped", ...unreached },
  { [job]: "failure", ...unreached },
  { [job]: "skipped", ...unreached, EVENT_NAME: "merge_group" },
] as Record<string, string>[]);

const HEAVY = ["MIDDLEWARE", "PYTHON", "RUNTIME_NVDA", "TWO_WAYS", "RUNTIME_BROWSER", "SAMPLE_SUITE"];
/** Every heavy job skipped, as `changes` asks for documents alone. */
const ALL_SKIPPED = { ...Object.fromEntries(HEAVY.map((job) => [job, "skipped"])), DOCUMENTS_ONLY: "true", BROWSER_ASKED: "false", SAMPLE_SUITE_PARTS: "[]" };

test("A11-1263: the gate accepts a skipped browser job on a pull request that changes left it out of, and never in the merge queue", () => {
  assert.deepEqual(SKIP_CASES.map((cases) => cases.map((over) => gateOver(over))), [[0, 1, 1], [0, 1, 1]]);
  const others = ["MIDDLEWARE", "PYTHON", "RUNTIME_NVDA", "TWO_WAYS"];
  assert.deepEqual(others.map((job) => gateOver({ [job]: "skipped", BROWSER_ASKED: "false" })), [1, 1, 1, 1]);
});

test("A11-1263: the gate accepts every heavy job skipped for documents alone, in both events, and no skip that changes did not ask for", () => {
  const verdicts = (event: string, over: Record<string, string>): number | null => gateOver({ ...ALL_SKIPPED, EVENT_NAME: event, ...over });
  const holds = (event: string): void => {
    assert.equal(verdicts(event, {}), 0, event);
    for (const result of ["failure", "cancelled", "skipped"]) assert.equal(verdicts(event, { CHANGES: result }), 1, `changes ${result}`);
    for (const job of HEAVY) assert.equal(verdicts(event, { [job]: "failure" }), 1, job);
  };
  for (const event of ["pull_request", "merge_group"]) holds(event);
  assert.equal(gateOver({ ...ALL_SKIPPED, DOCUMENTS_ONLY: "" }), 1);
});

test("A11-1207: the gate holds core-only, which installs the packed package with no Playwright and lets no failure pass", () => {
  const job = ciJob("runtime-nvda");
  const steps = stepsOf(job);
  const runs = steps.map((step) => step.run ?? "");
  assert.ok(runs.includes(`middleware/bundle/build.sh linux-x64 "$RUNNER_TEMP/lean"`), "the lean bundle is not built");
  assert.ok(runs.includes(`middleware/core-check/core-check.sh "$RUNNER_TEMP/lean" "$RUNNER_TEMP/core-check.log"`), "the check is not run");
  assert.ok(runs.every((run) => !run.includes("playwright install")), "a Playwright browser is installed, which discovery must do without");
  for (const part of [job, ...steps]) assert.equal(part["continue-on-error"], undefined);
  assert.equal(gateEnvironment()["RUNTIME_NVDA"], "${{ needs['runtime-nvda'].result }}");
});

test("A11-1207: the gate fails on a core-only that did not succeed, and accepts its skip for documents alone only", () => {
  assert.equal(gateOver({ RUNTIME_NVDA: "failure" }), 1);
  assert.equal(gateOver({ RUNTIME_NVDA: "skipped" }), 1);
  const check = stepsOf(ciJob("runtime-nvda")).find((step) => step.run?.startsWith("middleware/core-check/")) ?? assert.fail("no step runs the check");
  assert.equal(check.if, "${{ !cancelled() && needs.changes.outputs.core == 'true' && !github.event.pull_request.draft }}", "the step is skipped on a draft and where the change does not reach it, and nowhere else");
});

test("A11-1208: the gate holds two-ways, which builds this change's lean bundle and runs old and new ways of use from packed packages, and lets no failure pass", () => {
  const job = ciJob("two-ways");
  const runs = stepsOf(job).map((step) => step.run ?? "");
  assert.ok(runs.includes(`middleware/bundle/build.sh linux-x64 "$RUNNER_TEMP/lean"`), "the lean bundle is not built");
  assert.equal(runs.at(-1), `middleware/core-check/two-ways-check.sh "$RUNNER_TEMP/lean" "$RUNNER_TEMP/two-ways.log"`);
  for (const part of [job, ...stepsOf(job)]) assert.equal(part["continue-on-error"], undefined);
  assert.deepEqual([...new Set(stepsOf(job).map((step) => step.if))], ["env.ASKED == 'true'"], "a step is skipped where the change does not reach it, and nowhere else");
  assert.equal(job.env?.ASKED, `\${{ (needs.changes.outputs.core == 'true' || contains(needs.changes.outputs.sample-suite-parts, '"suite"')) && !github.event.pull_request.draft }}`, "it runs for the packed packages and for the sample suite it runs");
  assert.equal(gateEnvironment()["TWO_WAYS"], "${{ needs['two-ways'].result }}");
});

/** The step of `runtime-nvda` that runs the suite, and its script run as Actions runs it (`bash -e`) over a directory of stand-in test modules. */
const runtimeSuiteStep = (): Step => stepsOf(workflow("ci.yml").jobs!["runtime-nvda"]!).find((s) => /suite\.py/.test(s.run ?? "")) ?? assert.fail("runtime-nvda runs no runtime suite");

function runRuntimeSuiteStep(modules: Record<string, string>): number | null {
  return withDirectory((directory) => {
    for (const [name, body] of Object.entries(modules)) put(directory, `middleware/runtime/${name}`, `import unittest\nclass T(unittest.TestCase):\n    def test_it(self):\n        ${body}\n`);
    mkdirSync(join(directory, "middleware", "runtime-suite"), { recursive: true });
    copyFileSync(join(REPOSITORY, "middleware", "runtime-suite", "suite.py"), join(directory, "middleware", "runtime-suite", "suite.py"));
    return spawnSync("bash", ["-e", "-c", runtimeSuiteStep().run!], { cwd: directory, encoding: "utf8", env: { PATH: process.env.PATH, TMPDIR: directory } }).status;
  });
}

test("A11-851: the gate holds the runtime suite with NVDA's source: runtime-nvda builds the full layout, runs middleware/runtime against it, and gate accepts only its success", () => {
  const ci = workflow("ci.yml");
  const builds = stepsOf(ci.jobs!["runtime-nvda"]!).map((s) => s.run ?? "");
  assert.ok(builds.some((run) => /bundle\/build\.sh linux-x64 .*--full-dir "\$RUNNER_TEMP\/full" --layout-only/.test(run)), "the layout is not built");
  assert.equal(runtimeSuiteStep().env?.EMU_DOWNLOADS, "${{ runner.temp }}/full");
  assert.equal(runtimeSuiteStep().run, "python3 middleware/runtime-suite/suite.py nvda");
  assert.equal(gateEnvironment()["RUNTIME_NVDA"], "${{ needs['runtime-nvda'].result }}");
  assert.match(gateStep().run ?? "", /for job in [^\n]*"runtime-nvda \$RUNTIME_NVDA"[^\n]*; do/);
});

test("A11-851, A11-1184: runtime-nvda passes when every module passes, and fails on a failed module and on a skip in a module that needs no browser", () => {
  const passes = { "test_a.py": "pass", "test_b.py": "pass" };
  assert.equal(runRuntimeSuiteStep(passes), 0);
  assert.equal(runRuntimeSuiteStep({ ...passes, "test_a.py": "self.fail()" }), 1);
  assert.equal(runRuntimeSuiteStep({ ...passes, "test_a.py": `self.skipTest("needs the emulator's virtualenv and NVDA's source (setup.sh)")` }), 1);
  assert.equal(runRuntimeSuiteStep({ ...passes, "test_a.py": `self.skipTest("playwright is not installed")` }), 1);
  assert.equal(runRuntimeSuiteStep({ ...passes, "test_a.py": `self.skipTest("playwright is not installed")  # @playwright/test` }), 0);
});

test("A11-851: nothing in runtime-nvda lets a failed or skipped suite pass for success: a step has no condition but what the change reaches, and neither the job nor a step continues on an error", () => {
  const job = workflow("ci.yml").jobs!["runtime-nvda"]!;
  for (const part of [job, ...stepsOf(job)]) assert.equal(part["continue-on-error"], undefined);
  const suites = stepsOf(job).filter((suite) => /suite\.py|unittest/.test(suite.run ?? ""));
  for (const step of suites) assert.match(step.if ?? "", /^\$\{\{ !cancelled\(\) && needs\.changes\.outputs\.(?:runtime|benchmark) == 'true'(?: && !github\.event\.pull_request\.draft)? \}\}$/, step.run);
});

test("A11-1184: runtime-browser has a browser and NVDA's source, runs every shard of the modules that need both, and lets no failure pass", () => {
  const job = workflow("ci.yml").jobs!["runtime-browser"]!;
  const steps = stepsOf(job);
  const runs = steps.map((step) => step.run ?? "");
  assert.ok(runs.includes("pnpm exec playwright install --with-deps chromium"), "no browser is installed");
  assert.ok(runs.some((run) => /bundle\/build\.sh linux-x64 .*--full-dir "\$RUNNER_TEMP\/full" --layout-only/.test(run)), "the layout is not built");
  const suite = steps.find((step) => /suite\.py/.test(step.run ?? "")) ?? assert.fail("runtime-browser runs no runtime suite");
  assert.equal(suite.run, "python3 middleware/runtime-suite/suite.py browser ${{ matrix.shard }}/${{ strategy.job-total }}");
  assert.equal(suite.env?.EMU_DOWNLOADS, "${{ runner.temp }}/full");
  assert.deepEqual((job.strategy!.matrix as unknown as WithShard).shard, [1, 2, 3]);
  for (const part of [job, ...steps]) assert.equal(part["continue-on-error"], undefined);
  for (const step of steps) assert.equal(step.if, undefined);
});

/** The step of `runtime-nvda` that runs the agreement measure's tests, and its script run over a directory of stand-in modules. */
const agreementSuiteStep = (): Step => stepsOf(workflow("ci.yml").jobs!["runtime-nvda"]!).find((s) => s["working-directory"] === "middleware/agreement") ?? assert.fail("runtime-nvda runs nothing in middleware/agreement");

function runAgreementSuiteStep(modules: Record<string, string>): number | null {
  const directory = mkdtempSync(join(tmpdir(), "ae-agreement-"));
  try {
    writeFileSync(join(directory, "paths.py"), "DOWNLOADS = None\n");
    for (const [name, body] of Object.entries(modules)) writeFileSync(join(directory, name), `from paths import DOWNLOADS\nimport unittest\nclass T(unittest.TestCase):\n    def test_a_row_is_skipped(self):\n        ${body}\n`);
    return spawnSync("bash", ["-e", "-c", agreementSuiteStep().run!], { cwd: directory, encoding: "utf8", env: { PATH: process.env.PATH, TMPDIR: directory } }).status;
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
}

test("A11-909: runtime-nvda runs the agreement measure's tests with NVDA's source, and a failed or a skipped one fails it", () => {
  assert.equal(agreementSuiteStep().env?.EMU_DOWNLOADS, "${{ runner.temp }}/full");
  const passes = { "test_a.py": "pass", "test_b.py": "pass" };
  assert.equal(runAgreementSuiteStep(passes), 0);
  assert.equal(runAgreementSuiteStep({ ...passes, "test_b.py": "self.fail()" }), 1);
  assert.equal(runAgreementSuiteStep({ ...passes, "test_b.py": `self.skipTest("needs NVDA source")` }), 1);
});

test("A11-909: every agreement module with a test that needs NVDA's source is one runtime-nvda runs", () => {
  const pattern = /grep -l '([^']+)' test_\*\.py/.exec(agreementSuiteStep().run!)?.[1] ?? assert.fail("the step picks no modules");
  const agreement = join(REPOSITORY, "middleware", "agreement");
  const sources = readdirSync(agreement).filter((file) => /^test_.*\.py$/.test(file)).map((file) => ({ file, text: readFileSync(join(agreement, file), "utf8") }));
  const needing = sources.filter(({ text }) => /skipUnless\(HAVE, ["']needs NVDA/.test(text));
  assert.ok(needing.length > 0, "no skip for want of NVDA is found");
  assert.deepEqual(needing.filter(({ text }) => !new RegExp(pattern, "m").test(text)).map(({ file }) => file), []);
});

// ---- 7: auto-arm.yml arms through main's copy, and no workflow rides pull_request_target (A11-536)
//
// Since 2026-12-04 18:29Z GitHub refuses to start `pull_request_target` on a public repository unless an Actions policy allows it (https://gh.io/securely-using-pull_request_target): every run ends
// `startup_failure` with no job. The chairman left that default on (2026-12-05), so `auto-arm.yml` follows a11ign/agent-org#2162: a pull-request event runs the BRANCH'S copy of the file and so reaches only
// `relay`, which mints nothing and dispatches `main`'s copy; the jobs that mint run on `push` and `workflow_dispatch` on `main`, and the Octo STS policy admits only those.

const POLICY_FILE = join(REPOSITORY, ".github", "chainguard", "auto-arm.sts.yaml");
const policy = parse(readFileSync(POLICY_FILE, "utf8")) as Policy;
/** The name before the rename (A11-1229). GitHub puts the current name in both claims, so a claim with this one is not this repository's. */
const EARLIER_NAME = "announcement-emulator";
const subOf = (name: string): string => `repo:a11ign@320310787/${name}@1423581964`;
const armWorkflowOf = (name: string): string => `a11ign/${name}/.github/workflows/auto-arm.yml`;
/** Octo STS matches every pattern against the WHOLE claim (v0.11.2): a policy mints only when the subject and every claim it names match. */
const fullMatch = (pattern: string, value: string): boolean => new RegExp(`^(?:${pattern})$`).test(value);
const mintsFor = (candidate: Policy, claims: Claims): boolean =>
  fullMatch(candidate.subject_pattern, claims.sub) && Object.entries(candidate.claim_pattern).every(([claim, pattern]) => fullMatch(pattern, claims[claim as keyof Claims] ?? ""));
const mints = (claims: Claims): boolean => mintsFor(policy, claims);

const SELF = "a11ign/foresay";
const pullRequestEvent = (over: PullRequestEventOver = {}) => ({
  event_name: "pull_request",
  repository: SELF,
  event: {
    action: over.action ?? "opened",
    pull_request: { draft: over.draft ?? false, base: { ref: "main" }, head: { repo: { full_name: over.head ?? SELF } }, number: 56 },
    ...(over.labelName !== undefined && { label: { name: over.labelName } }),
    ...(over.baseChanged && { changes: { base: { ref: { from: "agent/x" } } } }),
  },
});
const reviewEvent = (over: ReviewEventOver = {}) => ({
  event_name: "pull_request_review",
  repository: SELF,
  event: {
    action: "submitted",
    review: { state: over.state ?? "approved" },
    pull_request: { draft: over.draft ?? false, base: { ref: over.base ?? "main" }, head: { repo: { full_name: over.head ?? SELF } }, number: 56 },
  },
});
const dispatchEvent = (pr: string | null, ref = "refs/heads/main") => ({ event_name: "workflow_dispatch", repository: SELF, ref, event: { inputs: pr === null ? {} : { pr } } });
const pushEvent = () => ({ event_name: "push", repository: SELF, ref: "refs/heads/main", event: {} });
const armJob = (name: string): Job => workflow(AUTO_ARM).jobs![name] ?? assert.fail(`auto-arm.yml has no job ${name}`);
const armRuns = (name: string, github: Record<string, unknown>): boolean => evaluate(armJob(name).if ?? assert.fail(`${name} has no if:`), github);

/**
 * Evaluates the one shape of Actions expression these `if:`s use: `github.<path>` operands, single-quoted strings, `null`/`false`, `==`, `!=`, `&&`, `||`, parentheses and `startsWith`. A missing path is
 * `null` and `==` coerces as Actions does (null, '' and false are all 0), which is why `github.event.inputs.pr == ''` is true on an event that has no inputs.
 */
function evaluate(expression: string, github: Record<string, unknown>): boolean {
  const operand = String.raw`(?:github(?:\.[A-Za-z_]+)+|'[^']*'|false|null)`;
  const pathOf = (name: string) => name.split(".").slice(1).reduce<unknown>((value, key) => (value as Record<string, unknown> | null | undefined)?.[key], github) ?? null;
  const js = expression
    .replaceAll(/\s+/g, " ")
    .replace(new RegExp(`(${operand}) (==|!=) (${operand})`, "g"), (_whole, left: string, op: string, right: string) => `${op === "!=" ? "!" : ""}eq(${left}, ${right})`)
    .replaceAll(/github(?:\.[A-Za-z_]+)+/g, (name) => `path(${JSON.stringify(name)})`);
  const coerce = (value: unknown) => (typeof value === "string" ? (value === "" ? 0 : Number(value)) : (value === null ? 0 : Number(value)));
  const eq = (a: unknown, b: unknown) => (typeof a === "string" && typeof b === "string" ? a.toLowerCase() === b.toLowerCase() : coerce(a) === coerce(b));
  const startsWith = (value: unknown, prefix: string) => typeof value === "string" && value.toLowerCase().startsWith(prefix.toLowerCase());
  return Boolean(new Function("path", "eq", "startsWith", `return (${js});`)(pathOf, eq, startsWith));
}
const MINTING_JOBS = ["arm", "arm-approved"];

test("A11-536 POSITIVE CONTROL for the expression evaluator: it says yes and no, and reads Actions' null coercion", () => {
  assert.equal(evaluate("github.event_name == 'push' || github.event.inputs.pr == ''", pushEvent()), true);
  assert.equal(evaluate("github.event_name == 'x' && github.event.inputs.pr == ''", pushEvent()), false);
  assert.equal(evaluate("github.event.inputs.pr == ''", pullRequestEvent()), true, "an absent input is null, which equals ''");
  assert.equal(evaluate("github.event.changes.base != null", pullRequestEvent()), false);
  assert.equal(evaluate("github.event.changes.base != null", pullRequestEvent({ baseChanged: true })), true);
  assert.equal(evaluate("startsWith(github.event.label.name, 'hold:')", pullRequestEvent({ labelName: "hold:ceo" })), true);
  assert.equal(evaluate("startsWith(github.event.label.name, 'hold:')", pullRequestEvent({ labelName: "bug" })), false);
});

test("A11-536: auto-arm.yml no longer triggers on pull_request_target; its pull_request trigger is for relay and carries the base filter, and push and dispatch stay", () => {
  const on = workflow(AUTO_ARM).on ?? {};
  assert.ok(!("pull_request_target" in on), "GitHub never starts pull_request_target on a public repository");
  assert.deepEqual(on.pull_request?.branches, ["main"]);
  assert.deepEqual(on.pull_request?.types, ["opened", "ready_for_review", "reopened", "synchronize", "edited", "unlabeled"]);
  assert.deepEqual(on.pull_request_review?.types, ["submitted"]);
  assert.ok("push" in on && "workflow_dispatch" in on, "push (the sweep) and workflow_dispatch (arm-approved, and the sweep's manual kick) stay");
});

test("A11-536: the minting jobs never run on a pull-request event or a review, which run the branch's copy of the file", () => {
  const branchsCopy = [pullRequestEvent(), pullRequestEvent({ action: "synchronize" }), pullRequestEvent({ draft: true }), reviewEvent(), reviewEvent({ state: "commented" })];
  for (const name of MINTING_JOBS) {
    for (const event of branchsCopy) assert.equal(armRuns(name, event), false, `${name} must not run on ${event.event_name}: that is the branch's copy`);
  }
});

test("A11-536: arm (the sweep) runs on a push to main and on a dispatch that names no pull request, and on nothing else", () => {
  assert.equal(armRuns("arm", pushEvent()), true);
  assert.equal(armRuns("arm", dispatchEvent("")), true, "a dispatch with an empty pr input is the manual kick");
  assert.equal(armRuns("arm", dispatchEvent(null)), true, "and so is one with no input at all");
  assert.equal(armRuns("arm", dispatchEvent("56")), false, "a dispatch that names a pull request is arm-approved's");
  assert.equal(armRuns("arm", pullRequestEvent()), false, "the sweep mints, and a pull request's event is the branch's copy");
  assert.equal(armRuns("arm", reviewEvent()), false);
});

test("A11-536: arm-approved runs only as a dispatch on main that names a pull request", () => {
  assert.equal(armRuns("arm-approved", dispatchEvent("56")), true);
  assert.equal(armRuns("arm-approved", dispatchEvent("")), false, "a dispatch that names no pull request is the sweep's");
  assert.equal(armRuns("arm-approved", dispatchEvent("56", "refs/heads/agent/x")), false, "the policy pins main, and the job must say so before it fails a mint");
  assert.equal(armRuns("arm-approved", pushEvent()), false);
});

test("A11-536: relay hands over an approving review and a ready pull request, and does nothing for a draft, a fork, or an edit that is not a base change", () => {
  const yes = [
    ["an approving review", reviewEvent()],
    ["an approving review of a draft", reviewEvent({ draft: true })],
    ["opened", pullRequestEvent()],
    ["ready_for_review", pullRequestEvent({ action: "ready_for_review" })],
    ["reopened", pullRequestEvent({ action: "reopened" })],
    ["synchronize", pullRequestEvent({ action: "synchronize" })],
    ["edited with a base change", pullRequestEvent({ action: "edited", baseChanged: true })],
    ["unlabeled for a hold: label", pullRequestEvent({ action: "unlabeled", labelName: "hold:ceo" })],
  ] as const;
  for (const [label, event] of yes) assert.equal(armRuns("relay", event), true, `relay must run on ${label}`);
  const no = [
    ["a CHANGES_REQUESTED review", reviewEvent({ state: "changes_requested" })],
    ["a COMMENTED review", reviewEvent({ state: "commented" })],
    ["an approving review of a pull request whose base is not main", reviewEvent({ base: "agent/x" })],
    ["an approving review of a fork's head", reviewEvent({ head: "someone/foresay" })],
    ["a draft", pullRequestEvent({ draft: true })],
    ["a fork's pull request", pullRequestEvent({ head: "someone/foresay" })],
    ["edited without a base change (a retitle)", pullRequestEvent({ action: "edited" })],
    ["unlabeled for a label that is not a hold", pullRequestEvent({ action: "unlabeled", labelName: "bug" })],
    ["a push", pushEvent()],
    ["a workflow_dispatch", dispatchEvent("56")],
  ] as const;
  for (const [label, event] of no) assert.equal(armRuns("relay", event), false, `relay must NOT run on ${label}`);
});

test("A11-536: relay holds one concurrency group per pull request, newest wins, and mints nothing", () => {
  const relay = armJob("relay");
  assert.equal(relay.concurrency?.group, "auto-arm-relay-${{ github.event.pull_request.number }}");
  assert.equal(relay.concurrency?.["cancel-in-progress"], true);
  assert.deepEqual(relay.permissions, { actions: "write" }, "relay runs the branch's copy of the file: no id-token, and no write beyond dispatching");
  assert.ok((relay.steps ?? []).every((step) => !step.uses?.startsWith("octo-sts/action@")), "relay must not mint: it runs on the branch's merge ref");
  const handOff = (relay.steps ?? []).map((step) => step.run ?? "").join("\n");
  assert.match(handOff, /gh workflow run auto-arm\.yml .*--ref main/, "the hand-off must name main's copy");
});

test("A11-536: each minting job mints for the auto-arm identity with a pinned action, holds id-token and no other write", () => {
  for (const name of MINTING_JOBS) {
    const job = armJob(name);
    const mint = (job.steps ?? []).find((step) => step.uses?.startsWith("octo-sts/action@")) ?? assert.fail(`${name} must mint with octo-sts/action`);
    assert.equal(mint.with?.identity, "auto-arm", name);
    assert.match(mint.uses!, /^octo-sts\/action@[0-9a-f]{40}$/, `${name}: pin the commit, not the movable tag`);
    const grant = job.permissions ?? assert.fail(`${name} has no permissions`);
    assert.equal(grant["id-token"], "write", name);
    assert.deepEqual(Object.keys(grant).filter((permission) => permission !== "id-token" && grant[permission] !== "read"), [], `${name}: the writes come from the minted token`);
  }
});

function assertMintsMainsCopyOnly(name: string): void {
  for (const event_name of ["push", "workflow_dispatch"]) assert.ok(mints({ ...mainsCopyOf(name), event_name }), `${name}: ${event_name} on main must mint`);
  for (const [label, claims] of refusedClaimsOf(name)) assert.ok(!mints(claims), `${name}: ${label} must NOT mint`);
}

/**
 * The claims that are near `main`'s copy, and that the policy must refuse.
 * @param name the repository's name in those claims
 */
function refusedClaimsOf(name: string): [string, Claims][] {
  const sub = (tail: string) => `${subOf(name)}:${tail}`;
  const workflowRef = armWorkflowOf(name);
  const mainsCopy = mainsCopyOf(name);
  return [
    ["pull_request_target, main's copy (no longer admitted)", { sub: sub("pull_request"), job_workflow_ref: `${workflowRef}@refs/heads/main`, event_name: "pull_request_target" }],
    ["pull_request_target presenting main's ref", { ...mainsCopy, event_name: "pull_request_target" }],
    ["pull_request, the branch's copy", { sub: sub("pull_request"), job_workflow_ref: `${workflowRef}@refs/pull/12/merge`, event_name: "pull_request" }],
    ["pull_request_review, the branch's copy", { sub: sub("pull_request"), job_workflow_ref: `${workflowRef}@refs/pull/12/merge`, event_name: "pull_request_review" }],
    ["a dispatch on another branch", { sub: sub("ref:refs/heads/agent/x"), job_workflow_ref: `${workflowRef}@refs/heads/agent/x`, event_name: "workflow_dispatch" }],
    ["another workflow of this repository", { sub: mainsCopy.sub, job_workflow_ref: `a11ign/${name}/.github/workflows/ci.yml@refs/heads/main`, event_name: "push" }],
    ["main's copy on a schedule", { ...mainsCopy, event_name: "schedule" }],
    ["main's copy on a workflow_run", { ...mainsCopy, event_name: "workflow_run" }],
    ["another repository's id", { ...mainsCopy, sub: "repo:a11ign@320310787/other@1:ref:refs/heads/main", event_name: "push" }],
    ["this name with another repository's id", { ...mainsCopy, sub: `repo:a11ign@320310787/${name}@1:ref:refs/heads/main`, event_name: "push" }],
    ["a third name with this repository's id", { ...mainsCopy, sub: `${subOf(`${name}-two`)}:ref:refs/heads/main`, event_name: "push" }],
    ["the earlier name in the subject", { ...mainsCopy, sub: `${subOf(EARLIER_NAME)}:ref:refs/heads/main` }],
    ["the earlier name's copy of the workflow", { ...mainsCopy, job_workflow_ref: `${armWorkflowOf(EARLIER_NAME)}@refs/heads/main` }],
    ["a third name's copy of the workflow", { ...mainsCopy, job_workflow_ref: `${armWorkflowOf(`${name}-two`)}@refs/heads/main`, event_name: "push" }],
    ["a workflow file whose dot is any character (the dots are escaped)", { ...mainsCopy, job_workflow_ref: `a11ign/${name}/xgithub/workflows/auto-arm.yml@refs/heads/main`, event_name: "push" }],
  ];
}

/**
 * What `main`'s copy of `auto-arm.yml` presents on a push.
 * @param name the name the repository has then
 */
function mainsCopyOf(name: string): Claims {
  return { sub: `${subOf(name)}:ref:refs/heads/main`, job_workflow_ref: `${armWorkflowOf(name)}@refs/heads/main`, event_name: "push" };
}

test("A11-536: the policy admits main's copy on push and workflow_dispatch and refuses pull_request_target, the branch's copy and every other workflow", () => {
  assert.deepEqual(policy.permissions, { pull_requests: "write", contents: "write", workflows: "write" });
  assert.deepEqual(Object.keys(policy.claim_pattern).sort(), ["event_name", "job_workflow_ref"], "a deleted claim is a widened policy");
  assert.equal(policy.claim_pattern.event_name, "push|workflow_dispatch");
  assert.equal(policy.subject_pattern, `${subOf("foresay")}:ref:refs/heads/main`, "the subject is main's own, with no pull_request alternative");
  assertMintsMainsCopyOnly("foresay");
});

test("A11-536 POSITIVE CONTROL for the policy matcher: a policy widened to any subject mints for what the real one refuses", () => {
  const claims = { sub: "repo:evil@1/evil@2:pull_request", job_workflow_ref: `${armWorkflowOf("foresay")}@refs/heads/main`, event_name: "push" };
  assert.ok(mintsFor({ ...policy, subject_pattern: ".*" }, claims), "the matcher must be able to say yes");
  assert.ok(!mints(claims), "and the real policy says no");
});

/**
 * THE GUARD: NO WORKFLOW HERE MAY TRIGGER ON `pull_request_target`, AND A NEW ONE IS RED IN THE PULL REQUEST THAT ADDS IT.
 *
 * What counts is a workflow whose PARSED `on` carries a `pull_request_target` key, in any of the three shapes GitHub accepts (a string, a list or a map): a parse and not a grep, so a comment, a string or an
 * `if:` expression that names the trigger is a mention. NO FILE IS EXEMPT, the generated `dependabot-auto.yml` included: since A11-534 the generator puts it on `workflow_run`.
 */
/** A floor, not a count: an `offenders` list of `[]` over an empty or wrong directory would pass for the wrong reason. */
const MIN_WORKFLOWS = 10;
const TARGET = "pull_request_target";

const declaresTarget = (text: string): boolean => triggersOf(text).includes(TARGET);
/** The trigger names a workflow's `on` declares, whichever of the three forms it is written in. A file that does not parse throws: it is never "no triggers". */
function triggersOf(text: string): string[] {
  const on = (parse(text) as WithOn | null)?.on;
  if (typeof on === "string") return [on];
  if (Array.isArray(on)) return on.map(String);
  if (on !== null && typeof on === "object") return Object.keys(on);
  return [];
}
/** The names of the workflows the guard refuses, from each one's name and text. */
const offendersIn = (files: [name: string, text: string][]): string[] => files.filter(([, text]) => declaresTarget(text)).map(([name]) => name);

test("A11-536 POSITIVE CONTROL: the detector sees the trigger in each of the three forms GitHub accepts, and not in a comment, a string or an expression", () => {
  assert.ok(declaresTarget("on:\n  pull_request_target:\n    types: [opened]\njobs: {}\n"), "the map form");
  assert.ok(declaresTarget("on: [push, pull_request_target]\njobs: {}\n"), "the list form");
  assert.ok(declaresTarget("on: pull_request_target\njobs: {}\n"), "the string form");
  assert.ok(!declaresTarget("# pull_request_target: gone\non:\n  pull_request:\njobs:\n  a:\n    if: github.event_name != 'pull_request_target'\n    steps:\n      - run: echo pull_request_target\n"), "a comment, an `if:` and a string are mentions");
  assert.ok(!declaresTarget("on:\n  workflow_run:\n    workflows: [pull_request_target]\njobs: {}\n"), "a value under another trigger is not a trigger");
});

test("A11-580 POSITIVE CONTROL: the guard names every workflow that declares the trigger, the generated dependabot-auto.yml with its header included", () => {
  const withTrigger = "on:\n  pull_request_target:\njobs: {}\n";
  const generated = `# GENERATED by \`dependabot-config --write\` (@hey-proxie/toolchain). DO NOT EDIT BY HAND\n${withTrigger}`;
  assert.deepEqual(offendersIn([["dependabot-auto.yml", generated], [AUTO_ARM, withTrigger], ["ci.yml", "on: [push]\njobs: {}\n"]]), ["dependabot-auto.yml", AUTO_ARM]);
});

test("A11-580: dependabot-auto.yml follows ci.yml by its name, so a rename of ci.yml cannot silently stop the approval, the withdrawal and the red comment", () => {
  assert.deepEqual(workflow("dependabot-auto.yml").on?.workflow_run?.workflows, [workflow("ci.yml").name]);
});

test("A11-536: no workflow declares pull_request_target, and the guard reads this repository's workflows and not an empty directory", () => {
  assert.ok(names.length >= MIN_WORKFLOWS && names.includes(AUTO_ARM), `expected the repository's workflows, read ${names.join(", ")}`);
  const offenders = offendersIn(names.map((name) => [name, readFileSync(join(WORKFLOWS, name), "utf8")]));
  assert.deepEqual(offenders, [], `GitHub never starts pull_request_target on a public repository, so these never run: ${offenders.join(", ")}. Relay it through \`pull_request\` and a dispatch of main's copy (auto-arm.yml), or use workflow_run of ci (dependabot-auto.yml).`);
});

// ---- 8: a macOS job that got no runner is rerun (A11-837)

const RERUN = "rerun-no-runner.yml";

test("A11-837: rerun-no-runner.yml watches every workflow with a macOS job that can start by itself", () => {
  const watched = names.filter((name) => usesMacos(name) && Object.keys(workflow(name).on ?? {}).some((event) => event !== "workflow_call"));
  assert.ok(watched.includes(SPIKE) && watched.includes(RELEASE) && !watched.includes("release-bundles.yml"), watched.join(", "));
  assert.deepEqual([...(workflow(RERUN).on!.workflow_run!.workflows ?? [])].sort(), watched.map((name) => workflow(name).name!).sort());
});

test("A11-837: the rerun has the permissions it needs and no more, and runs only the default branch's code on a Linux runner", () => {
  assert.deepEqual(Object.keys(workflow(RERUN).on!).sort(), ["schedule", "workflow_run"]);
  assert.deepEqual((workflow(RERUN) as WithPermissions).permissions, {});
  assert.deepEqual(jobsOf(RERUN).map(([name]) => name), ["sweep", "rerun"]);
  const job = jobOf(RERUN, "sweep");
  assert.deepEqual(job.permissions, { actions: "read", checks: "read", contents: "read", "pull-requests": "write" });
  assert.equal(job["runs-on"], "ubuntu-latest");
  const checkout = stepsOf(job).find((step) => step.uses?.startsWith("actions/checkout"))!.with as Record<string, unknown>;
  assert.equal(checkout.ref, "${{ github.event.repository.default_branch }}");
  assert.equal(checkout["persist-credentials"], false);
  const bothJobsSteps = jobsOf(RERUN).flatMap(([, each]) => stepsOf(each));
  for (const step of bothJobsSteps) assert.doesNotMatch(step.run ?? "", /\$\{\{/, "no value of the event is put into a script");
  assert.equal(workflow(RERUN).concurrency!["cancel-in-progress"], false);
});

/** The one step of `rerun`, the job that holds `actions: write`, run over the run ids `runs` with a `gh` that keeps what it is asked and fails on run 2. */
function rerunOf(runs: string) {
  const script = stepsOf(jobOf(RERUN, "rerun"))[0]?.run ?? assert.fail("rerun runs nothing");
  return withDirectory((directory) => {
    const asked = join(directory, "asked");
    writeFileSync(asked, "");
    writeFileSync(join(directory, "gh"), `#!/bin/sh\necho "$4" >> "${asked}"\ncase "$4" in */runs/2/*) exit 1 ;; esac\n`, { mode: 0o755 });
    const ran = spawnSync("bash", ["-e", "-c", script], { encoding: "utf8", env: { PATH: `${directory}:${process.env.PATH}`, REPOSITORY: "o/r", RUNS: runs } });
    return { status: ran.status, asked: readFileSync(asked, "utf8").trim().split("\n") };
  });
}

test("HEY-680: the job that reruns holds actions: write alone, checks out nothing, reruns each run it is given, and fails after trying them all where one cannot be rerun", () => {
  const job = jobOf(RERUN, "rerun");
  assert.deepEqual(job.permissions, { actions: "write" });
  assert.deepEqual(stepsOf(job).map((step) => step.uses), [undefined]);
  assert.deepEqual(rerunOf("1 3"), { status: 0, asked: ["repos/o/r/actions/runs/1/rerun-failed-jobs", "repos/o/r/actions/runs/3/rerun-failed-jobs"] });
  assert.deepEqual(rerunOf("2 3"), { status: 1, asked: ["repos/o/r/actions/runs/2/rerun-failed-jobs", "repos/o/r/actions/runs/3/rerun-failed-jobs"] });
});

// ---- 9: a pull request that moves what decides the keep lists traces macOS, and the gate waits (A11-836)

/** The step of a job that has this id or name. */
const stepOf = (file: string, job: string, wanted: string): Step & WithName =>
  (stepsOf(workflow(file).jobs![job]!) as (Step & WithName)[]).find((s) => s.id === wanted || s.name === wanted) ?? assert.fail(`${job} of ${file} has no step ${wanted}`);

function withDirectory<T>(use: WithDirectoryUse<T>): T {
  const directory = mkdtempSync(join(tmpdir(), "ae-keep-"));
  try {
    return use(directory);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
}

function put(root: string, path: string, content: string) {
  mkdirSync(dirname(join(root, path)), { recursive: true });
  writeFileSync(join(root, path), content);
}

/** A step's script run over a repository whose last commit changes these files, as a pull request's merge commit does against its first parent. Returns what it wrote to GITHUB_OUTPUT. */
function askedOfChange(step: Step, changed: string[], environment: Record<string, string> = {}, status = 0): string {
  return withDirectory((directory) => {
    const git = (...commandLine: string[]) => assert.equal(spawnSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", ...commandLine], { cwd: directory }).status, 0, commandLine.join(" "));
    git("init", "-q");
    mkdirSync(join(directory, "middleware", "bundle"), { recursive: true });
    copyFileSync(join(REPOSITORY, "middleware", "bundle", "keep_inputs.py"), join(directory, "middleware", "bundle", "keep_inputs.py"));
    git("add", "-A");
    git("commit", "-qm", "base");
    for (const path of changed) put(directory, path, "changed\n");
    git("add", "-A");
    git("commit", "-qm", "change");
    const output = join(directory, "output");
    const ran = spawnSync("bash", ["-c", step.run!], { cwd: directory, encoding: "utf8", env: { PATH: process.env.PATH, GITHUB_OUTPUT: output, GITHUB_STEP_SUMMARY: join(directory, "summary"), ...environment } });
    assert.equal(ran.status, status, ran.stdout + ran.stderr);
    return status === 0 ? readFileSync(output, "utf8").trim() : ran.stdout;
  });
}

const KEEP_INPUT_FILES = ["pins.env", "middleware/bundle/keep/darwin-arm64.txt", "middleware/bundle/keep/nvda-system-tests.txt", "middleware/bundle/trace.sh", "middleware/bundle/keep.py",
  "middleware/bundle/compare_bundles.py", "middleware/runtime/import_trace.py"];
const ORDINARY_FILES = ["middleware/src/format.ts", "middleware/runtime/predictor/predictor.py", "middleware/bundle/lean.py", "middleware/bundle/build.sh", "docs/pins.env"];

test("A11-836: the plan job says a change of a pin, a keep list or the trace tool decides the keep lists, and an ordinary source change does not", () => {
  const ask = stepOf("ci.yml", "keep-lists", "ask");
  const pull = { EVENT_NAME: "pull_request", DRAFT: "false" };
  for (const path of KEEP_INPUT_FILES) assert.equal(askedOfChange(ask, ["middleware/src/format.ts", path], pull), "wait=true", path);
  assert.equal(askedOfChange(ask, ORDINARY_FILES, pull), "wait=false");
});

test("A11-836: the plan job's rows have darwin-arm64 in bundle and trace for a change of a keep input, and not for an ordinary pull request", () => {
  for (const output of ["bundle", "trace"]) {
    const platforms = modeOutputs("pull_request")[output]?.include.map((row) => String(row.platform)).toSorted((a, b) => a.localeCompare(b));
    assert.deepEqual(platforms, ["darwin-arm64", "linux-arm64", "linux-x64"], output);
  }
  assert.equal(macosRows().length, 2, "bundle and trace");
});

test("A11-836: every file that decides the keep lists starts the spike, or the gate would wait for a run that never comes", () => {
  const paths = workflow(SPIKE).on!.pull_request!.paths!;
  for (const file of KEEP_INPUT_FILES) assert.ok(paths.some((path) => matchesGlob(file, path)), file);
});

/** Whether `trace` runs, given the results of the jobs it needs. */
function traceRuns(over: TraceRunsOver = {}): boolean {
  const expression = workflow(SPIKE).jobs!.trace!.if!.replaceAll(/^\$\{\{|\}\}$/g, "")
    .replace("cancelled()", String(over.cancelled ?? false))
    .replace("needs.mode.result", `'${over.mode ?? "success"}'`)
    .replaceAll('needs.bundle.result', `'${over.bundle ?? "success"}'`);
  return evaluate(expression, pullRequestEvent({ draft: over.draft ?? false }));
}

test("A11-836: trace runs after a bundle job that failed, which may have uploaded its layout, and not after one that was cancelled or skipped", () => {
  assert.equal(traceRuns(), true);
  assert.equal(traceRuns({ bundle: "failure" }), true);
  assert.equal(traceRuns({ bundle: "cancelled" }), false);
  assert.equal(traceRuns({ bundle: "skipped" }), false);
  assert.equal(traceRuns({ mode: "failure" }), false);
  assert.equal(traceRuns({ cancelled: true }), false);
  assert.equal(traceRuns({ draft: true }), false);
});

test("A11-836: the bundle job packs and uploads the full layout when the build failed after writing it, and nothing when it did not", () => {
  const pack = stepOf(SPIKE, "bundle", "full");
  assert.equal(pack.if, "${{ !cancelled() }}");
  const upload = stepsOf(workflow(SPIKE).jobs!.bundle!).find((s) => artifactName(s) === "full-<platform>")!;
  assert.equal(upload.if, "${{ !cancelled() && steps.full.outputs.written == 'true' }}");
  for (const written of [true, false]) withDirectory((directory) => {
    if (written) put(directory, "full/bundle.json", "{}");
    const output = join(directory, "output");
    writeFileSync(output, "");
    const ran = spawnSync("bash", ["-e", "-c", pack.run!.replaceAll("${{ matrix.platform }}", "linux-x64")], { encoding: "utf8", env: { PATH: process.env.PATH, RUNNER_TEMP: directory, GITHUB_OUTPUT: output } });
    assert.equal(ran.status, 0, ran.stderr);
    assert.equal(readFileSync(output, "utf8").trim(), written ? "written=true" : "");
    assert.equal(existsSync(join(directory, "full-out", "full-linux-x64.tar")), written);
  });
});

test("A11-836: trace with no layout to trace ends without tracing and not red, unless every bundle row passed", () => {
  const steps = stepsOf(workflow(SPIKE).jobs!.trace!) as (Step & StepShape)[];
  const download = steps.find((s) => s.uses?.startsWith("actions/download-artifact@"))!;
  assert.equal(download["continue-on-error"], true);
  const layout = stepOf(SPIKE, "trace", "layout");
  assert.equal(layout.env?.BUNDLE, "${{ needs.bundle.result }}");
  for (const after of [steps.find((s) => s.run?.includes("trace.sh"))!, stepOf(SPIKE, "trace", COMPARE_STEP)]) assert.equal(after.if, "steps.layout.outputs.written == 'true'");
  const unpacked = (written: boolean, bundle: string) => withDirectory((directory) => {
    if (written) {
      put(directory, "full/bundle.json", "{}");
      mkdirSync(join(directory, "full-tar"));
      assert.equal(spawnSync("tar", ["-cf", join(directory, "full-tar", "full-linux-x64.tar"), "-C", directory, "full"]).status, 0);
    }
    const output = join(directory, "output");
    writeFileSync(output, "");
    const ran = spawnSync("bash", ["-e", "-c", layout.run!.replaceAll("${{ matrix.platform }}", "linux-x64")], { encoding: "utf8", env: { PATH: process.env.PATH, RUNNER_TEMP: directory, GITHUB_OUTPUT: output, BUNDLE: bundle } });
    return { status: ran.status, output: readFileSync(output, "utf8").trim() };
  });
  assert.deepEqual(unpacked(true, "failure"), { status: 0, output: "written=true" });
  assert.deepEqual(unpacked(false, "failure"), { status: 0, output: "" });
  assert.deepEqual(unpacked(false, "success"), { status: 1, output: "" });
});

/** The comparison step of `trace`, over a committed list, the list the trace made and the files of the full layout. */
function compared(committed: string[], made: string[], layout: string[], { macosTraced = true } = {}) {
  const step = stepOf(SPIKE, "trace", COMPARE_STEP);
  return withDirectory((directory) => {
    put(directory, "committed.txt", committed.map((line) => `${line}\n`).join(""));
    put(directory, "keep-darwin-arm64.txt", made.map((line) => `${line}\n`).join(""));
    for (const file of layout) put(directory, `full/${file}`, "");
    const ran = spawnSync("bash", ["-e", "-c", step.run!], { encoding: "utf8", env: { PATH: process.env.PATH, RUNNER_TEMP: directory, GITHUB_STEP_SUMMARY: join(directory, "summary"), PLATFORM: "darwin-arm64", RUN_ID: "42", MACOS_TRACED: String(macosTraced) } });
    return { status: ran.status, output: ran.stdout };
  });
}

test("A11-836: the comparison fails on a file the committed list lacks and on one it names that the layout lost, and names the artifact and the command", () => {
  assert.equal(compared(["nvda-src/a", "python/b"], ["nvda-src/a", "python/b"], ["nvda-src/a", "python/b"]).status, 0);
  assert.equal(compared(["nvda-src/a", "python/unread"], ["nvda-src/a"], ["nvda-src/a", "python/unread"]).status, 0, "a listed file that no run read is not a failure");
  const lacks = compared(["nvda-src/a"], ["nvda-src/a", "python/new"], ["nvda-src/a", "python/new"]);
  const gone = compared(["nvda-src/a", "nvda-src/dropped"], ["nvda-src/a"], ["nvda-src/a"]);
  for (const stale of [lacks, gone]) {
    assert.equal(stale.status, 1);
    assert.match(stale.output, /::error::keep\/darwin-arm64\.txt is out of date: commit it from the artifact keep-darwin-arm64 .*refresh-keep\.sh 42/);
  }
  assert.match(lacks.output, /^python\/new$/m);
  assert.match(gone.output, /^nvda-src\/dropped$/m);
});

test("A11-836: a run that traced no macOS does not suggest refresh-keep.sh, which needs all three artifacts", () => {
  const stale = compared(["nvda-src/a"], ["nvda-src/a", "python/new"], ["nvda-src/a", "python/new"], { macosTraced: false });
  assert.equal(stale.status, 1);
  assert.match(stale.output, /commit it from the artifact keep-darwin-arm64 .*This run traced no macOS/);
  assert.doesNotMatch(stale.output, /refresh-keep/);
  assert.equal(stepOf(SPIKE, "trace", COMPARE_STEP).env?.MACOS_TRACED, "${{ contains(needs.mode.outputs.trace, 'darwin-arm64') }}");
});

test("A11-836: ci.yml's gate waits on a pull request that changes a keep input, fails a draft that changes one, and passes at once on any other and on a merge-queue entry", () => {
  const ask = stepOf("ci.yml", "keep-lists", "ask");
  const pull = { EVENT_NAME: "pull_request", DRAFT: "false" };
  assert.equal(askedOfChange(ask, ["pins.env"], pull), "wait=true");
  assert.equal(askedOfChange(ask, ORDINARY_FILES, pull), "wait=false");
  assert.match(askedOfChange(ask, ["pins.env"], { ...pull, DRAFT: "true" }, 1), /::error::this draft changes what decides the keep lists/);
  assert.equal(askedOfChange(ask, ORDINARY_FILES, { ...pull, DRAFT: "true" }), "wait=false");
  assert.equal(askedOfChange(ask, ["pins.env"], { EVENT_NAME: "merge_group", DRAFT: "" }), "wait=false");
  const job = ciJob("keep-lists");
  assert.deepEqual(job.permissions, { contents: "read", actions: "read" });
  const waiting = stepsOf(job).find((step) => /wait-for-trace\.ts/.test(step.run ?? ""))!;
  assert.equal(waiting.if, "steps.ask.outputs.wait == 'true'");
  assert.equal(waiting.env?.HEAD_SHA, "${{ github.event.pull_request.head.sha }}");
  assert.ok([ciJob("gate").needs].flat().includes("keep-lists"), "gate waits for it");
});

test("HEY-680: keep-lists does not start where a job it needs failed, so a red run does not wait for the spike", () => {
  const job = ciJob("keep-lists");
  assert.deepEqual([job.needs].flat(), Object.keys({ changes: null, ...NARROWED }));
  assert.equal(job.if, "${{ !cancelled() && needs.changes.result == 'success' && !contains(needs.*.result, 'failure') && !contains(needs.*.result, 'cancelled') }}");
});

// ---- the sample suite's parts run side by side

test("every step of ci.yml's sample-suite after its set-up runs in exactly one part that the matrix has, and every part runs something", () => {
  const job = workflow("ci.yml").jobs!["sample-suite"]!;
  assert.match(JSON.stringify(job.strategy), /"part":"\$\{\{ fromJSON\(needs\.changes\.outputs\.sample-suite-parts\) \}\}"/);
  const printed = /^sample-suite-parts=(.*)$/m.exec(reached("merge_group", []))?.[1] ?? assert.fail("reach.py names no parts");
  const parts = JSON.parse(printed) as string[];
  const steps = stepsOf(job);
  const setUp = steps.findIndex((step) => step.run?.startsWith("pnpm exec playwright install"));
  assert.ok(setUp > 0, "the set-up ends with the browser's install");
  const partOf = steps.slice(setUp + 1).map((step) => /^(?:failure\(\) && )?matrix\.part == '([\w-]+)'$/.exec(step.if ?? "")?.[1] ?? assert.fail(`the step ${step.run ?? step.uses} names no part`));
  assert.deepEqual([...new Set(partOf)].sort(), [...parts].sort());
});

test("every job has a time limit, or calls a workflow whose jobs have theirs", () => {
  const unlimited = names.flatMap((name) => jobsOf(name)
    .filter(([, job]) => !job.uses && !Number.isSafeInteger(job["timeout-minutes"]))
    .map(([job]) => `${name}: ${job}`));
  assert.deepEqual(unlimited, [], "these jobs have no timeout-minutes, so GitHub lets each run for 6 hours");
});

test("HEY-680: a demo run that measures no cost is held to 40 minutes by its two long steps, and the nightly's cost has its hours", () => {
  const limits = stepsOf(jobOf(SPIKE, "demo")).flatMap((step) => (step as Step & WithTimeout)["timeout-minutes"] ?? []);
  assert.deepEqual(limits, ["${{ (github.event_name == 'schedule' || github.event_name == 'workflow_dispatch') && 210 || 20 }}", 20]);
});

test("a pull request never measures the demo's cost, which runs the whole project 27 times", () => {
  const script = jobsOf(SPIKE).filter(([name]) => name === "demo").flatMap(([, job]) => stepsOf(job)).map((step) => step.run ?? "").find((run) => run.includes("cost.mjs")) ?? assert.fail("no step measures the cost");
  const guard = script.split("\n").find((line) => line.includes("GITHUB_EVENT_NAME")) ?? assert.fail("the cost has no guard");
  const isMeasured = (event: string) => spawnSync("bash", ["-c", `${guard}\necho measured`], { env: { PATH: process.env.PATH, GITHUB_EVENT_NAME: event }, encoding: "utf8" }).stdout.trim() === "measured";
  assert.ok(script.indexOf(guard) < script.indexOf("playwright.baseline.config.ts"), "the guard comes before the first run without Foresay");
  assert.deepEqual(["pull_request", "push", "schedule", "workflow_dispatch"].filter(isMeasured), ["schedule", "workflow_dispatch"]);
});
