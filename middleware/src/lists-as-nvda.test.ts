import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Page } from "@playwright/test";
import { ANSWER_MS, readListsAsNvda } from "./lists-as-nvda.ts";
import { RUN_ENV } from "./run.ts";

/** A page that keeps what was run in it. `bound` is whether the runtime's `__ae` binding is there, and the one frame's scripts give `undefined`. */
function fakePage(bound: boolean) {
  const ran: unknown[] = [];
  const evaluate = async (script: unknown) => { ran.push(script); return ran.length === 1 ? bound : undefined; };
  const frame = { evaluate: async (script: unknown) => { ran.push(script); } };
  return { page: { evaluate, frames: () => [frame] } as unknown as Page, ran };
}

async function called(run: Record<string, unknown>, bound: boolean) {
  const before = process.env[RUN_ENV];
  process.env[RUN_ENV] = JSON.stringify(run);
  const { page, ran } = fakePage(bound);
  try { await readListsAsNvda(page); }
  finally { if (before === undefined) delete process.env[RUN_ENV]; else process.env[RUN_ENV] = before; }
  return ran.length;
}

test("with the option off the call runs nothing in the page (A11-1127)", async () => {
  assert.equal(await called({}, true), 0);
  assert.equal(await called({ scrollAsNvda: false }, true), 0);
});

test("on a page the runtime has no binding in, the call asks that and does nothing else (A11-1127)", async () => {
  assert.equal(await called({ scrollAsNvda: true }, false), 1);
});

interface Word { id?: string; atWork?: number; done?: boolean; n?: number; uid?: number }

/** A page whose runtime gives `words`, one to each wait, `every` ms of the mocked clock after it begins; a wait after the last is never answered. `said` is what the call told the runtime. */
function answeringPage(words: Word[], every: number, still = true) {
  const said: Record<string, unknown>[] = [];
  const asked: unknown[] = [];
  const later = <T>(value: T) => new Promise<T>((resolve) => { setTimeout(() => resolve(value), every); });
  // one box that moved, in a frame that holds no other: what `scrollToAsNvda` asks of an element
  const owner = { evaluateHandle: async () => ({ dispose: async () => {} }), parentFrame: () => null };
  const document = () => ({ __ae: (message: string) => { said.push(JSON.parse(message) as Record<string, unknown>); } });
  let current = document();
  const element = { asElement: () => element, ownerFrame: async () => owner, evaluate: async () => ({ left: null, moved: true }) };
  const frame = {
    evaluate: async (script: unknown) => (String(script).startsWith("function untilStill") ? (still ? undefined : new Promise(() => {})) : true),
    evaluateHandle: async () => element,
  };
  const evaluate = async (script: unknown, arg?: unknown) => {
    if (typeof script !== "function") return true;
    if (script.name.startsWith("next")) {
      asked.push(arg);
      const word = words.shift();
      return word ? later(word) : new Promise(() => {});
    }
    if (typeof arg === "object" && arg !== null && "e" in arg) inDocument(script as (arg: unknown) => void, arg, current);
    return true;
  };
  const waitForTimeout = (ms: number) => new Promise<void>((resolve) => { setTimeout(resolve, ms); });
  return { page: { evaluate, waitForTimeout, frames: () => [frame] } as unknown as Page, said, asked, navigate: () => { current = document(); } };
}

/** Runs what the call evaluates in the page to say something, with `window` and `location` as that document's. */
function inDocument(script: (arg: unknown) => void, arg: unknown, window: object) {
  const globals = globalThis as unknown as { window?: object; location?: object };
  const before = { window: globals.window, location: globals.location };
  Object.assign(globals, { window, location: { href: "https://pages.test/" } });
  try { script(arg); }
  finally { Object.assign(globals, before); }
}

/** Runs the call against `page` to its end with every timer a thousand times quicker, so that the limits of minutes are met in milliseconds. */
async function ran(page: Page) {
  const before = process.env[RUN_ENV];
  const real = globalThis.setTimeout;
  process.env[RUN_ENV] = JSON.stringify({ scrollAsNvda: true });
  globalThis.setTimeout = ((done: () => void, ms = 0) => real(done, ms / 1000)) as typeof setTimeout;
  try { await readListsAsNvda(page); }
  finally {
    globalThis.setTimeout = real;
    if (before === undefined) delete process.env[RUN_ENV]; else process.env[RUN_ENV] = before;
  }
}

const events = (said: Record<string, unknown>[]) => said.map((message) => message.e);

test("a runtime that says it is at work is waited for past the limit of one answer, and `done` is not answered (A11-1155)", async () => {
  const words = [{ atWork: 1 }, { atWork: 2 }, { done: true }];
  const { page, said, asked } = answeringPage(words, ANSWER_MS * 0.6);
  await ran(page);
  assert.deepEqual(events(said), ["asked-lists"]);
  assert.deepEqual(asked.map((arg) => (arg as { atWork: number }).atWork), [0, 1, 2]);
});

test("a runtime that says nothing for the limit is left, and told so (A11-1155)", async () => {
  const { page, said } = answeringPage([], 0);
  await ran(page);
  assert.deepEqual(events(said), ["asked-lists", "asked-left"]);
});

test("a call that fails on its way tells the runtime that it has left (A11-1155)", async () => {
  const { page, said } = answeringPage([], 0);
  const evaluate = page.evaluate.bind(page) as (script: unknown, arg?: unknown) => Promise<unknown>;
  (page as { evaluate: unknown }).evaluate = async (script: unknown, arg?: unknown) => {
    if (typeof script === "function" && script.name.startsWith("next")) throw new Error("the context was destroyed");
    return evaluate(script, arg);
  };
  await ran(page);
  assert.deepEqual(events(said), ["asked-lists", "asked-left"]);
});

test("a call whose document has gone says nothing from the new one (A11-1155)", async () => {
  const { page, said, navigate } = answeringPage([], 0);
  const evaluate = page.evaluate.bind(page) as (script: unknown, arg?: unknown) => Promise<unknown>;
  (page as { evaluate: unknown }).evaluate = async (script: unknown, arg?: unknown) => {
    if (typeof script === "function" && script.name.startsWith("next")) {
      navigate();
      throw new Error("the context was destroyed");
    }
    return evaluate(script, arg);
  };
  await ran(page);
  assert.deepEqual(events(said), ["asked-lists"]);
});

test("what the runtime says in the page is what the waiting call hears (A11-1155)", async () => {
  const source = readFileSync(new URL("../runtime/asked_page.py", import.meta.url), "utf8");
  const said = (name: string, message: object) => new RegExp(`^${name} = '(.*)'$`, "m").exec(source)![1].replace("%s", JSON.stringify(message));
  for (const [name, message] of [["TELL_AT_WORK", { id: "a", atWork: 1 }], ["TELL", { id: "a", n: 1, uid: 7 }]] as const) {
    const { page, asked } = answeringPage([], 0);
    let waiting: ((arg: unknown) => Promise<unknown>) | undefined;
    const evaluate = page.evaluate.bind(page) as (script: unknown, arg?: unknown) => Promise<unknown>;
    (page as { evaluate: unknown }).evaluate = async (script: unknown, arg?: unknown) => {
      if (typeof script === "function" && script.name.startsWith("next")) waiting = script as typeof waiting;
      return evaluate(script, arg);
    };
    await ran(page);
    const window = {};
    let heard: Promise<unknown> | undefined;
    inDocument(() => { heard = waiting!({ ...(asked[0] as object), id: "a" }); new Function("window", said(name, message))(window); }, undefined, window);
    assert.deepEqual(await heard, message);
  }
});

test("each scroll says whether the page had stopped at the limit (A11-1155)", async () => {
  for (const still of [true, false]) {
    const { page, said } = answeringPage([{ n: 1, uid: 7 }, { done: true }], 0, still);
    await ran(page);
    assert.deepEqual(said.filter((message) => message.e === "asked-scrolled").map(({ n, uid, moved, still: stopped }) => ({ n, uid, moved, still: stopped })), [{ n: 1, uid: 7, moved: true, still }]);
  }
});

test("the sample suite's scroll is the package's, byte for byte (A11-1127)", () => {
  const read = (path: string) => readFileSync(new URL(path, import.meta.url));
  assert.ok(read("./scroll-as-nvda.ts").equals(read("../sample-suite/tests/corpus/scroll-as-nvda.ts")));
});
