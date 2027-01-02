import assert from "node:assert/strict";
import { PassThrough } from "node:stream";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

import { parseEvent } from "../session/events.ts";
import type { IsMet, Running } from "./attach.test.types.ts";
import { attach } from "./attach.ts";
import type { Script } from "./connect.test.types.ts";
import { numbered, record, scope, standIn, WATCHED, watching } from "./stand-in-bundle.ts";
import { endpoint, listOf, page } from "./stand-in-endpoint.ts";

const BELL = String.fromCodePoint(7);
const SPOKEN = record("speech", { page: 0, cause: "focus", text: "Buy, button", utterances: ["Buy, button"] });
const LEFT_AS_THEY_WERE = /^foresay: detached: the browser, its profile, its tabs and the page are left as they were$/m;

/** What `attach` with `options` of the one page of a stand-in endpoint came to, its runtime that of `script`, ended by a Ctrl+C once it has said `heard` where that is given. */
async function attached(options: string[], script: Script = {}, heard?: RegExp) {
  using given = await endpoint();
  const run = running(["--cdp", given.url, ...options], script);
  if (heard) {
    await until(() => heard.test(run.out + run.err), String(heard));
    process.emit("SIGINT");
  }
  return { code: await run.code, out: run.out, err: run.err, stand: run.stand };
}

/** `attach` over `commandLine`, its runtime the stand-in of `script`, as it runs. */
function running(commandLine: string[], script: Script = {}): Running {
  const stand = standIn(script);
  const before = process.env.ANNOUNCEMENT_EMULATOR_BUNDLE;
  process.env.ANNOUNCEMENT_EMULATOR_BUNDLE = stand.bundle;
  const stdout = new PassThrough(), stderr = new PassThrough();
  const run = { stand, out: "", err: "", code: attach(commandLine, { stdout, stderr }) };
  stdout.on("data", (data: Buffer) => { run.out += data.toString(); });
  stderr.on("data", (data: Buffer) => { run.err += data.toString(); });
  void run.code.finally(() => { restore(before); });
  return run;
}

function restore(before: string | undefined): void {
  if (before === undefined) delete process.env.ANNOUNCEMENT_EMULATOR_BUNDLE;
  else process.env.ANNOUNCEMENT_EMULATOR_BUNDLE = before;
}

async function until(isMet: IsMet, what: string, left = 1000): Promise<void> {
  if (isMet()) return;
  assert.ok(left > 0, `never: ${what}`);
  await sleep(20);
  await until(isMet, what, left - 1);
}

const REFUSED_LINES: [string[], RegExp][] = [
  [[], /^foresay: attach needs --cdp <endpoint>/],
  [["127.0.0.1:9222"], /^foresay: .*(positional|argument)/i],
  [["--cdp", "http://127.0.0.1:9222", "--headless"], /^foresay: Unknown option '--headless'/],
];

test("a wrong command line ends with 2, says what is wrong and starts nothing", async () => {
  for (const [commandLine, said] of REFUSED_LINES) await assertRefused(commandLine, said);
});

async function assertRefused(commandLine: string[], said: RegExp): Promise<void> {
  const run = running(commandLine);
  assert.equal(await run.code, 2, commandLine.join(" "));
  assert.match(run.err, said);
  assert.ok(!run.stand.isStarted() && run.out === "");
}

test("an endpoint that is not local ends with 2, and one where nobody answers with 1, each with what to do", async () => {
  const far = running(["--cdp", "https://example.com:9222"]);
  assert.equal(await far.code, 2);
  assert.match(far.err, /not a local one[\s\S]*Give --cdp an address of this machine/);
  const gone = await endpoint();
  gone[Symbol.dispose]();
  const nobody = running(["--cdp", gone.url]);
  assert.equal(await nobody.code, 1);
  assert.match(nobody.err, /nobody answers[\s\S]*Check that the browser was started with --remote-debugging-port/);
});

test("several pages end with 2, each listed on a line without its query, and none is watched", async () => {
  const two = [page("AA11", "https://one.example/?token=secret#part"), page("BB22", `https://two.example/a${BELL}b`)];
  using given = await endpoint({ "/json/list": () => listOf(two) });
  const run = running(["--cdp", given.url]);
  assert.equal(await run.code, 2);
  assert.match(run.err, /several pages are open, so none is watched:\n {2}AA11 {2}https:\/\/one\.example\/\n {2}BB22 {2}https:\/\/two\.example\/a%07b\nforesay: Add --page <identifier>/);
  assert.doesNotMatch(run.err, /secret|title/);
  assert.ok(!run.stand.isStarted() && run.out === "");
});

test("a page that is named and not there, and a browser with no page, end with 1", async () => {
  const missing = await attached(["--page", "ZZ"]);
  assert.equal(missing.code, 1);
  assert.match(missing.err, /no such page[\s\S]*--page/);
  using given = await endpoint({ "/json/list": () => listOf([]) });
  const empty = running(["--cdp", given.url]);
  assert.equal(await empty.code, 1);
  assert.match(empty.err, /no page is open[\s\S]*Open the page in that browser/);
});

test("the page and what is limited are said first, what is predicted is printed, and Ctrl+C detaches with 130", async () => {
  const { code, out, err } = await attached(["--page", "AA11"], { lines: [...WATCHED, SPOKEN] }, /Buy, button/);
  assert.equal(code, 130);
  assert.match(err, /never evidence[\s\S]*watching https:\/\/one\.example\/, in a browser of build 161\.0\.1\.2 that was open already\n(foresay: limited: .*\n){2}foresay: runtime with NVDA release-1/);
  assert.match(err, /press Ctrl\+C to detach; the browser stays open/);
  assert.match(out, /^\+\d+\.\d\ds {2}focus {3}Buy, button$/m);
  assert.match(err, LEFT_AS_THEY_WERE);
});

test("what a blank page says is printed: it is the page that was chosen", async () => {
  const blank = [watching("about:blank"), numbered(0), record("speech", { t: 1, page: 0, cause: "focus", text: "blank document", utterances: ["blank document"] })];
  const { out } = await attached([], { lines: blank }, /blank document/);
  assert.match(out, /focus {3}blank document/);
});

test("with --jsonl stdout holds events alone, and --no-sweeps reaches the engine", async () => {
  const { out, err, stand } = await attached(["--jsonl", "--no-sweeps"], { lines: [...WATCHED, SPOKEN] }, /Buy, button/);
  const events = out.split("\n").filter(Boolean).map((line) => parseEvent(line));
  assert.ok(events.some((event) => event.kind === "speech"));
  assert.match(err, LEFT_AS_THEY_WERE);
  assert.ok(stand.engine().args.includes("--no-sweeps"));
});

test("--lists prints the lists in full", async () => {
  const sweep = record("sweep", { page: 0, trigger: "load", url: "https://one.example/", lists: { headings: ["Shop"] }, counts: { headings: 1 } });
  const { out } = await attached(["--lists"], { lines: [...WATCHED, sweep] }, /Shop/);
  assert.match(out, /^ {4}headings: Shop$/m);
});

test("a page that closed ends with 0 and a browser that is gone with 1, and the last line says which", async () => {
  const closed = await attached([], { lines: [...WATCHED, scope("page-closed")] });
  assert.equal(closed.code, 0);
  assert.match(closed.err, /the page was closed, so the session has ended\. The browser is left as it is\n$/);
  const gone = await attached([], { lines: [...WATCHED, scope("browser-gone")] });
  assert.equal(gone.code, 1);
  assert.match(gone.err, /the browser is gone or cannot be reached, so the session has ended\n$/);
});

test("a listener that could not be taken out is the last line, in place of saying all is as it was", async () => {
  const { code, err } = await attached([], { behaviour: { onQuit: [scope("left-behind")] } }, /press Ctrl\+C/);
  assert.equal(code, 130);
  assert.match(err, /\nforesay: detached, but the listener could not be taken out .*next load\n$/);
  assert.doesNotMatch(err, LEFT_AS_THEY_WERE);
});

test("Ctrl+C while the page is waited for ends with 130, and says where a listener was left", async () => {
  using given = await endpoint();
  const run = running(["--cdp", given.url], { lines: [watching()], behaviour: { onQuit: [scope("left-behind")] } });
  await until(() => run.stand.isStarted(), "the engine starts");
  await sleep(300);
  process.emit("SIGINT");
  assert.equal(await run.code, 130);
  assert.match(run.err, /cancel[\s\S]*the listener could not be taken out/);
});

test("a page that nothing is predicted for is said to be silent since Foresay came to it, not since it loaded", async () => {
  const { out } = await attached([], {}, /nothing predicted for/);
  assert.match(out, /nothing predicted for https:\/\/one\.example\/ in the 10 s since Foresay came to it\./);
});
