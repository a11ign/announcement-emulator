// Reruns the failed jobs of a run whose macOS job GitHub had no runner for (A11-837). Run by .github/workflows/rerun-no-runner.yml, whose header says when.
//
//     node middleware/src/rerun-no-runner.ts [--dry-run]        with GITHUB_REPOSITORY and GITHUB_TOKEN set
//
// It keeps no state: a sweep reads the last day's runs from the API and decides each one again. The number of reruns made is the run's `run_attempt - 1`, whoever asked for them. It imports nothing but
// node, so the workflow runs it with no install step. `--dry-run` makes the same reads, prints the same decisions and posts nothing.
import { appendFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

/** The wait before each rerun, in minutes from the time the last job without a runner was given up on. Its length is the number of reruns at most. */
export const WAITS = [0, 15, 30, 60, 60, 60];
const WINDOW_HOURS = 24;
/** Not watched: rerunning its failed jobs also runs the `release` job that depends on them, which could publish hours later with nobody watching. */
const RELEASE = ".github/workflows/release.yml";
const NO_RUNNER = /not acquired by Runner/i;
const PASSED = ["success", "skipped", "neutral"];
const BOT = "github-actions[bot]";
/** A merge queue's branch. No pull request has it as its head, so `superseded` cannot see that its pull request has moved on; the queue makes a new one instead (A11-828). */
const QUEUE = "gh-readonly-queue/";
/** The jobs of middleware-spike that make a keep list, by their row's platform (A11-836). */
export const KEEP_ROW = /^(bundle|trace) \(([\w-]+)[,)]/;
const SPIKE = ".github/workflows/middleware-spike.yml";

export interface Run {
  id: number; name: string; path: string; status: string; conclusion: string | null; run_attempt: number; html_url: string;
  workflow_id: number; event: string; head_sha: string; head_branch: string; head_repository: { owner: { login: string } } | null;
}
export interface Job { id: number; name: string; conclusion: string | null; runner_id: number | null; labels: string[]; completed_at: string }
export interface Pull { number: number; state: string; head: { sha: string } }
export interface Comment { body: string; user: { login: string } | null }
export type BadJob = Job & { noRunner: boolean };

/** GitHub's REST API, as far as a sweep uses it. A path starts at the repository: `/actions/runs`. */
export interface Api {
  get: (path: string) => Promise<unknown>;
  post: (path: string, body?: unknown) => Promise<void>;
}

export type Decision =
  | { action: "ignore" | "leave" | "wait" | "rerun"; reason: string }
  | { action: "say"; kind: "mixed" | "gave-up"; reason: string; comment: string };

export const lacksRunner = (job: BadJob) => job.noRunner && job.labels.some((label) => label.startsWith("macos"));
const names = (jobs: Job[]) => jobs.map((job) => `\`${job.name.replace(/[`\r\n]/g, "")}\``).join(", ");
const marker = (run: Run, kind: string) => `<!-- rerun-no-runner run=${run.id} kind=${kind} -->`;
const link = (run: Run) => `[${run.name} run ${run.id}](${run.html_url})`;

function mixed(run: Run, noRunner: BadJob[], failed: BadJob[]): Decision {
  const comment = `${marker(run, "mixed")}\nGitHub had no runner for ${names(noRunner)} in ${link(run)}, but ${names(failed)} really failed, so nothing was rerun.`;
  return { action: "say", kind: "mixed", reason: `${names(failed)} failed beside ${names(noRunner)}, which got no runner`, comment };
}

/** A macOS job whose artifact is what fixes the jobs that failed beside it: a pull request that moves a pin fails the Linux traces, and its macOS list is still to be made (A11-836). */
const makesKeepList = (run: Run, job: BadJob) => run.path.split("@")[0] === SPIKE && KEEP_ROW.test(job.name) && lacksRunner(job);

function gaveUp(run: Run, noRunner: BadJob[]): Decision {
  const comment = `${marker(run, "gave-up")}\nGitHub had no runner for ${names(noRunner)} in ${link(run)} after ${run.run_attempt - 1} reruns. No more are made automatically; a person can still rerun the failed jobs.`;
  return { action: "say", kind: "gave-up", reason: `no runner for ${names(noRunner)} after ${run.run_attempt - 1} reruns`, comment };
}

const openAtHead = (run: Run, pulls: Pull[]) => pulls.find((pull) => pull.state === "open" && pull.head.sha === run.head_sha);

/** Whether the run is for a commit its branch's pull request no longer wants: closed, or with another head. A branch that never had a pull request (a nightly, a stamp push) is not superseded. */
const superseded = (run: Run, pulls: Pull[]) => pulls.length > 0 && !openAtHead(run, pulls);

/** What to do with a completed run, given its jobs that did not pass and its branch's pull requests. */
export function decide(run: Run, bad: BadJob[], pulls: Pull[], now: Date): Decision {
  if (!bad.some(lacksRunner)) return { action: "ignore", reason: "no macOS job was left without a runner" };
  if (run.head_branch.startsWith(QUEUE)) return { action: "leave", reason: "it is a merge queue's run" };
  if (superseded(run, pulls)) return { action: "leave", reason: "its pull request is closed or has a newer head" };
  const noRunner = bad.filter((job) => job.noRunner);
  const others = bad.filter((job) => !job.noRunner);
  const failed = others.filter((job) => job.conclusion !== "cancelled");
  if (failed.length && !noRunner.some((job) => makesKeepList(run, job))) return mixed(run, noRunner, failed);
  const cancelled = others.filter((job) => job.conclusion === "cancelled");
  if (cancelled.length) return { action: "leave", reason: `${names(cancelled)} was cancelled for another reason` };
  const made = run.run_attempt - 1;
  if (made >= WAITS.length) return gaveUp(run, noRunner);
  const due = Math.max(...noRunner.map((job) => Date.parse(job.completed_at))) + WAITS[made]! * 60_000;
  if (now.getTime() < due) return { action: "wait", reason: `rerun ${made + 1} of ${WAITS.length} is due at ${new Date(due).toISOString()}` };
  return { action: "rerun", reason: `rerun ${made + 1} of ${WAITS.length}: no runner for ${names(noRunner)}` };
}

/** Every item of a paged list. `key` names the array where the answer is an object around it. */
export async function all<T>(api: Api, path: string, key?: string): Promise<T[]> {
  const items: T[] = [];
  for (let page = 1; ; page++) {
    const answer = await api.get(`${path}${path.includes("?") ? "&" : "?"}per_page=100&page=${page}`);
    const got = (key ? (answer as Record<string, T[]>)[key] : answer) as T[];
    items.push(...got);
    if (got.length < 100) return items;
  }
}

async function badJobs(api: Api, run: Run): Promise<BadJob[]> {
  const jobs = await all<Job>(api, `/actions/runs/${run.id}/attempts/${run.run_attempt}/jobs`, "jobs");
  return Promise.all(jobs.filter((job) => !PASSED.includes(job.conclusion ?? "")).map((job) => withNoRunner(api, job)));
}

/** The job, with whether GitHub had no runner for it. */
export async function withNoRunner<T extends Job>(api: Api, job: T): Promise<T & { noRunner: boolean }> {
  // A job that had a runner was not refused one, and a passed or unfinished one was not either: their annotations are not asked for.
  const ask = !job.runner_id && job.conclusion !== null && !PASSED.includes(job.conclusion);
  const annotations = ask ? await all<{ message: string }>(api, `/check-runs/${job.id}/annotations`) : [];
  return { ...job, noRunner: annotations.some((annotation) => NO_RUNNER.test(annotation.message)) };
}

/** The pull requests of the run's head branch. The run's own `pull_requests` is empty for a closed one and for a fork's. */
async function pullsOf(api: Api, run: Run): Promise<Pull[]> {
  const head = `${run.head_repository!.owner.login}:${run.head_branch}`;
  return all<Pull>(api, `/pulls?state=all&head=${encodeURIComponent(head)}`);
}

async function considered(api: Api, run: Run, now: Date): Promise<{ decision: Decision; pull?: Pull }> {
  const bad = await badJobs(api, run);
  if (!bad.some(lacksRunner)) return { decision: decide(run, bad, [], now) };
  if (!run.head_repository) return { decision: { action: "leave", reason: "the repository of its head is gone" } };
  const pulls = await pullsOf(api, run);
  return { decision: decide(run, bad, pulls, now), pull: openAtHead(run, pulls) };
}

/**
 * Whether a later run of the same workflow, branch and event stands in the way: one for the same commit replaces this run, and one still to finish can be cancelled by this rerun, which joins its
 * concurrency group. Newest come first, so the first page holds every later one.
 */
async function overtaken(api: Api, run: Run): Promise<boolean> {
  const query = `branch=${encodeURIComponent(run.head_branch)}&event=${run.event}&per_page=100`;
  const { workflow_runs } = (await api.get(`/actions/workflows/${run.workflow_id}/runs?${query}`)) as { workflow_runs: Run[] };
  return workflow_runs.some((other) => other.id > run.id && (other.head_sha === run.head_sha || other.status !== "completed"));
}

/** A run that somebody else has rerun since it was read is left to them. */
async function rerun(api: Api, run: Run, dryRun: boolean): Promise<string> {
  const current = (await api.get(`/actions/runs/${run.id}`)) as Run;
  if (current.status !== "completed" || current.run_attempt !== run.run_attempt) return "not rerun: it was rerun while this sweep read it";
  if (await overtaken(api, run)) return "not rerun: a later run of this workflow on the branch replaces it or has still to finish";
  if (!dryRun) await api.post(`/actions/runs/${run.id}/rerun-failed-jobs`);
  return dryRun ? "would rerun" : "rerun";
}

/** Says it once on the pull request: a marker in a comment of this workflow's own says it was said. */
async function say(api: Api, run: Run, said: Extract<Decision, { action: "say" }>, how: { pull?: Pull; dryRun: boolean }): Promise<string> {
  if (!how.pull) return "no open pull request to say it on";
  const comments = await all<Comment>(api, `/issues/${how.pull.number}/comments`);
  if (comments.some((comment) => comment.user?.login === BOT && comment.body.includes(marker(run, said.kind)))) return `already said on #${how.pull.number}`;
  if (!how.dryRun) await api.post(`/issues/${how.pull.number}/comments`, { body: said.comment });
  return `${how.dryRun ? "would say it" : "said"} on #${how.pull.number}`;
}

/** Carries out a decision, and says what was done. */
async function act(api: Api, run: Run, decision: Decision, how: { pull?: Pull; dryRun: boolean }): Promise<string> {
  if (decision.action === "rerun") return rerun(api, run, how.dryRun);
  if (decision.action === "say") return say(api, run, decision, how);
  return decision.action;
}

async function handle(api: Api, run: Run, now: Date, dryRun: boolean): Promise<string> {
  const { decision, pull } = await considered(api, run, now);
  return `${await act(api, run, decision, { pull, dryRun })}: ${decision.reason}`;
}

/** One pass over the last day's completed runs that did not pass. A run that cannot be handled is reported and does not stop the others. */
export async function sweep(api: Api, now: Date, dryRun = false): Promise<{ lines: string[]; failed: boolean }> {
  const since = new Date(now.getTime() - WINDOW_HOURS * 3_600_000).toISOString();
  const runs = (await all<Run>(api, `/actions/runs?status=completed&created=${encodeURIComponent(`>=${since}`)}`, "workflow_runs"))
    .filter((run) => (run.conclusion === "failure" || run.conclusion === "cancelled") && run.path.split("@")[0] !== RELEASE);
  const lines: string[] = [];
  let failed = false;
  for (const run of runs) {
    try {
      lines.push(`- ${link(run)}, attempt ${run.run_attempt}: ${await handle(api, run, now, dryRun)}`);
    } catch (error) {
      failed = true;
      lines.push(`- ${link(run)}, attempt ${run.run_attempt}: ERROR ${(error as Error).message}`);
    }
  }
  return { lines, failed };
}

/** The API of one repository over `fetch`. Any answer but a success is an error that names the request. */
export function githubApi(repository: string, token: string, request: typeof fetch = fetch): Api {
  const call = async (method: string, path: string, body?: unknown) => {
    const answer = await request(`https://api.github.com/repos/${repository}${path}`, {
      method,
      headers: { accept: "application/vnd.github+json", authorization: `Bearer ${token}`, "x-github-api-version": "2022-11-28" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!answer.ok) throw new Error(`${method} ${path}: ${answer.status} ${await answer.text()}`);
    return answer;
  };
  return {
    get: async (path) => (await call("GET", path)).json(),
    post: async (path, body) => { await call("POST", path, body); },
  };
}

async function main(argv: string[], env: NodeJS.ProcessEnv) {
  const { GITHUB_REPOSITORY: repository, GITHUB_TOKEN: token, GITHUB_STEP_SUMMARY: summary } = env;
  if (!repository || !token) throw new Error("GITHUB_REPOSITORY and GITHUB_TOKEN are needed");
  const { lines, failed } = await sweep(githubApi(repository, token), new Date(), argv.includes("--dry-run"));
  const report = lines.length ? lines.join("\n") : "No run of the last day failed or was cancelled.";
  console.log(report);
  if (summary) appendFileSync(summary, `${report}\n`);
  if (failed) process.exitCode = 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.argv.slice(2), process.env);
