import { test } from "node:test";
import assert from "node:assert/strict";
import type { Page } from "@playwright/test";
import { foresayListens, LISTENER_CAP_MS, MAX_OPENS, openPage } from "../sample-suite/tests/corpus/open.ts";
import { sentElements } from "../sample-suite/tests/corpus/settle.ts";

const CRASH = "page.goto: Page crashed";

/** What `openPage` watches a page by, of a page that makes no further navigation and is loaded. */
const atRest = {
  on() { return this; },
  off() { return this; },
  mainFrame: () => null,
  isClosed: () => false,
};

/** A context whose pages fail their `goto` with `failures`, in turn, and then load; `made` holds each page's history. */
function context(...failures: string[]) {
  const made: string[][] = [];
  const newPage = async (): Promise<Page> => {
    const did: string[] = [];
    made.push(did);
    return {
      ...atRest,
      evaluate: async () => true,
      context: () => ({ newPage }),
      viewportSize: () => ({ width: 800, height: 600 }),
      setViewportSize: async (size: { width: number; height: number }) => { did.push(`size ${size.width}x${size.height}`); },
      goto: async (address: string) => { did.push(`goto ${address}`); const failure = failures.shift(); if (failure) throw new Error(failure); },
      close: async () => { did.push("close"); },
      url: () => "http://x/page",
    } as unknown as Page;
  };
  return { made, newPage };
}

test("a page that loads is opened once, in the test's own page", async () => {
  const { made, newPage } = context();
  const first = await newPage();
  assert.deepEqual(await openPage(first, "/a"), { page: first, opens: 1 });
  assert.deepEqual(made, [["goto /a"]]);
});

test("a page that crashed the browser is closed and read in a new page of the test's size", async () => {
  const { made, newPage } = context(CRASH);
  const first = await newPage();
  const opened = await openPage(first, "/a");
  assert.equal(opened.opens, 2);
  assert.notEqual(opened.page, first);
  assert.deepEqual(made, [["goto /a", "close"], ["size 800x600", "goto /a"]]);
});

test(`a page that crashes ${MAX_OPENS} times fails the test`, async () => {
  const { made, newPage } = context(CRASH, CRASH, CRASH);
  await assert.rejects(openPage(await newPage(), "/a"), /Page crashed/);
  assert.equal(made.length, 3);
});

test("any other failure is not opened again", async () => {
  for (const failure of ["page.goto: Timeout 30000ms exceeded", "page.goto: net::ERR_CONNECTION_REFUSED"]) {
    const { made, newPage } = context(failure);
    await assert.rejects(openPage(await newPage(), "/a"), new RegExp(failure.slice(0, 20)));
    assert.equal(made.length, 1, failure);
  }
});

/** A page that loads with `response`, and whose parser gives 40 elements or refuses with `refusal`. */
function sent(response: unknown, refusal?: string): Page {
  return {
    ...atRest,
    context: () => ({}),
    viewportSize: () => null,
    url: () => "http://x/page",
    goto: async () => response,
    // with no argument it is asked whether it is loaded; with the sent HTML, how many elements that holds
    evaluate: async (_count: unknown, html?: string) => { if (html === undefined) return true; if (refusal) throw new Error(refusal); return 40; },
  } as unknown as Page;
}

/** What `work` said with `console.warn`, one line for each call. */
async function warnings(work: () => Promise<void>): Promise<string[]> {
  const said: string[] = [];
  const { warn } = console;
  console.warn = (line: string) => { said.push(line); };
  try { await work(); } finally { console.warn = warn; }
  return said;
}

const readable = { text: async () => "<p>sent</p>" };

test("the elements a page was sent with are left for the scroll pass, with nothing said", async () => {
  const page = sent(readable);
  const said = await warnings(async () => { await openPage(page, "/a"); });
  assert.equal(sentElements.get(page), 40);
  assert.deepEqual(said, []);
});

for (const [name, page, why] of [
  ["whose body cannot be read", sent({ text: async () => { throw new Error("body is gone"); } }), /body is gone/],
  ["that refuses the parser", sent(readable, "requires TrustedHTML"), /requires TrustedHTML/],
  ["that gave no response", sent(null), /there is no response/],
] as const) {
  test(`a page ${name} is opened, has no count, and the run says so`, async () => {
    const said = await warnings(async () => { assert.deepEqual(await openPage(page, "/a"), { page, opens: 1 }); });
    assert.equal(sentElements.has(page), false);
    assert.equal(said.length, 1);
    assert.match(said[0] ?? "", /http:\/\/x\/page .*not waited for/);
    assert.match(said[0] ?? "", why);
  });
}

test("a page is not at rest while a navigation of its main frame is under way, however long ago it was asked for", async () => {
  const frame = {};
  const heard = new Map<string, (event: unknown) => void>();
  const page = {
    ...sent(null),
    on(name: string, listener: (event: unknown) => void) { heard.set(name, listener); return this; },
    mainFrame: () => frame,
  } as unknown as Page;
  const request = { isNavigationRequest: () => true, frame: () => frame };
  let returned = false;

  await warnings(async () => {
    const done = openPage(page, "/a", { restMs: 50 }).then(() => { returned = true; });
    heard.get("request")?.(request);
    await new Promise((later) => setTimeout(later, 300));
    assert.equal(returned, false);
    heard.get("requestfinished")?.(request);
    await done;
  });

  assert.equal(returned, true);
});

/** A context whose pages have Foresay's listener once `arrives` settles; `did` holds what was asked of them, in order. */
function listened(arrives: () => Promise<void>, ...failures: string[]) {
  const did: string[] = [];
  const asked: (() => boolean)[] = [];
  const newPage = async (): Promise<Page> => ({
    ...atRest,
    evaluate: async () => true,
    context: () => ({ newPage }),
    viewportSize: () => null,
    goto: async () => { did.push("goto"); const failure = failures.shift(); if (failure) throw new Error(failure); },
    close: async () => { did.push("close"); },
    url: () => "about:blank",
    waitForFunction: async (listens: () => boolean, _arg: unknown, { timeout }: { timeout: number }) => { did.push(`waits ${timeout}`); asked.push(listens); await arrives(); did.push("listened"); },
  } as unknown as Page);
  return { did, newPage, asked };
}
const WAITS = `waits ${LISTENER_CAP_MS}`;

test("no address is opened before the page it is opened from has Foresay's listener (A11-1162)", async () => {
  let arrive!: () => void;
  const { did, newPage } = listened(() => new Promise((done) => { arrive = done; }));
  const opening = openPage(await newPage(), "/a", { waitForListener: true, restMs: 0 });
  await new Promise((later) => setTimeout(later, 100));
  assert.deepEqual(did, [WAITS]);
  arrive();
  await warnings(async () => { await opening; });
  assert.deepEqual(did, [WAITS, "listened", "goto"]);
});

test("where the listener does not come, that is said with the address, and the page is opened", async () => {
  const { did, newPage } = listened(async () => { throw new Error("page.waitForFunction: Timeout 7ms exceeded"); });
  const said = await warnings(async () => { await openPage(await newPage(), "/a", { waitForListener: true, listenerCapMs: 7, restMs: 0 }); });
  assert.deepEqual(did, ["waits 7", "goto"]);
  assert.match(said[0] ?? "", /listener was not there before \/a was opened \(7 ms at most\)/);
});

test("the new page after a crash is waited for too", async () => {
  const { did, newPage } = listened(async () => {}, CRASH);
  await warnings(async () => { await openPage(await newPage(), "/a", { waitForListener: true, restMs: 0 }); });
  assert.deepEqual(did, [WAITS, "listened", "goto", "close", WAITS, "listened", "goto"]);
});

test("a run with no Foresay waits for no listener", async () => {
  const { did, newPage } = listened(async () => {});
  await warnings(async () => { await openPage(await newPage(), "/a", { restMs: 0 }); });
  assert.deepEqual(did, ["goto"]);
});

test("only an agreement run with Foresay's reporter has a listener to wait for", () => {
  const agreement = { ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1" }, reporter = { ANNOUNCEMENT_EMULATOR_RUN: "{}" };
  assert.equal(foresayListens({ ...agreement, ...reporter }), true);
  for (const env of [agreement, reporter, {}]) assert.equal(foresayListens(env), false);
});

test("what is waited for in the page is the mark Foresay's listener sets", async () => {
  const { newPage, asked } = listened(async () => {});
  await warnings(async () => { await openPage(await newPage(), "/a", { waitForListener: true, restMs: 0 }); });
  const inPage = (window: object) => { Object.assign(globalThis, { window }); try { return asked[0]!(); } finally { delete (globalThis as { window?: object }).window; } };
  assert.deepEqual([inPage({ __aeKeys: true }), inPage({})], [true, false]);
});
