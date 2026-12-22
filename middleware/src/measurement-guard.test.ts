import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { parse } from "yaml";

// A measurement belongs to a branch: merging its stamp, through the merge queue or to the default branch, must not run it again (A11-858). Each `reading` guard is evaluated, not matched as text, so wrong
// parentheses or operators fail here.

const WORKFLOWS = fileURLToPath(new URL("../../.github/workflows", import.meta.url));
const DEFAULT_BRANCH = "main";
const ORDINARY = "admin/a11-1-x";
const QUEUE = "gh-readonly-queue/main/pr-1-0123456789abcdef";

type Job = { if?: string; needs?: string | string[] };
type Workflow = { on?: { push?: { paths?: string[] } | null }; jobs?: Record<string, Job> };
type Run = { event: "push" | "workflow_dispatch"; branch: string; draft: boolean };
type Value = string | boolean;

const workflows = new Map(
  readdirSync(WORKFLOWS)
    .filter((file) => /\.ya?ml$/.test(file))
    .map((name) => [name, parse(readFileSync(join(WORKFLOWS, name), "utf8")) as Workflow]),
);
const measurements = [...workflows].filter(([, doc]) => doc.on?.push?.paths?.some((path) => path.startsWith("middleware/results/")));

const KNOWN = [
  "agreement-round.yml",
  "agreement-round-2.yml",
  "agreement-round-3.yml",
  "agreement-round-4.yml",
  "devtools-source-agreement.yml",
  "load-sweep-macos.yml",
  "playwright-versions-agreement.yml",
  "production-exam.yml",
  "tab-stops-macos.yml",
  "tree-source-agreement.yml",
];

/** The value of a GitHub `if:` expression, for the small part of the language the guards use. A name, a function or a character outside it is a failure and never a guess. */
function evaluate(expression: string, context: Record<string, string>): boolean {
  const pattern = /\s*(==|!=|&&|\|\||[!(),]|'[^']*'|[A-Za-z_][\w.-]*)/y;
  const tokens: string[] = [];
  while (pattern.lastIndex < expression.trimEnd().length) tokens.push(pattern.exec(expression)?.[1] ?? assert.fail(`cannot read the guard: ${expression}`));

  const take = (expected?: string): string => {
    const token = tokens.shift() ?? assert.fail(`the guard ends early: ${expression}`);
    if (expected !== undefined) assert.equal(token, expected, `in the guard ${expression}`);
    return token;
  };
  const primary = (): Value => {
    const token = take();
    if (token === "!") return !primary();
    if (token === "(") {
      const value = either();
      take(")");
      return value;
    }
    if (token === "startsWith") {
      take("(");
      const text = String(either());
      take(",");
      const prefix = String(either());
      take(")");
      return text.startsWith(prefix);
    }
    if (token.startsWith("'")) return token.slice(1, -1);
    return context[token] ?? assert.fail(`the guard names ${token}, which this test does not know: ${expression}`);
  };
  const comparison = (): Value => {
    const left = primary();
    if (tokens[0] !== "==" && tokens[0] !== "!=") return left;
    const equals = take() === "==";
    return (left === primary()) === equals;
  };
  const both = (): Value => {
    let value = comparison();
    while (tokens[0] === "&&") {
      take();
      const right = comparison();
      value = value && right;
    }
    return value;
  };
  const either = (): Value => {
    let value = both();
    while (tokens[0] === "||") {
      take();
      const right = both();
      value = value || right;
    }
    return value;
  };
  const result = either();
  assert.deepEqual(tokens, [], `the guard is not read to its end: ${expression}`);
  return Boolean(result);
}

/** Whether the `reading` job starts. A job with no `if:` always does. */
function reads(job: Job, run: Run): boolean {
  if (job.if === undefined) return true;
  return evaluate(job.if, {
    "github.event_name": run.event,
    "github.ref_name": run.branch,
    "github.event.repository.default_branch": DEFAULT_BRANCH,
    "needs.draft.outputs.draft": String(run.draft),
  });
}

const hasDraftJob = (job: Job): boolean => [job.needs ?? []].flat().includes("draft");

test("A11-858: every measurement workflow known today is among those found, so an empty search cannot pass", () => {
  const found = measurements.map(([name]) => name);
  assert.deepEqual(KNOWN.filter((name) => !found.includes(name)), []);
});

for (const [name, doc] of measurements) {
  const job = doc.jobs?.reading;

  test(`A11-858: ${name} reads on a push to an ordinary branch and on no push to a merge queue's branch or the default branch`, () => {
    assert.ok(job, `${name} has no reading job`);
    assert.equal(reads(job, { event: "push", branch: ORDINARY, draft: false }), true, "ordinary branch");
    assert.equal(reads(job, { event: "push", branch: QUEUE, draft: false }), false, "merge queue's branch");
    assert.equal(reads(job, { event: "push", branch: DEFAULT_BRANCH, draft: false }), false, "default branch");
    if (hasDraftJob(job)) assert.equal(reads(job, { event: "push", branch: ORDINARY, draft: true }), false, "draft pull request");
  });

  test(`A11-858: ${name} reads on every dispatch`, () => {
    assert.ok(job, `${name} has no reading job`);
    for (const branch of [ORDINARY, QUEUE, DEFAULT_BRANCH]) {
      for (const draft of [false, true]) assert.equal(reads(job, { event: "workflow_dispatch", branch, draft }), true, `${branch}, draft ${draft}`);
    }
  });
}
