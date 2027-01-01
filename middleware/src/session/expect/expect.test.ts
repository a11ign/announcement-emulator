import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import type { ForesayError } from "../../core.ts";
import { foresay } from "../../core.ts";
import type { EventKind, EventOf, SessionEvent } from "../session.types.ts";
import type { Behaviour, Invocation } from "../stand-ins.types.ts";
import type { ExpectStandIn, Scripted } from "./expect.test.types.ts";

const record = (kind: string, fields: object) => ({ type: "record", rec: { kind, t: Date.now(), ...fields } });
const connected = record("start", { what: "tree-source" });
const attached = (build: string) => record("start", { what: "devtools", browser: build });
const listenedOn = (page: number) => ({ type: "page", target: `T${page}`, page });
const closed = (page: number) => ({ type: "page", page, closed: true });
const speech = (url: string) => record("speech", { page: 0, url, cause: "load", text: url, utterances: [url] });

const isAlive = (pid: number): boolean => { try { process.kill(pid, 0); return true; } catch { return false; } };
const ofKind = <K extends EventKind>(events: SessionEvent[], kind: K): EventOf<K>[] => events.filter((event): event is EventOf<K> => event.kind === kind);
const after = (given: string[], flag: string): string | undefined => given[given.indexOf(flag) + 1];

/** What `expectBrowser` gives over `lines`, once the engine has said all of them; closed after. */
async function heard(lines: object[]) {
  const given = standIn({ lines });
  const session = await foresay.expectBrowser(given.options);
  await session.drain();
  const seen = { events: session.history(), pages: session.pages() };
  await session.close();
  return { ...seen, session, given };
}

/** A bundle whose Python is the stand-in engine, which reaches no browser and listens in no page but as `lines` say, and otherwise behaves as `behaviour` does. */
function standIn({ lines = [], behaviour = {} }: Scripted = {}): ExpectStandIn {
  const bundle = mkdtempSync(join(tmpdir(), "ae-expect-bundle-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify({ neverReaches: true, neverListens: true, afterReady: lines.map((line) => JSON.stringify(line)), ...behaviour }));
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\nimport(${JSON.stringify(new URL("../stand-in-engine.mjs", import.meta.url).href)});\n`);
  chmodSync(python, 0o755);
  return { options: { bundle }, engine: () => JSON.parse(readFileSync(join(bundle, "engine.json"), "utf8")) as Invocation };
}

test("a session for somebody else's browser is handed out before there is one, owns nothing, and gives the arguments its engine looks for", async () => {
  const given = standIn();
  const session = await foresay.expectBrowser({ ...given.options, profiles: "/the/profiles" });
  const { args, pid } = given.engine();
  const mark = after(args, "--browser-mark");
  assert.ok(session.launchArgs.includes(`--foresay-browser=${mark}`) && session.launchArgs.includes("--remote-debugging-port=0"));
  assert.deepEqual([after(args, "--profiles"), args.includes("--profile"), args.includes("--tell-pages")], ["/the/profiles", false, true]);
  assert.deepEqual([session.owns, session.pages()], [{ browser: false, profile: false }, []]);
  assert.deepEqual(ofKind(session.history(), "status").map((event) => event.status), ["engine-ready"]);
  await session.close();
  assert.ok(!isAlive(pid), "the engine is left");
});

test("the profiles are looked for in this process's temporary folder where none is named, and `sweeps: false` reaches the engine", async () => {
  const given = standIn();
  const session = await foresay.expectBrowser({ ...given.options, sweeps: false });
  await session.close();
  assert.deepEqual([after(given.engine().args, "--profiles"), given.engine().args.includes("--no-sweeps")], [tmpdir(), true]);
});

test("the browser, its build and its first page are reported as they come", async () => {
  const { events, pages, session } = await heard([connected, listenedOn(0), attached("161.0.1.2"), speech("http://one/")]);
  await Promise.all([session.ready.browser, session.ready.page]);
  const told = events.map((event) => (event.kind === "status" ? event.status : event.kind));
  assert.deepEqual(told, ["engine-ready", "browser-reached", "browser-ready", "page-ready", "browser-reached", "session", "speech"]);
  const [provenance] = ofKind(events, "session");
  assert.deepEqual([provenance?.browserBuild, provenance?.viewport, provenance?.flags], ["161.0.1.2", null, session.launchArgs]);
  assert.deepEqual([events.at(-1)?.browser, events.at(-1)?.page], ["161.0.1.2", { id: 0, url: "http://one/" }]);
  assert.deepEqual(pages, [{ id: 0, url: "http://one/", managed: false }]);
});

test("a closed page is not listed, and a browser in the place of another is reported again", async () => {
  const first = [connected, listenedOn(0), attached("160.0.0.1"), listenedOn(1), attached("160.0.0.1"), closed(0)];
  const second = [closed(1), connected, listenedOn(0), attached("161.0.0.1"), speech("http://two/")];
  const { events, pages } = await heard([...first, ...second]);
  assert.deepEqual(pages, [{ id: 0, url: "http://two/", managed: false }]);
  assert.deepEqual(ofKind(events, "session").map((event) => event.browserBuild), ["160.0.0.1", "161.0.0.1"]);
  const statuses = ofKind(events, "status").map((event) => [event.status, event.browser]).filter(([status]) => status !== "browser-reached");
  assert.deepEqual(statuses, [["engine-ready", null], ["browser-ready", null], ["page-ready", null], ["browser-ready", null], ["page-ready", null]]);
});

test("a page the engine says again keeps its address, and what a caller does to a listed page changes nothing", async () => {
  const session = await foresay.expectBrowser(standIn({ lines: [connected, listenedOn(0), speech("http://one/"), listenedOn(0), record("observe", { page: 0, what: "scrolled" })] }).options);
  await session.drain();
  const [listed] = session.pages();
  assert.equal(listed?.url, "http://one/");
  Object.assign(listed ?? {}, { url: "mine" });
  assert.deepEqual(ofKind(session.history(), "observation")[0]?.page, { id: 0, url: "http://one/" }, "a record with no address has its page's");
  assert.equal(session.pages()[0]?.url, "http://one/");
  await session.close();
});

test("pages of a browser Foresay did not start are neither opened nor navigated", async () => {
  const session = await foresay.expectBrowser(standIn({ lines: [connected, listenedOn(0)] }).options);
  await session.ready.page;
  await assert.rejects(session.navigate("http://one/"), { code: "not-managed" });
  await assert.rejects(session.navigate("http://one/", { page: 0 }), { code: "not-managed" });
  await assert.rejects(session.openPage(), { code: "not-managed" });
  await session.close();
});

test("a browser that does not come ends the session", async () => {
  const given = standIn();
  const session = await foresay.expectBrowser({ ...given.options, timeouts: { browser: 200 } });
  await assert.rejects(session.ready.browser, { code: "browser-timeout" });
  assert.ok(!isAlive(given.engine().pid), "the engine is left");
  await assert.rejects(session.ready.page, { code: "browser-timeout" });
  assert.deepEqual(ofKind(session.history(), "error").map((event) => event.where), ["browser"]);
});

test("the launch arguments a caller changes do not change where the predictions are said to come from", async () => {
  const session = await foresay.expectBrowser(standIn({ lines: [connected, listenedOn(0), attached("161.0.1.2")] }).options);
  const asked = [...session.launchArgs];
  session.launchArgs.push("--headless=new");
  await session.drain();
  assert.deepEqual(ofKind(session.history(), "session")[0]?.flags, asked);
  await session.close();
});

test("a bundle that cannot be read is refused before an engine is started", async () => {
  const { options } = standIn();
  writeFileSync(join(options.bundle ?? "", "bundle.json"), "not json");
  await assert.rejects(foresay.expectBrowser(options), (error: ForesayError) => error.code === "engine-missing" && error.cause instanceof Error);
  assert.ok(!existsSync(join(options.bundle ?? "", "engine.json")));
});

test("a page that does not come ends the wait and not the session", async () => {
  const given = standIn({ lines: [connected] });
  const session = await foresay.expectBrowser({ ...given.options, timeouts: { page: 200 } });
  await session.ready.browser;
  await assert.rejects(session.ready.page, { code: "page-timeout" });
  assert.ok(isAlive(given.engine().pid));
  const { complete } = await session.drain();
  assert.ok(complete);
  await session.close();
});

for (const [what, lines] of [["the browser", []], ["a first page", [connected]]] as [string, object[]][]) {
  test(`a launch cancelled while ${what} is waited for ends the session`, async () => {
    const given = standIn({ lines });
    const controller = new AbortController();
    const session = await foresay.expectBrowser({ ...given.options, signal: controller.signal });
    setTimeout(() => controller.abort(), 200);
    await assert.rejects(session.ready.page, { code: "cancelled" });
    assert.deepEqual(ofKind(session.history(), "error"), [], "a cancelled wait is no error");
    assert.ok(!isAlive(given.engine().pid), "the engine is left");
  });
}

test("a session closed, or whose engine dies, before a browser comes says so to what waits for it", async () => {
  const session = await foresay.expectBrowser(standIn().options);
  await session.close();
  await assert.rejects(session.ready.browser, { code: "closed", message: /the session ended \(closed\)/ });
  const { options } = standIn({ behaviour: { diesOnDrain: true } });
  const dying = await foresay.expectBrowser(options);
  void dying.drain();
  await assert.rejects(dying.ready.browser, { code: "engine-exited" });
});

test("the browser's time begins when the engine has booted", async () => {
  const given = standIn({ behaviour: { isSilent: true } });
  await assert.rejects(foresay.expectBrowser({ ...given.options, timeouts: { browser: 100, engine: 1500 } }), { code: "engine-timeout" });
});

const STARTS_THAT_FAIL: [string, Behaviour, string][] = [["ends before it is ready", { dies: "no NVDA here" }, "engine-failed"], ["never boots", { isSilent: true }, "engine-timeout"]];

for (const [what, behaviour, code] of STARTS_THAT_FAIL) {
  test(`an engine that ${what} fails the wait for a browser with ${code}, and is not left`, async () => {
    const given = standIn({ behaviour });
    await assert.rejects(foresay.expectBrowser({ ...given.options, timeouts: { engine: 1500 } }), { code });
    assert.ok(!isAlive(given.engine().pid), "the engine is left");
  });
}

test("nothing is started for a wait cancelled before it begins, or with no runtime to be had", async () => {
  const cancelled = standIn();
  await assert.rejects(foresay.expectBrowser({ ...cancelled.options, signal: AbortSignal.abort() }), { code: "cancelled" });
  assert.ok(!existsSync(join(cancelled.options.bundle ?? "", "engine.json")), "an engine was started");
  const bundle = mkdtempSync(join(tmpdir(), "ae-expect-file-"));
  writeFileSync(join(bundle, "bundle.json"), "{}");
  writeFileSync(join(bundle, "python"), "");
  await assert.rejects(foresay.expectBrowser({ bundle }), (error: ForesayError) => error.code === "engine-failed" && error.cause instanceof Error);
});
