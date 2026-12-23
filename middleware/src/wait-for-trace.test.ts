import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { COMPARE_STEP, waitForTrace, type TraceJob } from "./wait-for-trace.ts";
import type { Api, Run } from "./rerun-no-runner.ts";

const SHA = "a".repeat(40);
const RUN_URL = "https://github.com/o/r/actions/runs/7";

type Row = "passed" | "stale" | "broken" | "running" | "norunner" | "cancelled" | "skipped" | "nolayout";
const NAMES = { "linux-x64": "trace (linux-x64, ubuntu-latest, --with-deps)", "linux-arm64": "trace (linux-arm64, ubuntu-24.04-arm, --with-deps)", "darwin-arm64": "trace (darwin-arm64, macos-latest)" };
const CONCLUSION: Record<Row, string | null> = { passed: "success", stale: "failure", broken: "failure", running: null, norunner: "cancelled", cancelled: "cancelled", skipped: "skipped", nolayout: "success" };

let ids = 0;
function job(name: string, row: Row): TraceJob {
  const steps = [{ name: "Run middleware/bundle/trace.sh", conclusion: row === "broken" ? "failure" : "success" }, { name: COMPARE_STEP, conclusion: row === "broken" ? "skipped" : row === "stale" ? "failure" : row === "nolayout" ? "skipped" : "success" }];
  return { id: ++ids, name, conclusion: CONCLUSION[row], runner_id: row === "norunner" || row === "skipped" ? 0 : 5, labels: [name.includes("darwin") ? "macos-latest" : "ubuntu-latest"], completed_at: "", noRunner: false, html_url: `${RUN_URL}/job/${ids}`, steps };
}

const traces = (linux: Row, arm: Row, darwin: Row) => [job(NAMES["linux-x64"], linux), job(NAMES["linux-arm64"], arm), job(NAMES["darwin-arm64"], darwin)];
const run = (over: Partial<Run> = {}): Run => ({ id: 7, status: "completed", conclusion: "failure", run_attempt: 1, html_url: RUN_URL, ...over }) as Run;

/** One look at GitHub: the head's runs and the newest one's jobs. An error is thrown by every request of that look. */
type Seen = { runs?: Run[]; jobs?: TraceJob[] } | Error;

/** GitHub as far as the wait asks it, one `Seen` for each look, the last one for ever, and a clock that only the wait's own sleep moves. */
async function wait(...seen: Seen[]) {
  let look = 0, now = 0;
  const asked: string[] = [], said: string[] = [];
  const current = () => seen[Math.min(look, seen.length - 1)]!;
  const api: Api = {
    get: async (path) => {
      asked.push(path);
      const state = current();
      if (state instanceof Error) throw state;
      if (path.startsWith("/actions/workflows/")) return { workflow_runs: state.runs ?? [run()] };
      if (path.startsWith("/check-runs/")) {
        const id = Number(path.split("/")[2]);
        const unrun = state.jobs!.find((one) => one.id === id)!.runner_id === 0;
        return unrun ? [{ message: "The job was not acquired by Runner of type hosted even after multiple attempts" }] : [];
      }
      return { jobs: state.jobs ?? [] };
    },
    post: async () => assert.fail("the wait writes nothing"),
  };
  const verdict = await waitForTrace(api, SHA, { now: () => now, sleep: async (ms) => { now += ms; look++; } }, (line) => said.push(line));
  return { ...verdict, minutes: now / 60_000, asked, said };
}

test("all three traces succeeded: it passes, though the run has not ended", async () => {
  const result = await wait({ runs: [run({ status: "in_progress", conclusion: null })], jobs: traces("passed", "passed", "passed") });
  assert.equal(result.state, "pass");
  assert.equal(result.minutes, 0);
  assert.equal(result.asked[0], `/actions/workflows/middleware-spike.yml/runs?head_sha=${SHA}&event=pull_request&per_page=100`);
});

test("it waits for a trace that is still running, a minute at a time", async () => {
  const running = { runs: [run({ status: "in_progress", conclusion: null })], jobs: traces("passed", "stale", "running") };
  const result = await wait(running, running, { jobs: traces("passed", "passed", "passed") });
  assert.equal(result.state, "pass");
  assert.equal(result.minutes, 2);
  assert.equal(result.said.length, 1, "the same reason is said once");
});

test("a stale list: it fails and names each list, its artifact, the run and the refresh command", async () => {
  const result = await wait({ jobs: traces("passed", "stale", "stale") });
  assert.equal(result.state, "fail");
  for (const platform of ["linux-arm64", "darwin-arm64"]) assert.match(result.reason, new RegExp(`keep/${platform}\\.txt is out of date: commit it from the artifact keep-${platform}`));
  assert.doesNotMatch(result.reason, /keep-linux-x64/);
  assert.ok(result.reason.split("\n").includes(`Run: ${RUN_URL}`));
  assert.match(result.reason, /middleware\/bundle\/refresh-keep\.sh 7$/);
});

test("a trace that failed in another step: it says the trace broke, links the job and names no artifact", async () => {
  const jobs = traces("passed", "stale", "broken");
  const result = await wait({ jobs });
  assert.equal(result.state, "fail");
  assert.match(result.reason, /the trace itself broke/);
  assert.ok(result.reason.split("\n").includes(`trace (darwin-arm64, macos-latest): ${jobs[2]!.html_url}`));
  assert.doesNotMatch(result.reason, /keep-/);
});

test("a macOS `bundle` or `trace` without a runner: it keeps waiting, through the rerun, though the other traces failed", async () => {
  const noTrace = { jobs: traces("stale", "stale", "norunner") };
  const noBundle = { jobs: [...traces("stale", "stale", "broken"), job("bundle (darwin-arm64, macos-latest)", "norunner")] };
  for (const unrun of [noTrace, noBundle]) {
    const result = await wait(unrun, unrun, { jobs: traces("passed", "passed", "passed") });
    assert.equal(result.state, "pass");
    assert.match(result.said[0]!, /no macOS runner for .*darwin-arm64.*rerun-no-runner starts it again/);
  }
});

test("a `trace` that succeeded with no layout is no trace: it waits for the runner its `bundle` lacks, and fails when none is lacking", async () => {
  const noLayout = traces("passed", "passed", "nolayout");
  const unrun = { jobs: [...noLayout, job("bundle (darwin-arm64, macos-latest)", "norunner")] };
  const rerun = await wait(unrun, unrun, { jobs: traces("passed", "passed", "passed") });
  assert.equal(rerun.state, "pass");
  assert.equal(rerun.minutes, 2);
  const lasting = await wait({ jobs: noLayout });
  assert.equal(lasting.state, "fail");
  assert.match(lasting.reason, /`trace` never ran for darwin-arm64/);
});

test("after the last rerun there is still no runner: it fails", async () => {
  const result = await wait({ runs: [run({ run_attempt: 7 })], jobs: traces("passed", "passed", "norunner") });
  assert.equal(result.state, "fail");
  assert.match(result.reason, /no macOS runner after 6 reruns/);
  assert.match(result.reason, /rerun this `keep-lists` job/);
});

test("the run ended and a trace never ran for another reason: it fails and says so, once a newer run has had time to appear", async () => {
  for (const darwin of ["skipped", "cancelled"] as const) {
    const result = await wait({ jobs: traces("passed", "passed", darwin) });
    assert.equal(result.state, "fail", darwin);
    assert.match(result.reason, /`trace` never ran for darwin-arm64/);
    assert.equal(result.minutes, 10);
  }
  const absent = await wait({ jobs: traces("passed", "passed", "passed").slice(0, 2) });
  assert.match(absent.reason, /never ran for darwin-arm64/);
});

test("a cancelled run that a newer run of the head replaces does not fail the wait", async () => {
  const cancelled = { runs: [run({ conclusion: "cancelled" })], jobs: [] };
  const replaced = { runs: [run({ conclusion: "cancelled" }), run({ id: 8, status: "in_progress", conclusion: null })], jobs: traces("passed", "passed", "passed") };
  const result = await wait(cancelled, replaced);
  assert.equal(result.state, "pass");
  assert.ok(result.asked.includes("/actions/runs/8/attempts/1/jobs?per_page=100&page=1"), "the newest run is the one read");
});

test("no run for the head, or a draft's skipped run only: it fails after 10 minutes and says what it waited for", async () => {
  for (const runs of [[], [run({ conclusion: "skipped" })]]) {
    const result = await wait({ runs });
    assert.equal(result.state, "fail");
    assert.match(result.reason, new RegExp(`no middleware-spike\\.yml run for ${SHA}`));
    assert.equal(result.minutes, 10);
  }
});

test("it gives up after 330 minutes and says what it was waiting for", async () => {
  const result = await wait({ runs: [run({ status: "queued", conclusion: null })], jobs: [] });
  assert.equal(result.state, "fail");
  assert.equal(result.minutes, 330);
  assert.match(result.reason, /gave up after 330 minutes, waiting for `trace` of linux-x64, linux-arm64, darwin-arm64/);
  assert.match(result.reason, /rerun this `keep-lists` job/);
});

test("an API error is retried, and five in a row end the wait", async () => {
  const bad = new Error("GET: 502");
  const recovered = await wait(bad, bad, bad, bad, { jobs: traces("passed", "passed", "passed") });
  assert.equal(recovered.state, "pass");
  const lasting = await wait(bad);
  assert.equal(lasting.state, "fail");
  assert.match(lasting.reason, /GET: 502/);
  assert.equal(lasting.minutes, 4);
});

test("run as a script, it refuses to start without a repository, a token and a head", () => {
  const script = fileURLToPath(new URL("./wait-for-trace.ts", import.meta.url));
  assert.throws(() => execFileSync(process.execPath, [script], { env: {}, stdio: "pipe" }), /GITHUB_REPOSITORY, GITHUB_TOKEN and HEAD_SHA are needed/);
});
