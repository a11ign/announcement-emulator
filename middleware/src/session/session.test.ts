import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { chmodSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { setImmediate, setTimeout as sleep } from "node:timers/promises";

import { foresay } from "../core.ts";
import { FLEET_VIEWPORT } from "../viewport.ts";
import type { EventKind, EventOf, LaunchOptions, Session, SessionEvent } from "./session.types.ts";
import type { Asked, Behaviour, Behaviours, Invocation, Restore, StandIns, Unnamed, Work } from "./stand-ins.types.ts";

const PAGE = "http://site/";

/** Long enough that a record dated from now is after every time of the start's own records. */
const LATER = 60_000;

const speech = (t: number, words: string) => ({ type: "record", rec: { kind: "speech", t, page: 0, url: PAGE, cause: "focus", text: words, utterances: [words] } });

/** A bundle whose Python is the stand-in engine, and the stand-in browser, behaving as `engine` and `browser` tell them. */
function standIns({ engine = {}, browser = {} }: Behaviours = {}): StandIns {
  const bundle = mkdtempSync(join(tmpdir(), "ae-session-bundle-")), folder = mkdtempSync(join(tmpdir(), "ae-session-browser-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify(engine));
  writeFileSync(join(folder, "behaviour.json"), JSON.stringify(browser));
  executable(join(bundle, "python", "bin", "python3"), "stand-in-engine.mjs");
  const browserAt = executable(join(folder, "chromium"), "stand-in-browser.mjs");
  const read = (path: string): unknown => JSON.parse(readFileSync(path, "utf8"));
  return {
    options: { bundle, executablePath: browserAt, headless: true },
    engine: () => read(join(bundle, "engine.json")) as Invocation,
    browser: () => read(join(folder, "browser.json")) as Invocation,
    asked: () => read(join(folder, "asked.json")) as Asked[],
  };
}

/** Writes at `path` an executable that runs the stand-in `script`. */
function executable(path: string, script: string): string {
  writeFileSync(path, `#!${process.execPath}\nimport(${JSON.stringify(new URL(script, import.meta.url).href)});\n`);
  chmodSync(path, 0o755);
  return path;
}

async function withSession(given: StandIns, work: Work, options: LaunchOptions = {}): Promise<void> {
  const session = await foresay.launch({ ...given.options, ...options });
  try { await work(session); } finally { await session.close(); }
}

const isAlive = (pid: number): boolean => { try { process.kill(pid, 0); return true; } catch { return false; } };
const flagged = ({ args }: Invocation, flag: string): string => args.find((given) => given.startsWith(flag))?.slice(flag.length) ?? "";
const profileOf = (started: Invocation): string => flagged(started, "--user-data-dir=");
const ofKind = <K extends EventKind>(events: SessionEvent[], kind: K): EventOf<K>[] => events.filter((event): event is EventOf<K> => event.kind === kind);

const asksFor = (given: StandIns, wanted: string): number => given.asked().filter(({ method }) => method === wanted).length;
/** The profiles that are there. A host may leave a link to a folder it moved elsewhere, which leads nowhere once the folder is removed. */
const profiles = (): string[] => readdirSync(tmpdir()).filter((name) => name.startsWith("foresay-profile-") && existsSync(join(tmpdir(), name))).toSorted((a, b) => a.localeCompare(b));

/** Nothing of a session of `given` is left: neither process, nor the profile. */
function assertNothingLeft(given: StandIns): void {
  assert.ok(!isAlive(given.browser().pid), "the browser is left");
  assert.ok(!isAlive(given.engine().pid), "the engine is left");
  const profile = profileOf(given.browser());
  assert.ok(!existsSync(profile), "the profile is left");
}

/** Every event of `session` from its first, once it has ended. */
async function everyEvent(session: Session): Promise<SessionEvent[]> {
  const events = session.events({ since: 0 }), all: SessionEvent[] = [];
  for (let next = await events.next(); !next.done; next = await events.next()) all.push(next.value);
  return all;
}

async function drained(session: Session): Promise<[boolean, string[]]> {
  const { complete, incomplete } = await session.drain();
  return [complete, incomplete];
}

async function lastReason(events: Promise<SessionEvent[]>): Promise<string | undefined> {
  const all = await events;
  return ofKind(all, "status").at(-1)?.reason;
}

test("a launch reports the three stages and where the session came from, and navigates nowhere", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    const events = session.history();
    const statuses = ofKind(events, "status").map((event) => event.status);
    assert.deepEqual(statuses.filter((status) => status !== "browser-reached"), ["engine-ready", "browser-ready", "page-ready"]);
    assert.ok(statuses.includes("browser-reached"), "the engine's own record of reaching the browser is an event too");
    const [provenance] = ofKind(events, "session");
    assert.deepEqual([provenance?.engine, provenance?.nvda, provenance?.browserBuild, provenance?.viewport], ["c0ffee", "release-1", "161.0.1.2", { ...FLEET_VIEWPORT, measured: true }]);
    assert.ok(provenance?.flags.includes("--remote-debugging-pipe"));
    assert.match(provenance?.agreement ?? "", /161\.0\.1\.2/);
    assert.deepEqual(session.pages(), [{ id: 0, url: "about:blank", managed: true }]);
    assert.deepEqual(session.owns, { browser: true, profile: true });
    await Promise.all([session.ready.engine, session.ready.browser, session.ready.page]);
    assert.ok(given.asked().every(({ method }) => method !== "Page.navigate"));
  });
  assertNothingLeft(given);
});

test("the engine is told its browser's mark and profile, and the browser is given both with the sandbox on", async () => {
  const given = standIns();
  await withSession(given, async () => {
    const { args } = given.browser();
    const mark = flagged(given.browser(), "--foresay-browser=");
    const engine = given.engine().args;
    assert.deepEqual(engine.slice(engine.indexOf("--browser-mark")), ["--browser-mark", mark, "--profile", profileOf(given.browser()), "--tell-pages"]);
    for (const flag of ["--remote-debugging-port=0", "--headless", "--force-renderer-accessibility"]) assert.ok(args.includes(flag), flag);
    assert.ok(!args.includes("--no-sandbox"));
  });
});

test("the sandbox and the sweeps are off only where asked, and with a window no size is set and the window's own is told", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    assert.ok(given.browser().args.includes("--no-sandbox"));
    assert.ok(!given.browser().args.includes("--headless"));
    assert.ok(given.engine().args.includes("--no-sweeps"));
    assert.ok(given.asked().every(({ method }) => method !== "Emulation.setDeviceMetricsOverride"));
    assert.deepEqual(ofKind(session.history(), "session")[0]?.viewport, { width: 800, height: 600, measured: false });
  }, { sandbox: false, sweeps: false, headless: false });
});

test("a page's size is set before it is let run, on the first page and on each new one", async () => {
  const given = standIns();
  await withSession(given, async (session) => { await session.openPage(); }, { viewport: { width: 640, height: 480 } });
  const order = given.asked().filter(({ method }) => method === "Emulation.setDeviceMetricsOverride" || method === "Runtime.runIfWaitingForDebugger");
  assert.deepEqual(order.map(({ method }) => method.split(".", 2)[1]), ["setDeviceMetricsOverride", "runIfWaitingForDebugger", "setDeviceMetricsOverride", "runIfWaitingForDebugger"]);
  assert.deepEqual([order[0]?.params.width, order[0]?.params.height], [640, 480]);
});

test("events come in the order the engine sent them, a late one keeps its time and says so, and the record is unchanged", async () => {
  const soon = Date.now() + LATER;
  const records = [speech(soon + 2000, "first"), speech(soon + 1000, "late"), speech(soon + 3000, "third")];
  await withSession(standIns({ engine: { onDrain: [records] } }), async (session) => {
    const heard: string[] = [];
    session.on("speech", (event) => { heard.push(event.text); });
    await session.drain();
    assert.deepEqual(heard, ["first", "late", "third"]);
    const spoken = ofKind(session.history(), "speech");
    assert.deepEqual(spoken.map(({ t, late, clock, prediction, trigger }) => [t, late, clock, prediction, trigger]), [[soon + 2000, undefined, "page", "predicted", "focus"], [soon + 1000, true, "page", "predicted", "focus"], [soon + 3000, undefined, "page", "predicted", "focus"]]);
    assert.deepEqual(spoken[0]?.source, records[0]?.rec);
    assert.deepEqual(spoken[0]?.page, { id: 0, url: PAGE });
    const all = session.history();
    assert.deepEqual(all.map((event) => event.seq), all.map((_, at) => at + 1));
  });
});

test("a line that is not a message, or one of a wrong shape, is an error event and the session goes on", async () => {
  const lines = ["not json", JSON.stringify({ type: "record", rec: { t: 1 } }), JSON.stringify({ type: "nonsense" }), speech(Date.now(), "after")];
  await withSession(standIns({ engine: { onDrain: [lines] } }), async (session) => {
    const { complete } = await session.drain();
    const errors = ofKind(session.history(), "error");
    assert.deepEqual(errors.map(({ where }) => where), ["protocol", "protocol", "protocol"]);
    assert.match(errors[0]?.message ?? "", /not a message: not json/);
    assert.deepEqual([complete, ofKind(session.history(), "speech").length], [true, 1]);
  });
});

test("drains asked for together share one answer, and each later one says only what was lost since", async () => {
  const drains = [{ lostEvents: 2, skippedSweeps: 1 }, { lostEvents: 2, skippedSweeps: 1, failedSweeps: 1 }, { lostEvents: 2, skippedSweeps: 1, failedSweeps: 1 }];
  await withSession(standIns({ engine: { drains } }), async (session) => {
    const asked = session.drain(), askedToo = session.drain();
    assert.equal(asked, askedToo);
    const first = await asked;
    assert.deepEqual([first.complete, first.incomplete, first.counts.lostEvents, first.counts.skippedSweeps], [false, ["lost-events", "sweeps-skipped"], 2, 1]);
    const second = await session.drain();
    assert.deepEqual([second.incomplete, second.counts.lostEvents, second.counts.failedSweeps], [["sweeps-failed"], 0, 1]);
    assert.deepEqual(await drained(session), [true, []]);
  });
});

test("a drain that is not answered in time says so, and after a close a drain says the engine has ended", async () => {
  await withSession(standIns({ engine: { neverDrains: true } }), async (session) => {
    const unheard = await session.drain({ timeoutMs: 100 });
    assert.deepEqual(unheard.incomplete, ["timeout"]);
    const cut = session.drain({ timeoutMs: 5000 });
    await session.close();
    const partial = await cut, after = await session.drain();
    assert.deepEqual([partial.complete, partial.incomplete, after.incomplete], [false, ["engine-exited"], ["engine-exited"]]);
  });
});

test("a close is one and the same however often and whenever it is asked for, and ends each iterator", async () => {
  const given = standIns();
  const session = await foresay.launch(given.options);
  const all = everyEvent(session);
  const draining = session.drain();
  const closes = [session.close(), session.close()];
  assert.equal(closes[0], closes[1]);
  await Promise.all([...closes, draining]);
  assert.equal(session.close(), closes[0]);
  const events = await all;
  const last = events.at(-1);
  assert.deepEqual(last?.kind === "status" && [last.status, last.reason], ["closed", "closed"]);
  assert.deepEqual(session.pages(), []);
  await assert.rejects(session.navigate(PAGE), { code: "closed" });
  await assert.rejects(session.openPage(), { code: "closed" });
  assertNothingLeft(given);
});

test("an engine that dies ends the session with an error and a gap, and no other is started", async () => {
  const given = standIns({ engine: { diesOnDrain: true } });
  const session = await foresay.launch(given.options);
  const all = everyEvent(session);
  assert.deepEqual(await drained(session), [false, ["engine-exited"]]);
  const events = await all;
  assert.deepEqual(ofKind(events, "gap").map((event) => event.reason), ["engine-exited"]);
  assert.match(ofKind(events, "error")[0]?.message ?? "", /the engine ended \(4\)/);
  assert.equal(ofKind(events, "status").at(-1)?.reason, "engine-exited");
  await session.close();
  assertNothingLeft(given);
});

test("a browser that closes ends the session and says why", async () => {
  const given = standIns();
  const session = await foresay.launch(given.options);
  const all = everyEvent(session);
  await session.navigate(`${PAGE}browser-goes`);
  assert.equal(await lastReason(all), "browser-closed");
  await session.close();
  assertNothingLeft(given);
});

test("a navigation waits for its own load, and a refused or unending one is told apart", async () => {
  await withSession(standIns(), async (session) => {
    await session.navigate(PAGE);
    assert.equal(session.pages()[0]?.url, PAGE);
    await assert.rejects(session.navigate(`${PAGE}refused`), { code: "navigation-failed" });
    await assert.rejects(session.navigate(`${PAGE}never-loads`, { timeoutMs: 100 }), { code: "navigation-timeout" });
    const controller = new AbortController();
    const cancelled = session.navigate(`${PAGE}never-loads`, { signal: controller.signal });
    controller.abort();
    await assert.rejects(cancelled, { code: "cancelled" });
    const cut = assert.rejects(session.navigate(`${PAGE}never-loads`), { code: "closed" });
    await session.close();
    await cut;
  });
});

test("only a page the session manages is navigated", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    const opened = await session.openPage();
    assert.deepEqual(opened, { id: 1, url: "about:blank", managed: true });
    await session.navigate(PAGE, { page: opened });
    assert.deepEqual(given.asked().filter(({ method }) => method === "Page.navigate").length, 1);
    await assert.rejects(session.navigate(PAGE, { page: 7 }), { code: "not-managed" });
  });
});

const STARTS_THAT_FAIL: [string, Behaviour, Behaviour, string][] = [
  ["an engine that ends before it is ready", { dies: "no NVDA here" }, {}, "engine-failed"],
  ["an engine that never boots", { isSilent: true }, {}, "engine-timeout"],
  ["an engine with no protocol number", { protocol: 0 }, {}, "engine-protocol"],
  ["an engine of a later protocol", { protocol: 2 }, {}, "engine-protocol"],
  ["an engine that does not reach the browser", { neverReaches: true }, {}, "browser-timeout"],
  ["a page the engine does not listen on", { neverListens: true }, {}, "page-timeout"],
  ["a browser that ends at once", {}, { dies: "cannot open a display" }, "browser-failed"],
  ["a browser with no sandbox to make", {}, { dies: "FATAL: No usable sandbox! Update your kernel" }, "browser-sandbox"],
];

for (const [what, engine, browser, code] of STARTS_THAT_FAIL) {
  test(`${what} fails the launch with ${code}, and nothing is left`, async () => {
    const given = standIns({ engine, browser });
    const timeouts = { engine: 1500, browser: 400, page: 400 };
    await assert.rejects(foresay.launch({ ...given.options, timeouts }), { code });
    const { pid, args } = given.browser();
    assert.ok(!isAlive(pid) && !existsSync(profileOf({ pid, args })), "the browser or its profile is left");
  });
}

test("a launch that is cancelled rejects once what it had started has ended", async () => {
  const given = standIns({ engine: { isSilent: true } });
  const controller = new AbortController();
  const launching = foresay.launch({ ...given.options, signal: controller.signal });
  setTimeout(() => controller.abort(), 500);
  await assert.rejects(launching, { code: "cancelled" });
  assertNothingLeft(given);
});

/** What `work` does with FORESAY_BROWSER unset, which it may set; it is put back after. */
async function withNoBrowserNamed(work: Unnamed): Promise<void> {
  const named = forgottenBrowser();
  try {
    await work();
  } finally {
    restoreBrowser(named);
  }
}

function forgottenBrowser(): string | undefined {
  const named = process.env.FORESAY_BROWSER;
  Reflect.deleteProperty(process.env, "FORESAY_BROWSER");
  return named;
}

function restoreBrowser(named: string | undefined): void {
  if (named === undefined) Reflect.deleteProperty(process.env, "FORESAY_BROWSER");
  else process.env.FORESAY_BROWSER = named;
}

async function launchedAndClosed(options: LaunchOptions): Promise<void> {
  const session = await foresay.launch(options);
  await session.close();
}

test("a launch with no browser named, no runtime or another browser than Chromium starts nothing", async () => {
  const { options } = standIns();
  await withNoBrowserNamed(async () => {
    process.env.FORESAY_BROWSER = "/nowhere/chrome";
    await assert.rejects(foresay.launch({ bundle: options.bundle }), { code: "browser-missing", message: /\/nowhere\/chrome \(from FORESAY_BROWSER\) is not a file/ });
    await assert.rejects(foresay.launch({ ...options, browser: "firefox" as "chromium" }), { code: "browser-missing" });
    await assert.rejects(foresay.launch({ ...options, signal: AbortSignal.abort() }), { code: "cancelled" });
    process.env.FORESAY_BROWSER = options.executablePath;
    await launchedAndClosed({ bundle: options.bundle, headless: true });
  });
});

test("a launch with no browser named starts the installed one that `foresay doctor` would say", { skip: process.platform !== "linux" }, async () => {
  const given = standIns();
  const folder = mkdtempSync(join(tmpdir(), "ae-installed-"));
  copyFileSync(given.options.executablePath!, join(folder, "google-chrome-stable"));
  chmodSync(join(folder, "google-chrome-stable"), 0o755);
  writeFileSync(join(folder, "behaviour.json"), "{}");
  const path = process.env.PATH;
  await withNoBrowserNamed(async () => {
    process.env.PATH = folder;
    try { await launchedAndClosed({ bundle: given.options.bundle, headless: true }); } finally { process.env.PATH = path; }
  });
  assert.ok(existsSync(join(folder, "browser.json")), "the browser on the PATH was not the one started");
});

test("a profile is gone after a close though a process of the browser was still to write in it", async () => {
  const given = standIns({ browser: { leavesWriter: true } });
  const session = await foresay.launch(given.options);
  await session.close();
  await sleep(600);
  assertNothingLeft(given);
});

test("a browser that closes is followed by one last drain, so what the engine then tells comes before the end", async () => {
  const flag = { type: "record", rec: { kind: "flag", t: Date.now() + LATER, page: 0, flag: "unnamed-control", detail: "a button" } };
  const given = standIns({ engine: { onDrain: [[flag]] } });
  const session = await foresay.launch(given.options);
  const all = everyEvent(session);
  await session.navigate(`${PAGE}browser-goes`);
  const events = await all;
  await session.close();
  const closed = events.at(-1) as EventOf<"status">;
  assert.deepEqual([events.at(-2)?.kind, closed.status, closed.reason, closed.incomplete], ["flag", "closed", "browser-closed", undefined]);
});

test("a last drain that loses something says so as the session ends", async () => {
  const given = standIns({ engine: { drains: [{ skippedSweeps: 1 }] } });
  const session = await foresay.launch(given.options);
  const all = everyEvent(session);
  await session.navigate(`${PAGE}browser-goes`);
  assert.deepEqual(((await all).at(-1) as EventOf<"status">).incomplete, ["sweeps-skipped"]);
  await session.close();
});

test("a session leaves no listener on the process", async () => {
  const before = process.listenerCount("exit");
  await withSession(standIns(), async () => { assert.equal(process.listenerCount("exit"), before + 1); });
  assert.equal(process.listenerCount("exit"), before);
});

/** What `work` does with nothing written to the console or to stderr. */
async function quietly(work: Unnamed): Promise<void> {
  const loud = hush();
  try {
    await work();
  } finally {
    loud();
  }
}

/** Takes the console and stderr until what it returns is called. */
function hush(): Restore {
  const { error } = console, { write } = process.stderr;
  console.error = () => {};
  process.stderr.write = () => true;
  return () => {
    console.error = error;
    process.stderr.write = write;
  };
}

test("a listener that rejects ends neither the program nor the session", async () => {
  await quietly(() => withSession(standIns(), async (session) => {
    let heard = 0;
    session.on("status", async () => { heard += 1; throw new Error("mine"); });
    await session.close();
    await setImmediate();
    assert.equal(heard, 1);
  }));
});

test("a navigation that fails, or that a later one has taken over from, stops no loading", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    await assert.rejects(session.navigate(`${PAGE}refused`), { code: "navigation-failed" });
    const first = assert.rejects(session.navigate(`${PAGE}never-loads`, { timeoutMs: 100 }), { code: "navigation-timeout" });
    await session.navigate(PAGE);
    await first;
    assert.equal(asksFor(given, "Page.stopLoading"), 0);
  });
});

test("a navigation that is cancelled before it is asked for asks the browser nothing", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    const signal = AbortSignal.abort();
    await assert.rejects(session.navigate(PAGE, { signal }), { code: "cancelled" });
    assert.equal(asksFor(given, "Page.navigate"), 0);
  });
});

test("a new page the engine does not listen on is closed again", async () => {
  const given = standIns({ engine: { pages: 1 } });
  await withSession(given, async (session) => {
    await assert.rejects(session.openPage(), { code: "page-timeout" });
    assert.equal(asksFor(given, "Target.closeTarget"), 1);
  }, { timeouts: { page: 300 } });
});

test("what the browser says that is no message is passed over", async () => {
  const given = standIns({ browser: { garbles: true } });
  await quietly(() => withSession(given, async (session) => {
    await session.navigate(PAGE);
    assert.equal(session.pages()[0]?.url, PAGE);
  }));
});

test("a close is not held up by a helper of the browser that stays on", async () => {
  const given = standIns({ browser: { leavesHelper: true } });
  const session = await foresay.launch(given.options);
  const started = Date.now();
  await session.close();
  assert.ok(Date.now() - started < 3000, "the close waited for the helper");
  assertNothingLeft(given);
});

test("an engine that cannot be started fails the launch and leaves no browser", async () => {
  const given = standIns();
  const folder = mkdtempSync(join(tmpdir(), "ae-session-file-")), bundle = join(folder, "bundle");
  writeFileSync(bundle, "");
  const before = profiles();
  await assert.rejects(foresay.launch({ ...given.options, bundle }), { code: "engine-failed" });
  assert.deepEqual(profiles(), before);
});

for (const signal of ["SIGINT", "SIGTERM"] as const) {
  test(`a program ended by ${signal} leaves no profile`, async () => {
    const given = standIns();
    const program = new URL("stand-in-host.mjs", import.meta.url).pathname, launched = JSON.stringify(given.options);
    const host = spawn(process.execPath, [program, launched], { stdio: ["ignore", "pipe", "inherit"] });
    await once(host.stdout, "data");
    host.kill(signal);
    const [, ended] = await once(host, "exit");
    const profile = profileOf(given.browser());
    assert.deepEqual([ended, existsSync(profile)], [signal, false]);
  });
}

test("a program that drains at SIGINT itself, once, is left to do so", async () => {
  const given = standIns();
  const program = new URL("stand-in-host.mjs", import.meta.url).pathname, launched = JSON.stringify(given.options);
  const host = spawn(process.execPath, [program, launched, "handles"], { stdio: ["ignore", "pipe", "inherit"] });
  await once(host.stdout, "data");
  const said = once(host.stdout, "data"), exit = once(host, "exit");
  host.kill("SIGINT");
  const [code] = await exit;
  const [line] = await said;
  assert.deepEqual([code, String(line).trim()], [0, "drained true"]);
});

test("a navigation whose document never loads is not done, and what is waited for no longer is stopped", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    await assert.rejects(session.navigate(`${PAGE}half-loads`, { timeoutMs: 200 }), { code: "navigation-timeout" });
    await session.navigate(PAGE);
    assert.equal(asksFor(given, "Page.stopLoading"), 1);
  });
});

test("a page's size is set in that page, and a page that is not managed is named", async () => {
  const given = standIns();
  await withSession(given, async (session) => {
    const set = given.asked().find(({ method }) => method === "Emulation.setDeviceMetricsOverride");
    assert.equal(set?.sessionId, "S-T1");
    await assert.rejects(session.navigate(PAGE, { page: 7 }), { message: /page 7 is not/ });
  });
});

test("a bundle that names no NVDA release gives none", async () => {
  const given = standIns();
  writeFileSync(join(given.options.bundle ?? "", "bundle.json"), "{}");
  await withSession(given, async (session) => {
    const [provenance] = ofKind(session.history(), "session");
    assert.deepEqual([provenance?.nvda, provenance?.engine], [null, null]);
  });
});

/** Everything written to stderr while `work` runs. */
async function stderrOf(work: Unnamed): Promise<string> {
  const said: string[] = [], restore = takeStderr(said);
  try {
    await work();
    return said.join("");
  } finally {
    restore();
  }
}

function takeStderr(said: string[]): Restore {
  const { write } = process.stderr;
  process.stderr.write = (chunk: string | Uint8Array) => { said.push(String(chunk)); return true; };
  return () => { process.stderr.write = write; };
}

test("the runtime's own notices reach stderr, and the rest of what the engine writes there does not", async () => {
  const given = standIns({ engine: { diagnostics: ["foresay: a notice", "noise of NVDA's"] } });
  const said = await stderrOf(() => withSession(given, async (session) => { await session.drain(); }));
  assert.equal(said, "foresay: a notice\n");
});

test("a browser that ends and says nothing fails the launch with how it ended", async () => {
  const { options } = standIns({ browser: { diesSilently: true } });
  await assert.rejects(foresay.launch(options), { code: "browser-failed", message: /the browser ended \(1\)/ });
});
