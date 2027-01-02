import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { type Api, githubApi, RERUN_PATH, sweep, WAITS, withRunsKept } from "./rerun-no-runner.ts";
import type { Fake, FakeOver, Fixtures, Recorded, WithBody } from "./rerun-no-runner.types.ts";

const fixtures = JSON.parse(readFileSync(new URL("rerun-no-runner.fixtures.json", import.meta.url), "utf8")) as Fixtures;
const recorded = (name: "noRunner" | "realFailure" | "mixed"): Recorded => structuredClone(fixtures[name]);

/** When the job without a runner was given up on, in run 51062588657's first attempt. */
const GIVEN_UP = Date.parse("2026-12-22T13:09:27Z");
const after = (minutes: number) => new Date(GIVEN_UP + minutes * 60_000);
const LATER = after(120);

/** GitHub as far as a sweep asks it, answering from recorded runs. Every write is kept, and a posted comment is there for the next read. */
function fake(runs: Recorded[], over: FakeOver = {}): Fake {
  const reads: string[] = [], writes: Fake["writes"] = [], comments = [...(over.comments ?? [])];
  const byId = (id: string) => runs.find((r) => String(r.run.id) === id) ?? assert.fail(`no run ${id}`);
  const answer = (path: string): unknown => {
    const [route, query = ""] = path.split("?") as [string, string?];
    if (/^\/actions\/workflows\/\d+\/runs$/.test(route)) return { workflow_runs: [...(over.later ?? []), ...runs.map((r) => r.run)] };
    if (route === "/actions/runs") return { workflow_runs: runs.map((r) => r.run) };
    let at: RegExpExecArray | null;
    if ((at = /^\/actions\/runs\/(\d+)$/.exec(route))) return { ...byId(at[1]!).run, ...over.current };
    if ((at = /^\/actions\/runs\/(\d+)\/attempts\/\d+\/jobs$/.exec(route))) {
      if (Number(at[1]) === over.broken) throw new Error("GET jobs: 502");
      return { jobs: byId(at[1]!).jobs };
    }
    if ((at = /^\/check-runs\/(\d+)\/annotations$/.exec(route))) return runs.map((r) => r.annotations[at![1]!]).find(Boolean) ?? [];
    if (route === "/pulls") {
      const branch = new URLSearchParams(query).get("head")!.replace(/^[^:]+:/, "");
      return runs.find((r) => r.run.head_branch === branch)!.pulls;
    }
    if (/^\/issues\/\d+\/comments$/.test(route)) return comments;
    return assert.fail(`unexpected GET ${path}`);
  };
  const api: Api = {
    get: async (path) => { reads.push(path); return answer(path); },
    post: async (path, body) => {
      writes.push({ path, body });
      if (path.endsWith("/comments")) comments.push({ body: (body as WithBody).body, user: { login: "github-actions[bot]" } });
    },
  };
  return { api, reads, writes, comments };
}

const atAttempt = (attempt: number) => {
  const one = recorded("noRunner");
  one.run.run_attempt = attempt;
  return one;
};
const RERUN = "/actions/runs/51062588657/rerun-failed-jobs";
const said = (github: Fake) => github.writes.map((w) => (w.body as WithBody).body);

test("no runner: the failed jobs of run 51062588657 are rerun at once, and nothing is said", async () => {
  const github = fake([recorded("noRunner")]);
  const result = await sweep(github.api, after(0));
  assert.deepEqual(github.writes, [{ path: RERUN, body: undefined }]);
  assert.equal(result.failed, false);
  assert.match(result.lines.join("\n"), /run 51062588657\]\(.*\), attempt 1: rerun: rerun 1 of 6/);
});

test("HEY-680: the workflow's sweep names the run to rerun and posts no rerun, which its other job does", async () => {
  const github = fake([recorded("noRunner")]);
  const kept = withRunsKept(github.api, RERUN_PATH);
  await sweep(kept.api, after(0));
  assert.deepEqual([kept.runs, github.writes], [["51062588657"], []]);
});

test("HEY-680: in a run that was ended at its first failure, the `end-<job>` that failed is not a job that really failed", async () => {
  const one = recorded("noRunner");
  one.jobs.push({ id: 1, name: "end-bundle", conclusion: "failure", runner_id: 7, labels: ["ubuntu-latest"], completed_at: "2026-12-22T13:00:00Z" });
  const github = fake([one]);
  await sweep(github.api, after(0));
  assert.deepEqual(github.writes, [{ path: RERUN, body: undefined }]);
});

test("a real failure is not rerun: a failed macOS job that carries the capacity notice only", async () => {
  const github = fake([recorded("realFailure")]);
  const result = await sweep(github.api, LATER);
  assert.deepEqual(github.writes, []);
  assert.match(result.lines[0]!, /ignore: no macOS job was left without a runner/);
});

test("both in one run: nothing is rerun, and the pull request is told once which job really failed", async () => {
  const github = fake([recorded("mixed")]);
  await sweep(github.api, LATER);
  await sweep(github.api, LATER);
  assert.deepEqual(github.writes.map((w) => w.path), ["/issues/213/comments"]);
  assert.match(said(github)[0]!, /^<!-- rerun-no-runner run=50926347603 kind=mixed -->\n/);
  assert.match(said(github)[0]!, /no runner for `demo \(darwin-arm64.*but `transcripts \(linux-x64, ubuntu-latest\)` really failed, so nothing was rerun/);
});

/** Run 51062588657 with its macOS job under another name, beside a Linux job that really failed. */
const besideAFailure = (name: string) => {
  const one = recorded("noRunner");
  for (const job of one.jobs.filter((j) => j.runner_id === 0)) job.name = name;
  one.jobs.push({ id: 1, name: "trace (linux-x64, ubuntu-latest, --with-deps)", conclusion: "failure", runner_id: 7, labels: ["ubuntu-latest"], completed_at: "2026-12-22T13:00:00Z" });
  return one;
};

test("A11-836: a macOS `trace` or `bundle` of middleware-spike without a runner is rerun beside a real failure, because its list is what fixes it", async () => {
  for (const name of ["trace (darwin-arm64, macos-latest)", "bundle (darwin-arm64, macos-latest)"]) {
    const github = fake([besideAFailure(name)]);
    await sweep(github.api, LATER);
    assert.deepEqual(github.writes.map((w) => w.path), [RERUN], name);
  }
});

test("A11-836: any other macOS job without a runner beside a real failure is still not rerun, nor a `trace` of another workflow", async () => {
  const elsewhere = besideAFailure("trace (darwin-arm64, macos-latest)");
  elsewhere.run.path = ".github/workflows/production-exam.yml";
  for (const one of [besideAFailure("demo (darwin-arm64, macos-latest, 1.64.1)"), besideAFailure("transcripts (darwin-arm64, macos-latest)"), elsewhere]) {
    const github = fake([one]);
    await sweep(github.api, LATER);
    assert.deepEqual(github.writes.map((w) => w.path), ["/issues/223/comments"]);
  }
});

test("a superseded head is left alone: a newer head, and a closed pull request", async () => {
  for (const pull of [{ state: "open", head: { sha: "0".repeat(40) } }, { state: "closed", head: { sha: recorded("noRunner").run.head_sha } }]) {
    const one = recorded("noRunner");
    one.pulls = [{ number: 223, ...pull }];
    const github = fake([one]);
    const result = await sweep(github.api, LATER);
    assert.deepEqual(github.writes, [], pull.state);
    assert.match(result.lines[0]!, /leave: its pull request is closed or has a newer head/);
  }
});

test("the last try: the sixth rerun is made after its wait", async () => {
  const github = fake([atAttempt(6)]);
  await sweep(github.api, after(60));
  assert.deepEqual(github.writes.map((w) => w.path), [RERUN]);
});

test("after the last try it says so once on the pull request, and reruns no more", async () => {
  const github = fake([atAttempt(7)]);
  await sweep(github.api, LATER);
  await sweep(github.api, LATER);
  assert.deepEqual(github.writes.map((w) => w.path), ["/issues/223/comments"]);
  assert.match(said(github)[0]!, /kind=gave-up -->\n.*after 6 reruns\..*a person can still rerun/);
});

test("six tries are spaced at once, 15, 30, 60, 60 and 60 minutes", async () => {
  assert.deepEqual(WAITS, [0, 15, 30, 60, 60, 60]);
  for (const [made, wait] of WAITS.entries()) {
    const early = fake([atAttempt(made + 1)]), due = fake([atAttempt(made + 1)]);
    const result = await sweep(early.api, new Date(after(wait).getTime() - 1));
    await sweep(due.api, after(wait));
    assert.deepEqual(early.writes, [], `rerun ${made + 1} before its wait`);
    assert.match(result.lines[0]!, /: wait: /);
    assert.deepEqual(due.writes.map((w) => w.path), [RERUN], `rerun ${made + 1} after ${wait} minutes`);
  }
});

test("a job cancelled by a newer run is not one without a runner", async () => {
  const one = recorded("noRunner");
  const { job, annotations } = fixtures.cancelledByNewerRun;
  one.jobs = [job];
  one.annotations = { [job.id]: annotations };
  const github = fake([one]);
  await sweep(github.api, LATER);
  assert.deepEqual(github.writes, []);
});

test("a job without a runner beside one cancelled for another reason: no rerun and no comment", async () => {
  const one = recorded("noRunner");
  const { job, annotations } = fixtures.cancelledByNewerRun;
  one.jobs.push(job);
  one.annotations[job.id] = annotations;
  const github = fake([one]);
  const result = await sweep(github.api, LATER);
  assert.deepEqual(github.writes, []);
  assert.match(result.lines[0]!, /leave: .* was cancelled for another reason/);
});

test("only a macOS job starts a rerun: a Linux job without a runner does not", async () => {
  const one = recorded("noRunner");
  for (const job of one.jobs.filter((j) => j.runner_id === 0)) job.labels = ["ubuntu-latest"];
  const github = fake([one]);
  await sweep(github.api, LATER);
  assert.deepEqual(github.writes, []);
});

test("a run with no pull request is rerun, and its last try is written in the summary only", async () => {
  const nightly = (attempt: number) => ({ ...atAttempt(attempt), pulls: [] });
  const first = fake([nightly(1)]), last = fake([nightly(7)]);
  await sweep(first.api, LATER);
  const result = await sweep(last.api, LATER);
  assert.deepEqual(first.writes.map((w) => w.path), [RERUN]);
  assert.deepEqual(last.writes, []);
  assert.match(result.lines[0]!, /no open pull request to say it on: no runner for/);
});

test("runs that passed are not looked at", async () => {
  const one = recorded("noRunner");
  one.run.conclusion = "success";
  const github = fake([one]);
  assert.deepEqual((await sweep(github.api, LATER)).lines, []);
  assert.equal(github.reads.length, 1);
  assert.deepEqual(github.writes, []);
});

/** Run 51062588657 as one of release.yml's nights. */
const releaseNight = () => {
  const one = recorded("noRunner");
  Object.assign(one.run, { path: ".github/workflows/release.yml@refs/heads/main", event: "schedule" });
  return one;
};

test("A11-1263: in release.yml's night, the spike's macOS `trace` without a runner is rerun beside a real failure, as it is in the spike's own run", async () => {
  const one = besideAFailure("spike / trace (darwin-arm64, macos-latest)");
  Object.assign(one.run, { path: ".github/workflows/release.yml@refs/heads/main", event: "schedule" });
  const github = fake([one]);
  await sweep(github.api, LATER);
  assert.deepEqual(github.writes.map((w) => w.path), [RERUN]);
});

test("A11-1263: only release.yml's jobs under `spike` make a keep list: nothing is rerun beside a real failure for another job or another workflow", async () => {
  const others = [["release.yml", "other / trace (darwin-arm64, macos-latest)"], ["release-dry-run.yml", "spike / trace (darwin-arm64, macos-latest)"]] as const;
  const writes = await Promise.all(others.map(async ([file, name]) => {
    const one = besideAFailure(name);
    Object.assign(one.run, { path: `.github/workflows/${file}`, event: "schedule" });
    const github = fake([one]);
    await sweep(github.api, LATER);
    return github.writes.map((w) => w.path);
  }));
  assert.deepEqual(writes.flat().filter((path) => path === RERUN), []);
});

test("A11-1263: a night's run of release.yml is rerun, unless any later night stands after it, so that an older commit is not released after a newer one", async () => {
  const alone = fake([releaseNight()]);
  await sweep(alone.api, LATER);
  assert.deepEqual(alone.writes.map((w) => w.path), [RERUN]);
  const { run } = releaseNight();
  const passed = fake([releaseNight()], { later: [{ ...run, id: run.id + 1, head_sha: "a-newer-commit", conclusion: "success" }] });
  const { lines } = await sweep(passed.api, LATER);
  assert.match(lines.join("\n"), /not rerun: a later run of this workflow/);
  assert.deepEqual(passed.writes, []);
});

test("the sweep asks for the completed runs of the last 24 hours", async () => {
  const github = fake([]);
  await sweep(github.api, new Date("2026-12-22T14:00:00Z"));
  assert.match(decodeURIComponent(github.reads[0]!), /^\/actions\/runs\?status=completed&created=>=2026-12-21T14:00:00\.000Z&per_page=100&page=1$/);
});

test("a full page of runs is followed by the next", async () => {
  const pages: string[] = [];
  const passed = Array.from({ length: 100 }, () => ({ conclusion: "success", path: "x" }));
  const api: Api = { get: async (path) => { pages.push(path); return { workflow_runs: pages.length === 1 ? passed : [] }; }, post: async () => assert.fail() };
  await sweep(api, LATER);
  assert.deepEqual(pages.map((p) => p.slice(p.lastIndexOf("&") + 1)), ["page=1", "page=2"]);
});

test("a run that was rerun while the sweep read it is not rerun again", async () => {
  for (const current of [{ run_attempt: 2 }, { status: "queued" }]) {
    const github = fake([recorded("noRunner")], { current });
    await sweep(github.api, LATER);
    assert.deepEqual(github.writes, []);
  }
});

test("a merge queue's run is left alone, though no pull request has its branch as head", async () => {
  const one = recorded("noRunner");
  one.run.head_branch = "gh-readonly-queue/main/pr-208-30bff";
  one.pulls = [];
  const github = fake([one]);
  const result = await sweep(github.api, LATER);
  assert.deepEqual(github.writes, []);
  assert.match(result.lines[0]!, /leave: it is a merge queue's run/);
});

test("a run is not rerun over a later run that replaces it or that the rerun could cancel", async () => {
  const { id, head_sha } = recorded("noRunner").run;
  for (const later of [{ id: id + 1, head_sha, status: "completed" }, { id: id + 1, head_sha: "1".repeat(40), status: "in_progress" }]) {
    const github = fake([recorded("noRunner")], { later: [later] });
    const result = await sweep(github.api, LATER);
    assert.deepEqual(github.writes, [], later.status);
    assert.match(result.lines[0]!, /not rerun: a later run/);
  }
});

test("a later run of another commit that has finished, and an earlier run of this one, do not stand in the way", async () => {
  const { id, head_sha, workflow_id, event, head_branch } = recorded("noRunner").run;
  const github = fake([recorded("noRunner")], { later: [{ id: id + 1, head_sha: "1".repeat(40), status: "completed" }, { id: id - 1, head_sha, status: "in_progress" }] });
  await sweep(github.api, LATER);
  assert.deepEqual(github.writes.map((w) => w.path), [RERUN]);
  assert.ok(github.reads.includes(`/actions/workflows/${workflow_id}/runs?branch=${encodeURIComponent(head_branch)}&event=${event}&per_page=100`));
});

test("a marker in somebody else's comment does not count as said", async () => {
  const github = fake([recorded("mixed")], { comments: [{ body: "<!-- rerun-no-runner run=50926347603 kind=mixed -->", user: { login: "someone" } }] });
  await sweep(github.api, LATER);
  assert.equal(github.writes.length, 1);
});

test("one run's API error is reported and does not stop the next", async () => {
  const github = fake([recorded("mixed"), recorded("noRunner")], { broken: 50_926_347_603 });
  const result = await sweep(github.api, LATER);
  assert.equal(result.failed, true);
  assert.match(result.lines[0]!, /ERROR GET jobs: 502/);
  assert.deepEqual(github.writes.map((w) => w.path), [RERUN]);
});

test("--dry-run makes the same decisions and writes nothing", async () => {
  const github = fake([recorded("noRunner"), recorded("mixed")]);
  const result = await sweep(github.api, LATER, true);
  assert.deepEqual(github.writes, []);
  assert.match(result.lines[0]!, /would rerun: rerun 1 of 6/);
  assert.match(result.lines[1]!, /would say it on #213/);
});

test("the API client sends the token to the repository's path, and an answer that is not a success is an error", async () => {
  const asked: [string, RequestInit][] = [];
  const api = githubApi("o/r", "t0ken", (async (url: string, init: RequestInit) => {
    asked.push([url, init]);
    return new Response(url.endsWith("/no") ? "Not Found" : '{"a":1}', { status: url.endsWith("/no") ? 404 : 200 });
  }) as typeof fetch);
  assert.deepEqual(await api.get("/yes"), { a: 1 });
  await api.post("/yes", { body: "hi" });
  await assert.rejects(api.get("/no"), /GET \/no: 404 Not Found/);
  assert.deepEqual(asked.map(([url, init]) => [url, init.method, init.body]).slice(0, 2), [["https://api.github.com/repos/o/r/yes", "GET", undefined], ["https://api.github.com/repos/o/r/yes", "POST", '{"body":"hi"}']]);
  assert.equal((asked[0]![1].headers as Record<string, string>).authorization, "Bearer t0ken");
});

test("run as a script, it refuses to start without a repository and a token", () => {
  const script = fileURLToPath(new URL("rerun-no-runner.ts", import.meta.url));
  assert.throws(() => execFileSync(process.execPath, [script], { env: {}, stdio: "pipe" }), /GITHUB_REPOSITORY and GITHUB_TOKEN are needed/);
});
