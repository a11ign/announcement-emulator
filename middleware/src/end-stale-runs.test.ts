import assert from "node:assert/strict";
import { test } from "node:test";

import { CANCEL_PATH, githubWithQueue, sweep } from "./end-stale-runs.ts";
import type { Asked, Entry, Fake, FakeState, Pull, Recorder, Run } from "./end-stale-runs.types.ts";
import { withRunsKept } from "./rerun-no-runner.ts";

const NOW = new Date("2027-01-01T15:00:00Z");
const ago = (minutes: number) => new Date(NOW.getTime() - minutes * 60_000).toISOString();
const REPOSITORY = "a11ign/announcement-emulator";
const CI = ".github/workflows/ci.yml";

const run = (id: number, over: Partial<Run>): Run => ({
  id, name: "ci", path: CI, event: "pull_request", head_sha: `sha${id}`, head_branch: "feature",
  head_repository: { full_name: REPOSITORY, owner: { login: "a11ign" } }, created_at: ago(30), run_started_at: ago(30), html_url: `https://example.test/${id}`, ...over,
});
const queueRun = (id: number, number: number, over: Partial<Run> = {}) => run(id, { event: "merge_group", head_branch: `gh-readonly-queue/main/pr-${number}-0a1b`, ...over });
const entry = (number: number, oid: string | null): Entry => ({ headCommit: oid ? { oid } : null, pullRequest: { number } });
const pull = (over: Partial<Pull> = {}): Pull => ({ created_at: ago(60), state: "open", closed_at: null, head: { ref: "feature", repo: { full_name: REPOSITORY } }, ...over });

/** The runs a sweep of `state` ends. */
async function ended(state: FakeState): Promise<number[]> {
  const { github, cancelled } = fake(state);
  const { failed } = await sweep(github, NOW);
  assert.equal(failed, false);
  return cancelled;
}

/** A sweep of a queue run and a pull request's run, both stale, with `over`: it fails with `expected` and ends neither. */
async function assertEndsNothing(over: Partial<FakeState>, expected: RegExp): Promise<void> {
  const { github, cancelled } = fake({ runs: [queueRun(1, 541), run(2, {})], ...over });
  await assert.rejects(sweep(github, NOW), expected);
  assert.deepEqual(cancelled, []);
}

/** GitHub as far as a sweep asks it, answering from `state`. A run is listed under the status `in_progress`. */
function fake(state: FakeState): Fake {
  const cancelled: number[] = [], reads: string[] = [];
  const read = (what: string) => {
    reads.push(what);
    if (state.broken?.test(what)) throw new Error(`GET ${what}: 502 `);
  };
  const github: Fake["github"] = {
    get: async (path) => { read(path); return listed(state, path); },
    mergeQueue: async (branch) => { read(`queue of ${branch}`); return state.queueAnswer ?? queueOf(state.entries ?? []); },
    post: async (path) => {
      const id = Number(/^\/actions\/runs\/(\d+)\/cancel$/.exec(path)?.[1]);
      if (state.refused?.id === id) throw new Error(state.refused.message);
      cancelled.push(id);
    },
  };
  return { github, cancelled, reads };
}

/** The answer to a read of `path`, from `runs` and `pulls`. */
function listed({ runs, pulls = [] }: FakeState, path: string): unknown {
  if (path.startsWith("/pulls?state=all&head=")) return pulls;
  assert.match(path, /^\/actions\/runs\?status=/);
  return { workflow_runs: path.includes("status=in_progress&") ? runs : [] };
}

const WHOLE = { hasNextPage: false };

/** GraphQL's answer for a queue that holds `nodes`, on a first page that says `pageInfo`. */
function queueOf(nodes: Entry[], pageInfo = WHOLE) {
  return { data: { repository: { mergeQueue: { entries: { pageInfo, nodes } } } } };
}

/** A `fetch` that answers each request with the next of `statuses`, and keeps what was asked. */
function recorder(statuses: number[]): Recorder {
  const asked: Asked[] = [];
  const request = (async (url: string, init: RequestInit) => {
    asked.push({ url, body: init.body as string });
    return new Response("{}", { status: statuses[asked.length - 1] });
  }) as typeof fetch;
  return { asked, request };
}

test("HEY-680: the workflow's sweep names the runs to end and cancels none, which its other job does", async () => {
  const { github, cancelled } = fake({ runs: [queueRun(1, 541), queueRun(2, 533)] });
  const kept = withRunsKept(github, CANCEL_PATH);
  await sweep({ ...github, ...kept.api }, NOW);
  assert.deepEqual([kept.runs, cancelled], [["1", "2"], []]);
});

test("a queue run is kept while its commit is an entry, and ended once its entry left or was built again", async () => {
  const runs = [queueRun(1, 541), queueRun(2, 533), queueRun(3, 534), queueRun(4, 534, { head_sha: "older" })];
  assert.deepEqual(await ended({ runs, entries: [entry(541, "sha1"), entry(534, "sha3")] }), [2, 4]);
});

test("an empty queue ends every queue run", async () => {
  assert.deepEqual(await ended({ runs: [queueRun(1, 541), queueRun(2, 533)] }), [1, 2]);
});

test("an entry that has no commit yet keeps the runs of its pull request, and no other", async () => {
  assert.deepEqual(await ended({ runs: [queueRun(1, 541), queueRun(2, 533)], entries: [entry(541, null)] }), [2]);
});

test("a run younger than two minutes is left, and one of two minutes is not", async () => {
  const runs = [queueRun(1, 541, { created_at: ago(1.9) }), queueRun(2, 533, { created_at: ago(2) })];
  assert.deepEqual(await ended({ runs }), [2]);
});

test("the run of an open pull request is kept, and of a merged or closed one ended, in each of the three workflows", async () => {
  const runs = [run(1, {}), run(2, { path: ".github/workflows/middleware-spike.yml" }), run(3, { path: ".github/workflows/release-dry-run.yml@refs/pull/1/merge" })];
  assert.deepEqual(await ended({ runs, pulls: [pull()] }), []);
  assert.deepEqual(await ended({ runs }), [1, 2, 3]);
});

test("an open pull request of another repository or branch does not keep a run", async () => {
  const heads: Pull["head"][] = [{ ref: "feature", repo: { full_name: "someone/fork" } }, { ref: "other", repo: { full_name: REPOSITORY } }, { ref: "feature", repo: null }];
  const others = heads.map((head) => pull({ head }));
  assert.deepEqual(await ended({ runs: [run(1, {})], pulls: others }), [1]);
});

test("a branch used again: the run of the earlier pull request is ended, and the open one's is kept", async () => {
  const runs = [run(1, { created_at: ago(90) }), run(2, { created_at: ago(30) })];
  const reopened = pull({ created_at: ago(60) });
  assert.deepEqual(await ended({ runs, pulls: [reopened] }), [1]);
});

test("runs of other events and of other workflows are never looked at, and a run whose repository is gone is left", async () => {
  const runs = [
    run(1, { event: "schedule" }), run(2, { event: "workflow_dispatch" }), run(3, { event: "push", path: ".github/workflows/release.yml" }),
    run(4, { path: ".github/workflows/auto-arm.yml" }), run(5, { head_repository: null }),
  ];
  const { github, cancelled, reads } = fake({ runs });
  await sweep(github, NOW);
  assert.deepEqual(cancelled, []);
  assert.ok(reads.every((read) => read.startsWith("/actions/runs?")), reads.join(", "));
});

test("every unfinished status is read, and the runs before the queue and the pull requests", async () => {
  const { github, reads } = fake({ runs: [queueRun(1, 541), run(2, {})] });
  await sweep(github, NOW);
  const asked = reads.map((read) => /status=(\w+)/.exec(read)?.[1] ?? read.split("?", 1)[0]);
  assert.deepEqual(asked, ["requested", "pending", "waiting", "queued", "in_progress", "queue of main", "/pulls"]);
});

test("a read that fails ends no run", async () => {
  for (const broken of [/status=queued/, /^queue of/, /^\/pulls/]) await assertEndsNothing({ broken }, /502/);
});

test("an answer that does not hold the whole queue ends no run", async () => {
  const noQueue = { data: { repository: { mergeQueue: null } } };
  const partial = { ...queueOf([]), errors: [{ message: "part" }] };
  const longer = queueOf([], { hasNextPage: true });
  for (const queueAnswer of [noQueue, { errors: [{ message: "no" }] }, partial, longer]) await assertEndsNothing({ queueAnswer }, /merge queue of main/);
});

test("a dry run says what it would end, and ends nothing", async () => {
  const { github, cancelled } = fake({ runs: [run(1, {})] });
  const { lines } = await sweep(github, NOW, { dryRun: true });
  assert.deepEqual(cancelled, []);
  assert.deepEqual(lines, ["- [ci run 1](https://example.test/1): would end: its pull request has merged or closed"]);
});

test("a run that finished meanwhile is no error; another refusal is reported, turns the sweep red, and does not stop the others", async () => {
  const runs = [run(1, {}), run(2, {})];
  const finished = fake({ runs, refused: { id: 1, message: "POST /actions/runs/1/cancel: 409 Cannot cancel" } });
  const quiet = await sweep(finished.github, NOW);
  assert.equal(quiet.failed, false);
  assert.match(quiet.lines[0] ?? "", /had already finished/);
  const forbidden = fake({ runs, refused: { id: 1, message: "POST /actions/runs/1/cancel: 403 no" } });
  const red = await sweep(forbidden.github, NOW);
  assert.equal(red.failed, true);
  assert.match(red.lines[0] ?? "", /ERROR .*403/);
  assert.deepEqual(forbidden.cancelled, [2]);
});

test("the queue is asked of GraphQL for the repository and the branch, and an answer that is not a success is an error", async () => {
  const { asked, request } = recorder([200, 502]);
  const github = githubWithQueue(REPOSITORY, "token", request);
  await github.mergeQueue("main");
  assert.equal(asked[0]?.url, "https://api.github.com/graphql");
  const { variables } = JSON.parse(asked[0]?.body ?? "{}") as Record<string, unknown>;
  assert.deepEqual(variables, { owner: "a11ign", name: "announcement-emulator", branch: "main" });
  await assert.rejects(github.mergeQueue("main"), /502/);
});

test("a run somebody started again after its pull request closed is kept, and one that was running at the close is ended", async () => {
  const runs = [run(1, { run_started_at: ago(5) }), run(2, { run_started_at: ago(20) })];
  const closed = pull({ state: "closed", closed_at: ago(10) });
  assert.deepEqual(await ended({ runs, pulls: [closed] }), [2]);
});
