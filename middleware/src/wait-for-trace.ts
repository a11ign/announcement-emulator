// Waits for the three `trace` jobs of middleware-spike on a pull request's head, for the `keep-lists` job of ci.yml, which `gate` needs (A11-836). Passes when all three lists are up to date, and fails
// with the artifacts to commit when one is not.
//
//     node middleware/src/wait-for-trace.ts        with GITHUB_REPOSITORY, GITHUB_TOKEN and HEAD_SHA (the pull request's head) set
//
// It imports nothing but node and rerun-no-runner.ts, which does the same, so the job runs it with no install step.
import { pathToFileURL } from "node:url";
import { all, githubApi, KEEP_ROW, WAITS, type Api, type Job, type Run } from "./rerun-no-runner.ts";

export const WORKFLOW = "middleware-spike.yml";
/** The step of `trace` that compares the committed list with the one the trace made. A failure of another step is a broken trace, which has no list to commit. */
export const COMPARE_STEP = "The committed list is the one this trace makes";
const PLATFORMS = ["linux-x64", "linux-arm64", "darwin-arm64"];
const POLL_MS = 60_000;
/** How long a run may take to appear, and how long one that ended without its traces is given to be replaced by a newer one of the same head. */
const GRACE_MINUTES = 10;
/** The longest wait: rerun-no-runner's waits are 225 minutes, and each of its tries takes up to 15 more. */
export const MAX_MINUTES = 330;
/** rerun-no-runner reruns the spike's run and never this one, so a wait that failed for want of a runner stays failed. */
const RERUN_THIS = "Once the traces have passed, rerun this `keep-lists` job: nothing else does.";
const MAX_API_ERRORS = 5;

export type TraceJob = Job & { html_url: string; steps?: { name: string; conclusion: string | null }[] };
export type Verdict = { state: "pass" | "fail" | "wait"; reason: string };

const platformOf = (job: Job) => KEEP_ROW.exec(job.name)?.[2] ?? "";

const compared = (job: TraceJob) => job.steps?.find((step) => step.name === COMPARE_STEP)?.conclusion;

/** Whether the job ran to an end with something to say. A job that succeeded without comparing had no layout to trace. */
const traced = (job: TraceJob) => (job.conclusion === "success" ? compared(job) === "success" : ["failure", "timed_out"].includes(job.conclusion ?? ""));

/**
 * A macOS job that was cancelled before a runner took it, which is what GitHub does when it has none. The annotation that says so needs `checks: read`, so a job somebody cancelled while it was queued
 * reads the same, and is waited for.
 */
const neverGotRunner = (job: Job) => job.conclusion === "cancelled" && !job.runner_id && job.labels.some((label) => label.startsWith("macos"));

const staleList = (job: Job) => `keep/${platformOf(job)}.txt is out of date: commit it from the artifact keep-${platformOf(job)}`;

/** The verdict on three traces that all ran to an end and did not all succeed. */
function failedTraces(run: Run, traces: TraceJob[]): Verdict {
  const failed = traces.filter((job) => job.conclusion !== "success");
  const broken = failed.filter((job) => compared(job) !== "failure");
  if (broken.length) return { state: "fail", reason: `the trace itself broke, so there is no list to commit:\n${broken.map((job) => `${job.name}: ${job.html_url}`).join("\n")}` };
  const reason = `${failed.map(staleList).join("\n")}\nRun: ${run.html_url}\nAll three lists in one step: middleware/bundle/refresh-keep.sh ${run.id}`;
  return { state: "fail", reason };
}

/** The verdict on a run whose latest attempt has these jobs, `minutes` into the wait. */
export function judge(run: Run, jobs: TraceJob[], minutes: number): Verdict {
  const traces = PLATFORMS.map((platform) => jobs.find((job) => job.name.startsWith("trace (") && platformOf(job) === platform));
  const ran = traces.filter((job): job is TraceJob => job !== undefined && traced(job));
  if (ran.filter((job) => job.conclusion === "success").length === PLATFORMS.length) return { state: "pass", reason: `all three keep lists are up to date: ${run.html_url}` };
  const unrun = jobs.filter((job) => KEEP_ROW.test(job.name) && neverGotRunner(job));
  if (unrun.length) {
    if (run.status === "completed" && run.run_attempt > WAITS.length) return { state: "fail", reason: `no macOS runner after ${run.run_attempt - 1} reruns, so rerun the failed jobs by hand: ${run.html_url}\n${RERUN_THIS}` };
    return { state: "wait", reason: `no macOS runner for ${unrun.map((job) => job.name).join(", ")}: rerun-no-runner starts it again where GitHub had none` };
  }
  if (ran.length === PLATFORMS.length) return failedTraces(run, ran);
  const missing = PLATFORMS.filter((platform) => !ran.some((job) => platformOf(job) === platform)).join(", ");
  if (run.status === "completed" && minutes >= GRACE_MINUTES) return { state: "fail", reason: `the run ended and \`trace\` never ran for ${missing}: ${run.html_url}` };
  return { state: "wait", reason: `waiting for \`trace\` of ${missing}: ${run.html_url}` };
}

/** The newest run of the spike for the head. A draft's run, all of whose jobs are skipped, is not one. */
async function newestRun(api: Api, sha: string): Promise<Run | undefined> {
  const answer = (await api.get(`/actions/workflows/${WORKFLOW}/runs?head_sha=${sha}&event=pull_request&per_page=100`)) as { workflow_runs: Run[] };
  return answer.workflow_runs.filter((run) => run.conclusion !== "skipped").sort((a, b) => b.id - a.id)[0];
}

async function look(api: Api, sha: string, minutes: number): Promise<Verdict> {
  const run = await newestRun(api, sha);
  if (!run) {
    const reason = `no ${WORKFLOW} run for ${sha} yet`;
    return { state: minutes >= GRACE_MINUTES ? "fail" : "wait", reason };
  }
  const jobs = await all<TraceJob>(api, `/actions/runs/${run.id}/attempts/${run.run_attempt}/jobs`, "jobs");
  return judge(run, jobs, minutes);
}

export type Clock = { now: () => number; sleep: (ms: number) => Promise<unknown> };
const CLOCK: Clock = { now: Date.now, sleep: (ms) => new Promise((done) => setTimeout(done, ms)) };

/** Looks once a minute until there is a verdict. An API error is retried, and `MAX_API_ERRORS` in a row end the wait. */
export async function waitForTrace(api: Api, sha: string, clock: Clock = CLOCK, log: (line: string) => void = console.log): Promise<Verdict> {
  const start = clock.now();
  let errors = 0, said = "";
  for (;;) {
    const minutes = (clock.now() - start) / 60_000;
    let verdict: Verdict;
    try {
      verdict = await look(api, sha, minutes);
      errors = 0;
    } catch (error) {
      verdict = { state: ++errors >= MAX_API_ERRORS ? "fail" : "wait", reason: `GitHub's API: ${(error as Error).message}` };
    }
    if (verdict.state !== "wait") return verdict;
    if (minutes >= MAX_MINUTES) return { state: "fail", reason: `gave up after ${MAX_MINUTES} minutes, ${verdict.reason}\n${RERUN_THIS}` };
    if (verdict.reason !== said) log(verdict.reason);
    said = verdict.reason;
    await clock.sleep(POLL_MS);
  }
}

async function main(env: NodeJS.ProcessEnv) {
  const { GITHUB_REPOSITORY: repository, GITHUB_TOKEN: token, HEAD_SHA: sha } = env;
  if (!repository || !token || !sha) throw new Error("GITHUB_REPOSITORY, GITHUB_TOKEN and HEAD_SHA are needed");
  const { state, reason } = await waitForTrace(githubApi(repository, token), sha);
  // An annotation is one line: the runner reads %0A back as a line break.
  console.log(state === "pass" ? reason : `::error::${reason.replaceAll("%", "%25").replaceAll("\n", "%0A")}`);
  if (state !== "pass") process.exitCode = 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.env);
