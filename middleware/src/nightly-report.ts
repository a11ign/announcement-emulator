/**
 * What a job of a scheduled run prints when it fails (A11-1263): the job, and the pull requests merged since the last green night. The board files one ticket for a scheduled workflow that fails on the default branch
 * and quotes the last lines of the failed job's log that read as errors, so these lines say "failed" and are the last the job prints. Run by a step of each job of middleware-spike.yml, release-dry-run.yml and
 * release-bundles.yml, which release.yml calls each night, so that the ticket is release.yml's, and by release.yml's own `plan` and
 * `release-report` jobs.
 *
 *     node middleware/src/nightly-report.ts        with NIGHTLY_JOB, GITHUB_TOKEN and the GITHUB_* variables of a run set
 *
 * It imports only node and rerun-no-runner.ts, which imports only node, so it needs no install step.
 */
import { pathToFileURL } from "node:url";

import type { Change, Commit, GreenRuns, Night } from "./nightly-report.types.ts";
import { all, type Api, githubApi } from "./rerun-no-runner.ts";

/** The board quotes five lines: the job, the list of pull requests, and the titles of this many. */
const TITLES = 3;
const MERGE = /^Merge pull request #(\d+) [^\n]*\n+([^\n]*)/;

async function main(environment: NodeJS.ProcessEnv) {
  const night = nightOf(environment);
  const lines = await report(githubApi(night.repository, environment.GITHUB_TOKEN ?? ""), night);
  console.log(lines.join("\n"));
}

/** The failed job that the run's variables in `environment` name, and the file of its workflow. */
export function nightOf(environment: NodeJS.ProcessEnv): Night {
  const { GITHUB_REPOSITORY: repository = "", GITHUB_WORKFLOW_REF: reference = "", GITHUB_SHA: sha = "", GITHUB_RUN_ID: id, NIGHTLY_JOB: job = "" } = environment;
  const [path = ""] = reference.split("@", 1);
  const workflow = path.slice(path.lastIndexOf("/") + 1);
  return { repository, workflow, sha, runUrl: `https://github.com/${repository}/actions/runs/${id}`, job };
}

/** The lines for the failed job of `night`, with what `api` says has merged. The job is named even when the rest cannot be read. */
export async function report(api: Api, night: Night): Promise<string[]> {
  const failed = `Nightly job failed: ${night.job} of ${night.workflow}, ${night.runUrl}`;
  try {
    return [failed, ...(await changesSince(api, night))];
  } catch (error) {
    return [failed, `Failed to read what merged since the last green night: ${(error as Error).message}`];
  }
}

/** What `api` says merged in `repository` between the last green scheduled run of `workflow` and the commit `sha`. Every page is read: one answer holds 250 commits at most, fewer than two busy days. */
async function changesSince(api: Api, { repository, workflow, sha }: Night): Promise<string[]> {
  const green = (await api.get(`/actions/workflows/${workflow}/runs?event=schedule&status=success&per_page=1`)) as GreenRuns;
  const last = green.workflow_runs[0]?.head_sha;
  if (!last) return ["Failed, and no green night is on record to compare with."];
  const commits = await all<Commit>(api, `/compare/${last}...${sha}`, "commits");
  const newestFirst = commits.map((_, index) => commits[commits.length - 1 - index]);
  const url = `https://github.com/${repository}/compare/${last}...${sha}`;
  return linesOf(newestFirst.flatMap(({ commit }) => changeOf(commit.message)), `${last.slice(0, 8)} (${url})`);
}

/** The pull request a merge commit's `message` names, if it is one. */
function changeOf(message: string): Change[] {
  const match = MERGE.exec(message);
  return match ? [{ number: match[1] ?? "", title: match[2] ?? "" }] : [];
}

/** The `changes`, newest first, since the green night that `since` names. */
function linesOf(changes: Change[], since: string): string[] {
  if (changes.length === 0) return [`Failed with no pull request merged since the last green night ${since}.`];
  const numbers = changes.map(({ number }) => `#${number}`).join(" ");
  const titles = changes.slice(0, TITLES).map(({ number, title }) => `Failed after #${number}: ${title}`);
  return [`Failed since the last green night ${since}, merged: ${numbers}`, ...titles];
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main(process.env);
