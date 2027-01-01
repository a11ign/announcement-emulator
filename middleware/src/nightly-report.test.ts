import assert from "node:assert/strict";
import { test } from "node:test";

import { nightOf, report } from "./nightly-report.ts";
import type { Night } from "./nightly-report.types.ts";
import { type Api, githubApi } from "./rerun-no-runner.ts";

const COMPARE = "https://github.com/a11ign/announcement-emulator/compare/0123456789abcdef...new";
const NIGHT: Night = { repository: "a11ign/announcement-emulator", workflow: "middleware-spike.yml", sha: "new", runUrl: "https://example.test/run/9", job: "trace (linux-x64)" };
const FAILED = "Nightly job failed: trace (linux-x64) of middleware-spike.yml, https://example.test/run/9";
const merge = (number: number) => ({ commit: { message: `Merge pull request #${number} from a11ign/b\n\nfix: change ${number}` } });

/** GitHub, with the last green night at `green` and `commits` since it, oldest first. */
function github(green: string[], commits: ReturnType<typeof merge>[]): Api {
  const get = async (path: string) => {
    if (path === "/actions/workflows/middleware-spike.yml/runs?event=schedule&status=success&per_page=1") return { workflow_runs: green.map((head) => ({ head_sha: head })) };
    const page = Number(/^\/compare\/0123456789abcdef\.\.\.new\?per_page=100&page=(\d+)$/.exec(path)?.[1] ?? assert.fail(path));
    return { commits: commits.slice((page - 1) * 100, page * 100) };
  };
  return { get, post: async () => assert.fail("a report writes nothing") };
}

test("the job is named, then every pull request merged since the last green night, newest first, with the newest three titles", async () => {
  const commits = [merge(1), { commit: { message: "fix: a commit of a pull request" } }, merge(2), merge(3), merge(4)];
  assert.deepEqual(await report(github(["0123456789abcdef"], commits), NIGHT), [
    FAILED,
    `Failed since the last green night 01234567 (${COMPARE}), merged: #4 #3 #2 #1`,
    "Failed after #4: fix: change 4",
    "Failed after #3: fix: change 3",
    "Failed after #2: fix: change 2",
  ]);
});

test("a night with nothing merged, and one with no green night before it, say so", async () => {
  assert.deepEqual(await report(github(["0123456789abcdef"], []), NIGHT), [FAILED, `Failed with no pull request merged since the last green night 01234567 (${COMPARE}).`]);
  assert.deepEqual(await report(github([], []), NIGHT), [FAILED, "Failed, and no green night is on record to compare with."]);
});

test("the job is still named when what merged cannot be read", async () => {
  const refusing = (async () => new Response("no", { status: 403 })) as typeof fetch;
  const lines = await report(githubApi(NIGHT.repository, "token", refusing), NIGHT);
  assert.equal(lines[0], FAILED);
  assert.match(lines[1] ?? "", /^Failed to read what merged since the last green night: .*403/);
});

test("every line is one the board quotes as an error line, and there are no more than the five it quotes", async () => {
  const lines = await report(github(["0123456789abcdef"], [merge(1), merge(2), merge(3), merge(4)]), NIGHT);
  assert.ok(lines.length <= 5);
  assert.ok(lines.every((line) => /fail/i.test(line)));
});

test("a pull request merged after more commits than one answer holds is still listed", async () => {
  const commits = Array.from({ length: 260 }, (_, index) => merge(index + 1));
  const lines = await report(github(["0123456789abcdef"], commits), NIGHT);
  assert.match(lines[1] ?? "", /merged: #260 #259 .* #1$/);
});

test("the job, the workflow's file and the run are read from the variables of a run", () => {
  const environment = { GITHUB_REPOSITORY: "o/r", GITHUB_WORKFLOW_REF: "o/r/.github/workflows/spike.yml@refs/heads/main", GITHUB_SHA: "abc", GITHUB_RUN_ID: "7", NIGHTLY_JOB: "demo (linux)" };
  assert.deepEqual(nightOf(environment), { repository: "o/r", workflow: "spike.yml", sha: "abc", runUrl: "https://github.com/o/r/actions/runs/7", job: "demo (linux)" });
});
