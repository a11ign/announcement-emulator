import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { oldestMajor } from "../browsers/browsers.ts";
import { KEEPS_WHITESPACE_ALT_IMAGES } from "../launch.ts";
import { ForesayError } from "../session/errors.ts";
import type { ForesayErrorCode } from "../session/errors.types.ts";
import { parseEvent } from "../session/events.ts";
import type { EventKind, EventOf, SessionEvent } from "../session/session.types.ts";
import type { Invocation } from "../session/stand-ins.types.ts";
import { loadSupported } from "../supported.ts";
import type { Script } from "./connect.test.types.ts";
import { connect } from "./connect.ts";
import { limitationsOf } from "./limitations.ts";
import { browserAt, endpoint } from "./stand-in-endpoint.ts";

const ALL_FLAGS = ["--force-renderer-accessibility", "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", KEEPS_WHITESPACE_ALT_IMAGES];
const scope = (state: string, more: object = {}) => ({ type: "scope", state, ...more });
const watching = (url = "https://one.example/") => scope("watching", { url, width: 800, height: 600, build: "161.0.1.2", flags: ALL_FLAGS });
const numbered = (number: number) => ({ type: "page", target: "AA11", page: number });
const FIRST_CLOSED = { type: "page", page: 0, closed: true };
const WATCHED = [watching(), numbered(0)];

const ofKind = <K extends EventKind>(events: SessionEvent[], kind: K): EventOf<K>[] => events.filter((event): event is EventOf<K> => event.kind === kind);
const told = (events: SessionEvent[]) => events.map((event) => (event.kind === "status" ? event.status : event.kind));
const isAlive = (pid: number): boolean => { try { process.kill(pid, 0); return true; } catch { return false; } };

/** That `connect` rejects with `code` for `script`, and that the engine is gone. */
async function assertRejected(code: ForesayErrorCode, script: Script): Promise<void> {
  using given = await endpoint();
  const stand = standIn(script);
  const rejected = connect({ endpoint: given.url, bundle: stand.bundle, ...script.options });
  await assert.rejects(rejected, (error) => error instanceof ForesayError && error.code === code);
  assert.ok(!stand.isStarted() || !isAlive(stand.engine().pid), "the engine is left");
}

/** A bundle whose Python is the stand-in engine, which says `lines` once it has greeted and otherwise behaves as `behaviour` does. */
function standIn({ lines = WATCHED, behaviour = {} }: Script = {}) {
  const bundle = mkdtempSync(join(tmpdir(), "ae-connect-bundle-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify({ neverReaches: true, neverListens: true, afterReady: lines.map((line) => JSON.stringify(line)), ...behaviour }));
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\nimport(${JSON.stringify(new URL("../session/stand-in-engine.mjs", import.meta.url).href)});\n`);
  chmodSync(python, 0o755);
  const record = join(bundle, "engine.json");
  return { bundle, isStarted: () => existsSync(record), engine: () => JSON.parse(readFileSync(record, "utf8")) as Invocation };
}

const reasonOf = (event: SessionEvent | undefined) => (event?.kind === "status" ? event.reason : undefined);
const whereOf = (events: SessionEvent[]) => ofKind(events, "error").map((event) => event.where);

test("the engine is given the exact browser and page, and nothing that finds a browser or acts on the page", async () => {
  const { session, stand, port } = await attached({ options: { sweeps: false } });
  const { args } = stand.engine();
  assert.deepEqual(args.slice(args.indexOf("--address"), args.indexOf("--address") + 4), ["--address", browserAt(port), "--target", "AA11"]);
  assert.ok(args.includes("--tell-pages") && args.includes("--no-sweeps"));
  assert.deepEqual(args.filter((argument) => ["--cdp", "--browser-mark", "--follow-nvda-focus", "--scroll-as-nvda"].includes(argument)), []);
  await session.close();
});

test("the session is handed out once the page is listened on, and owns nothing", async () => {
  const { session } = await attached();
  await Promise.all([session.ready.engine, session.ready.browser, session.ready.page]);
  assert.deepEqual([session.owns, session.pages()], [{ browser: false, profile: false }, [{ id: 0, url: "https://one.example/", managed: false }]]);
  assert.deepEqual(told(session.history()), ["engine-ready", "session", "browser-ready", "page-ready"]);
  await session.close();
});

test("the session says where its predictions come from and what is limited", async () => {
  const { session } = await attached();
  const [provenance] = ofKind(session.history(), "session");
  assert.deepEqual([provenance?.browserBuild, provenance?.flags, provenance?.viewport?.width, provenance?.viewport?.height], ["161.0.1.2", ALL_FLAGS, 800, 600]);
  assert.deepEqual(provenance?.limitations, limitationsOf(ALL_FLAGS, "161.0.1.2"));
  await session.close();
});

const isNotManaged = (error: ForesayError) => error.code === "not-managed";

test("the page is not Foresay's to open or navigate, and a close is the only event it brings", async () => {
  const { session, stand } = await attached();
  await assert.rejects(session.navigate("https://two.example/"), isNotManaged);
  await assert.rejects(session.openPage(), isNotManaged);
  const events = ending(session.events());
  await session.close();
  const seen = await events;
  assert.deepEqual([told(seen), reasonOf(seen[0])], [["closed"], "closed"]);
  assert.ok(!("incomplete" in (seen[0] ?? {})), "a close with no drain names nothing incomplete");
  assert.deepEqual([whereOf(session.history()), isAlive(stand.engine().pid)], [[], false]);
});

const record = (kind: string, more: object = {}) => ({ type: "record", rec: { kind, t: Date.now(), ...more } });

test("the browser's build is named on what comes before the page is watched, and stays on what names none", async () => {
  const lines = [record("start", { what: "devtools", browser: "161.0.1.2" }), watching(), numbered(0), record("speech", { page: 0, cause: "focus", text: "Buy", utterances: ["Buy"] })];
  const { session } = await attached({ lines });
  await session.drain();
  const builds = session.history().filter((event) => event.source !== undefined).map((event) => [event.kind, event.browser]);
  assert.deepEqual(builds, [["status", "161.0.1.2"], ["speech", "161.0.1.2"]]);
  await session.close();
});

test("a start record that names no browser leaves the build as it is", async () => {
  const lines = [watching(), numbered(0), record("start", { what: "devtools" }), record("speech", { page: 0, cause: "focus", text: "Buy", utterances: ["Buy"] })];
  const { session } = await attached({ lines });
  await session.drain();
  assert.deepEqual(ofKind(session.history(), "speech").map((event) => event.browser), ["161.0.1.2"]);
  await session.close();
});

test("a message of no type the protocol has is said, also where it has a state", async () => {
  const { session } = await attached({ lines: [...WATCHED, { type: "other", state: "watching" }] });
  await session.drain();
  assert.deepEqual(whereOf(session.history()), ["protocol"]);
  await session.close();
});

test("a navigation, an opened window and a connection made again are told, and the page stays listed under its new number", async () => {
  const again = [FIRST_CLOSED, scope("reconnected", { url: "https://three.example/" }), watching("https://three.example/"), numbered(1)];
  const { session } = await attached({ lines: [...WATCHED, scope("navigated", { url: "https://two.example/" }), scope("window-opened"), ...again] });
  await session.drain();
  assert.deepEqual(session.pages(), [{ id: 1, url: "https://three.example/", managed: false }]);
  const events = session.history();
  assert.deepEqual(told(events), ["engine-ready", "session", "browser-ready", "page-ready", "gap", "gap", "page-ready"]);
  assert.deepEqual(ofKind(events, "gap").map((gap) => gap.reason), ["window-opened", "reconnected"]);
  assert.deepEqual(events.map((event) => parseEvent(JSON.stringify(event))), events);
  await session.close();
});

async function assertEndsWith(state: string, reason: string): Promise<void> {
  const { session, stand } = await attached({ behaviour: { onDrain: [[FIRST_CLOSED, scope(state)]] } });
  const events = ending(session.events());
  await session.drain();
  const seen = await events;
  assert.deepEqual([reasonOf(seen.at(-1)), session.pages()], [reason, []]);
  await session.close();
  assert.ok(!isAlive(stand.engine().pid));
}

/** What is left of `events`, once they end. */
async function ending(events: AsyncIterator<SessionEvent>): Promise<SessionEvent[]> {
  const next = await events.next();
  return next.done ? [] : [next.value, ...(await ending(events))];
}

/** A session attached to the one page of a stand-in endpoint, its engine the stand-in of `script`, with what the test needs of both. */
async function attached(script: Script = {}) {
  using given = await endpoint();
  const stand = standIn(script);
  const session = await connect({ endpoint: given.url, bundle: stand.bundle, ...script.options });
  return { session, stand, port: given.port };
}

test("a page that closed, and a browser that is gone, end the session each with its reason", async () => {
  await assert.doesNotReject(assertEndsWith("page-closed", "page-closed"));
  await assert.doesNotReject(assertEndsWith("browser-gone", "browser-closed"));
});

test("a close during the last drain of a closed page keeps the page's reason", async () => {
  const { session } = await attached({ behaviour: { onDrain: [[scope("page-closed")]], drainDelayMs: 50 } });
  const events = ending(session.events());
  await session.drain();
  await session.close();
  const seen = await events;
  assert.equal(reasonOf(seen.at(-1)), "page-closed");
});

const STARTS_THAT_FAIL: [ForesayErrorCode, Script][] = [
  ["page-missing", { lines: [scope("page-closed")] }],
  ["endpoint-failed", { lines: [scope("browser-gone")] }],
  ["endpoint-failed", { lines: [], options: { timeouts: { browser: 500 } } }],
  ["page-timeout", { lines: [watching()], options: { timeouts: { page: 300 } } }],
  ["engine-failed", { lines: [], behaviour: { dies: "no python here" } }],
  ["engine-exited", { lines: [], behaviour: { exitsAfterReady: true } }],
  ["engine-timeout", { lines: [], behaviour: { isSilent: true }, options: { timeouts: { engine: 300 } } }],
];

test("a start that does not reach the page says why, and leaves no engine", async () => {
  for (const [code, script] of STARTS_THAT_FAIL) await assertRejected(code, script);
  assert.equal(STARTS_THAT_FAIL.length, 7);
});

test("an engine that ends before the page is reached is said in its own words, and a browser never reached keeps what was thrown as its cause", async () => {
  using given = await endpoint();
  const dead = standIn({ lines: [], behaviour: { exitsAfterReady: true } });
  await assert.rejects(connect({ endpoint: given.url, bundle: dead.bundle }), { code: "engine-exited", message: /the engine ended \(\d+\)/ });
  const gone = standIn({ lines: [scope("browser-gone")] });
  await assert.rejects(connect({ endpoint: given.url, bundle: gone.bundle }), (error: ForesayError) => error.code === "endpoint-failed");
  const silent = standIn({ lines: [] });
  const late = connect({ endpoint: given.url, bundle: silent.bundle, timeouts: { browser: 500 } });
  await assert.rejects(late, (error: ForesayError) => error.cause instanceof ForesayError && error.cause.code === "browser-timeout");
});

test("a connect cancelled before it starts, or while the page is waited for, says so", async () => {
  await assert.doesNotReject(assertRejected("cancelled", { options: { signal: AbortSignal.abort() } }));
  await assert.doesNotReject(assertRejected("cancelled", { lines: [], options: { signal: AbortSignal.timeout(500) } }));
});

test("an endpoint that is refused, and a bundle that cannot be read, start no engine", async () => {
  const stand = standIn();
  await assert.rejects(connect({ endpoint: "https://example.com:9222", bundle: stand.bundle }), (error: ForesayError) => error.code === "endpoint-not-local");
  using given = await endpoint();
  await assert.rejects(connect({ endpoint: given.url, bundle: join(stand.bundle, "absent") }), (error: ForesayError) => error.code === "engine-missing");
  assert.deepEqual([stand.isStarted(), given.asked], [false, []]);
});

const messageOf = (event: SessionEvent | undefined) => (event?.kind === "error" ? `${event.where}: ${event.message}` : "");

test("a listener that could not be taken out is told before the session's last event", async () => {
  const { session } = await attached({ behaviour: { onQuit: [scope("left-behind")] } });
  const events = ending(session.events());
  await session.close();
  const seen = await events;
  assert.deepEqual(told(seen), ["error", "closed"]);
  assert.match(messageOf(seen[0]), /^detach: .*until the page's next load/);
});

test("a start that fails says nothing of the page's own errors as if they were about the listener", async () => {
  using given = await endpoint();
  const stand = standIn({ lines: [record("error", { where: "engine", message: "noise" }), watching()] });
  const rejected = connect({ endpoint: given.url, bundle: stand.bundle, timeouts: { page: 300 } });
  await assert.rejects(rejected, (error: ForesayError) => error.code === "page-timeout" && !error.message.includes("noise"));
});

test("a start that fails says in its error that the listener was left", async () => {
  using given = await endpoint();
  const stand = standIn({ lines: [watching()], behaviour: { onQuit: [scope("left-behind")] } });
  const rejected = connect({ endpoint: given.url, bundle: stand.bundle, timeouts: { page: 300 } });
  await assert.rejects(rejected, (error: ForesayError) => error.code === "page-timeout" && /no page was listened on.*; the listener could not be taken out/.test(error.message));
});

test("an engine that has to be killed is said to have left its listener", async () => {
  const { session } = await attached({ behaviour: { ignoresQuit: true }, options: { timeouts: { close: 200 } } });
  await session.close();
  assert.deepEqual(whereOf(session.history()), ["detach"]);
});

test("an engine that ends by itself is said to have left its listener", async () => {
  const { session } = await attached({ behaviour: { diesOnDrain: true } });
  const events = ending(session.events());
  await session.drain();
  assert.deepEqual(whereOf(await events), ["engine", "detach"]);
});

async function attachedAndClosed(): Promise<number> {
  const { session, stand } = await attached();
  await session.close();
  return stand.engine().pid;
}

test("ten sessions attached and closed leave no engine", async () => {
  const pids: number[] = [];
  for (let round = 0; round < 10; round += 1) pids.push(await attachedAndClosed());
  assert.deepEqual([pids.length, pids.filter((pid) => isAlive(pid))], [10, []]);
});

const FLAG_IN = /--[a-z-]+(=\w+)?/;
const missing = (flags: string[], build: string | null) => limitationsOf(flags, build).filter((limit) => limit.includes("was not started with")).map((limit) => FLAG_IN.exec(limit)?.[0]);

test("each flag that is missing is a limit of its own, the whitespace one only from Chromium 160", () => {
  assert.deepEqual(missing([], "161.0.0.1"), ["--force-renderer-accessibility", KEEPS_WHITESPACE_ALT_IMAGES, "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding"]);
  assert.deepEqual([missing([], "160.0.0.1").length, missing([], "159.0.0.1").length, missing([], null).length], [5, 4, 5]);
  assert.deepEqual(missing(ALL_FLAGS, "161.0.0.1"), []);
});

test("the oldest measured browser is not called older than the measured ones", () => {
  const oldest = oldestMajor(loadSupported().list);
  assert.deepEqual([limitationsOf(ALL_FLAGS, `${oldest}.0.0.0`).length, limitationsOf(ALL_FLAGS, `${oldest - 1}.0.0.0`).length], [2, 3]);
});

test("of every attached page its load and the visited links are limits, and an unmeasured old browser is one", () => {
  const plain = limitationsOf(ALL_FLAGS, "161.0.0.1");
  assert.equal(plain.length, 2);
  assert.match(plain.join(" "), /load was not heard.*visited/);
  assert.match(limitationsOf(ALL_FLAGS, "100.0.0.1").at(-1) ?? "", /older than any the agreement was measured with/);
});
