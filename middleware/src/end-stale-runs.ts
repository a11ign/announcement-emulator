/**
 * Ends the runs nobody waits for (A11-1263): a merge-queue run whose commit is no longer an entry of the queue, and a pull request's run whose pull request has merged or closed. Run by
 * .github/workflows/end-stale-runs.yml.
 *
 *     node middleware/src/end-stale-runs.ts [--dry-run]        with GITHUB_REPOSITORY and GITHUB_TOKEN set
 *
 * It keeps no state and looks at every unfinished run, not only the one of the event that started it, so a sweep that failed or was dropped is made good by the next. WHEN IN DOUBT IT ENDS NOTHING: every read is
 * made before the first run is ended, so an API error ends no run, and the runs are read before the queue and the pull requests, so an entry made meanwhile cannot look stale. It imports only node and
 * rerun-no-runner.ts, which imports only node, so the workflow runs it with no install step.
 */
import { appendFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

import type { Act, Entry, Github, Head, Lookup, Outcome, Pull, QueueAnswer, Run, Stale, SweepOptions, Target } from "./end-stale-runs.types.ts";
import { all, githubApi, withRunsKept } from "./rerun-no-runner.ts";
import type { SweepResult } from "./rerun-no-runner.types.ts";

/** Every status of a run that has not finished, in the order a run passes through them, so that one which moves on between two reads is met again. */
const UNFINISHED = ["requested", "pending", "waiting", "queued", "in_progress"];
/** The workflows whose pull request runs are ended. A nightly, a dispatch, a release and a push run are of no pull request, and are never looked at. */
const OF_A_PULL_REQUEST = new Set([".github/workflows/ci.yml", ".github/workflows/middleware-spike.yml", ".github/workflows/release-dry-run.yml"]);
/** GitHub may not yet list what a run this young was started for. */
const YOUNG_MS = 2 * 60_000;
export const CANCEL_PATH = /^\/actions\/runs\/(\d+)\/cancel$/;
const QUEUE_BRANCH = /^gh-readonly-queue\/(.+)\/pr-(\d+)-[0-9a-f]+$/;
const ENTRIES = `query($owner: String!, $name: String!, $branch: String!) {
  repository(owner: $owner, name: $name) { mergeQueue(branch: $branch) { entries(first: 100) { pageInfo { hasNextPage } nodes { headCommit { oid } pullRequest { number } } } } }
}`;

async function main(argv: string[], environment: NodeJS.ProcessEnv) {
  const { GITHUB_REPOSITORY: repository, GITHUB_TOKEN: token, GITHUB_STEP_SUMMARY: summary, GITHUB_OUTPUT: output } = environment;
  if (!repository || !token) throw new Error("GITHUB_REPOSITORY and GITHUB_TOKEN are needed");
  const direct = githubWithQueue(repository, token);
  const kept = argv.includes("--cancels-to-output") ? withRunsKept(direct, CANCEL_PATH) : undefined;
  const { lines, failed } = await sweep({ ...direct, ...kept?.api }, new Date(), { dryRun: argv.includes("--dry-run") });
  if (kept && output) appendFileSync(output, `runs=${kept.runs.join(" ")}\n`);
  const report = lines.length > 0 ? lines.join("\n") : "No unfinished run is stale.";
  console.log(report);
  if (summary) appendFileSync(summary, `${report}\n`);
  if (failed) process.exitCode = 1;
}

/** The API of `repository` with `token`, over `request`. */
export function githubWithQueue(repository: string, token: string, request: typeof fetch = fetch): Github {
  return { ...githubApi(repository, token, request), mergeQueue: (branch) => askForQueue({ repository, token, request }, branch) };
}

/** What `repository` has in the merge queue of `branch`, asked with `token` over `request`. */
async function askForQueue({ repository, token, request }: Target, branch: string): Promise<unknown> {
  const [owner, name] = repository.split("/", 2);
  const answer = await request("https://api.github.com/graphql", {
    method: "POST",
    headers: { authorization: `Bearer ${token}` },
    body: JSON.stringify({ query: ENTRIES, variables: { owner, name, branch } }),
  });
  if (!answer.ok) throw new Error(`POST /graphql: ${answer.status} ${await answer.text()}`);
  return answer.json();
}

/** One pass over the unfinished runs of `github` at `now`; with `dryRun` it ends nothing. A run that cannot be ended is reported and does not stop the others. */
export async function sweep(github: Github, now: Date, { dryRun = false }: SweepOptions = {}): Promise<SweepResult> {
  const stale = await staleRuns(github, now);
  const outcomes: Outcome[] = [];
  const act: Act = dryRun ? async () => "would end" : end;
  for (const one of stale) outcomes.push(await reported(github, one, act));
  return { lines: outcomes.map(({ line }) => line), failed: outcomes.some(({ failed }) => failed) };
}

/** The line that says what `act` did with `run`, which is stale for `reason`, through `github`. */
async function reported(github: Github, { run, reason }: Stale, act: Act): Promise<Outcome> {
  const link = `[${run.name} run ${run.id}](${run.html_url})`;
  try {
    return { line: `- ${link}: ${await act(github, run)}: ${reason}`, failed: false };
  } catch (error) {
    return { line: `- ${link}: ERROR ${(error as Error).message}`, failed: true };
  }
}

/** Ends `run` through `github`. One that finished since it was read has nothing left to end. */
async function end(github: Github, run: Run): Promise<string> {
  try {
    await github.post(`/actions/runs/${run.id}/cancel`);
    return "ended";
  } catch (error) {
    if (/: 409 /.test((error as Error).message)) return "had already finished";
    throw error;
  }
}

/** The unfinished runs of `github` that nobody waits for at `now`. */
async function staleRuns(github: Github, now: Date): Promise<Stale[]> {
  const unfinished = await unfinishedRuns(github);
  const runs = unfinished.filter((run) => now.getTime() - Date.parse(run.created_at) >= YOUNG_MS);
  const queued = await staleQueueRuns(github, runs.filter((run) => run.event === "merge_group"));
  const ofPulls = await stalePullRequestRuns(github, runs.filter((run) => run.event === "pull_request"));
  return [...queued, ...ofPulls];
}

async function unfinishedRuns(github: Github): Promise<Run[]> {
  const runs: Run[] = [];
  for (const status of UNFINISHED) runs.push(...(await all<Run>(github, `/actions/runs?status=${status}`, "workflow_runs")));
  return runs.filter((run, index) => runs.findIndex((other) => other.id === run.id) === index);
}

/** The merge-queue runs among `runs` whose commit is no entry, asked of `github` once for each queue. */
async function staleQueueRuns(github: Github, runs: Run[]): Promise<Stale[]> {
  const queues = new Map<string, Entry[]>();
  const stale: Stale[] = [];
  for (const run of runs) stale.push(...(await staleInQueue({ github, queues }, run)));
  return stale;
}

/** `run` if its queue, read from `github` into `queues`, no longer wants it; else nothing. */
async function staleInQueue({ github, queues }: Lookup, run: Run): Promise<Stale[]> {
  const match = QUEUE_BRANCH.exec(run.head_branch);
  if (!match) return [];
  const [, branch = "", number] = match;
  const entries = queues.get(branch) ?? await entriesOf(github, branch);
  queues.set(branch, entries);
  if (entries.some((entry) => wants(entry, run, Number(number)))) return [];
  return [{ run, reason: `its commit is no entry of the merge queue (#${number})` }];
}

/** Whether the entry of `pullRequest`, at `headCommit`, is the one `run` of pull request `number` checks. An entry with no commit yet is in doubt, so it wants every run of its pull request. */
function wants({ headCommit, pullRequest }: Entry, run: Run, number: number): boolean {
  return headCommit ? headCommit.oid === run.head_sha : pullRequest.number === number;
}

/** The entries of the queue of `branch`, asked of `github`. An answer that does not hold the whole queue is an error, as every run it leaves out would look stale. */
async function entriesOf(github: Github, branch: string): Promise<Entry[]> {
  const answer = (await github.mergeQueue(branch)) as QueueAnswer;
  const entries = answer.data?.repository?.mergeQueue?.entries;
  if (!entries || answer.errors?.length) throw new Error(`no merge queue of ${branch} in the answer: ${JSON.stringify(answer)}`);
  if (entries.pageInfo.hasNextPage) throw new Error(`the merge queue of ${branch} has more entries than one answer holds`);
  return entries.nodes;
}

/** The runs among `runs` of a pull request that has merged or closed, as `github` lists the open ones. */
async function stalePullRequestRuns(github: Github, runs: Run[]): Promise<Stale[]> {
  const stale: Stale[] = [];
  for (const run of runs) stale.push(...(await staleOfPullRequest(github, run)));
  return stale;
}

/** `run` if no open pull request of `github` waits for it. A run whose repository is gone cannot be matched to one, so it is left. */
async function staleOfPullRequest(github: Github, run: Run): Promise<Stale[]> {
  const [workflow = ""] = run.path.split("@", 1);
  if (!OF_A_PULL_REQUEST.has(workflow) || !run.head_repository) return [];
  const ever = await pullsOf(github, run.head_repository, run.head_branch);
  const pulls = ever.filter((pull) => pull.state === "open");
  if (pulls.length === 0) return startedAfterTheClose(run, ever) ? [] : [{ run, reason: "its pull request has merged or closed" }];
  const isOfAnEarlierOne = pulls.every((pull) => Date.parse(run.created_at) < Date.parse(pull.created_at));
  return isOfAnEarlierOne ? [{ run, reason: "the open pull request of its branch was made after it" }] : [];
}

/** Whether `run`, or this attempt of it, started after the last of `closed` had closed: somebody ran it again, and waits for it. */
function startedAfterTheClose(run: Run, closed: Pull[]): boolean {
  return closed.length > 0 && closed.every((pull) => Date.parse(run.run_started_at) > Date.parse(pull.closed_at ?? ""));
}

/** The pull requests of `branch` in `head`, open or not, asked of `github` by head so that a list which moves while it is paged cannot hide one. */
async function pullsOf(github: Github, head: Head, branch: string): Promise<Pull[]> {
  const pulls = await all<Pull>(github, `/pulls?state=all&head=${encodeURIComponent(`${head.owner.login}:${branch}`)}`);
  return pulls.filter((pull) => pull.head.ref === branch && pull.head.repo?.full_name === head.full_name);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.argv.slice(2), process.env);
