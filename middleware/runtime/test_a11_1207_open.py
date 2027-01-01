"""A11-1207: `foresay open` in a real browser with the runtime, over the local site (`test-site/`). The command runs as a person runs it, and a DevTools client of the test's own presses the keys. After Ctrl+C, a second
Ctrl+C, a closed browser, closed pages, a reader that goes, a kill of the command and a start that fails at each stage, no process, profile or listening port is left. A browser that is not Foresay's is untouched.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, tempfile, unittest

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_replay import DOWNLOADS, HAVE

DRIVE = r"""
import { spawn } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { connect } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
const { parseEvent } = await import(process.cwd() + "/src/core.ts");
const { serve } = await import(process.cwd() + "/test-site/serve.mjs");

let browser = process.env.AE_CHROME;
if (!browser) {
  try { browser = (await import("@playwright/test")).chromium.executablePath(); } catch {}
}
if (!browser || !existsSync(browser)) { console.log(JSON.stringify({ skip: "no Chromium" })); process.exit(0); }

const pause = (ms = 50) => new Promise((done) => setTimeout(done, ms));
async function until(found, what, ms = 60000) {
  for (const end = Date.now() + ms; Date.now() < end; await pause()) { const value = await found(); if (value) return value; }
  throw new Error("timed out: " + what);
}
const profiles = () => readdirSync(tmpdir()).filter((name) => name.startsWith("foresay-profile-"));
const alive = (pid) => { try { return !/^State:\s+Z/m.test(readFileSync(`/proc/${pid}/status`, "utf8")); } catch { return false; } };
function below(root) {
  const children = new Map();
  for (const pid of readdirSync("/proc").filter((name) => /^\d+$/.test(name))) {
    try { const parent = Number(/^PPid:\s+(\d+)/m.exec(readFileSync(`/proc/${pid}/status`, "utf8"))[1]); children.set(parent, [...(children.get(parent) ?? []), Number(pid)]); } catch {}
  }
  const walk = (pid) => (children.get(pid) ?? []).flatMap((child) => [child, ...walk(child)]);
  return walk(root);
}
async function left(pids) {
  for (let i = 0; i < 100 && pids.some(alive); i += 1) await pause(100);
  return pids.filter(alive).map((pid) => { try { return readFileSync(`/proc/${pid}/cmdline`, "utf8").slice(0, 200); } catch { return String(pid); } });
}
const listening = (port) => new Promise((done) => { const socket = connect(port, "127.0.0.1", () => { socket.destroy(); done(true); }); socket.on("error", () => done(false)); });

/** `foresay open` as a process of its own, with what it wrote and how it ended. */
function open(args, { env = {}, executable = browser } = {}) {
  const child = spawn(process.execPath, ["src/cli.ts", "open", ...args, "--browser", executable, "--headless", "--no-sandbox"], { env: { ...process.env, ...env }, stdio: ["ignore", "pipe", "pipe"] });
  const run = { child, out: "", err: "" };
  child.stdout.on("data", (data) => { run.out += data; });
  child.stderr.on("data", (data) => { run.err += data; });
  run.ended = new Promise((done) => child.on("close", (code, signal) => done(signal ?? code)));
  run.said = (words) => until(() => run.out.includes(words), `"${words}" in ${run.out}\n${run.err}`);
  return run;
}

/** The debugging port of the one profile there is, and its address. */
async function debugging() {
  const file = await until(() => profiles().map((name) => join(tmpdir(), name, "DevToolsActivePort")).find((path) => existsSync(path) && readFileSync(path, "utf8").includes("\n")), "the browser's port");
  const [port, path] = readFileSync(file, "utf8").split("\n");
  return { port: Number(port), address: `ws://127.0.0.1:${port}${path}` };
}

/** A DevTools client of the test's own: it presses keys as a person does. */
async function devtools() {
  const { port, address } = await debugging();
  const ws = new WebSocket(address);
  await new Promise((done, fail) => { ws.onopen = done; ws.onerror = fail; });
  const waiting = new Map(); let id = 0;
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); waiting.get(m.id)?.(m.result); waiting.delete(m.id); };
  ws.onclose = () => { for (const done of waiting.values()) done(null); };
  const send = (method, params = {}, sessionId) => new Promise((done, fail) => {
    if (ws.readyState !== 1) { done(null); return; }
    id += 1;
    const late = setTimeout(() => fail(new Error("no answer to " + method + " " + JSON.stringify(params))), 30000);
    waiting.set(id, (result) => { clearTimeout(late); done(result); });
    ws.send(JSON.stringify({ id, method, params, sessionId }));
  });
  const pages = async () => (await send("Target.getTargets")).targetInfos.filter((t) => t.type === "page");
  const keyboard = async (ending) => {
    const { targetId } = (await pages()).find((t) => new URL(t.url).pathname.endsWith(ending));
    const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
    await send("Page.bringToFront", {}, sessionId);
    return async (key, windowsVirtualKeyCode, text) => {
      await send("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key, code: key, windowsVirtualKeyCode, text }, sessionId);
      await send("Input.dispatchKeyEvent", { type: "keyUp", key, code: key, windowsVirtualKeyCode }, sessionId);
    };
  };
  return { port, send, pages, keyboard, close: () => ws.close() };
}

/** What is left of `run`, whose processes were `started` and whose browser listened on `port`. */
async function leftBy(run, started, port) {
  const code = await run.ended;
  return { code, processes: await left(started), profiles: profiles(), listening: port ? await listening(port) : false };
}

const began = Date.now();
const events = (text) => text.split("\n").filter(Boolean).map((line) => parseEvent(line));
const got = {};
const site = await serve();
const other = spawn(browser, ["--headless", "--no-sandbox", "--remote-debugging-port=0", `--user-data-dir=${mkdtempSync(join(tmpdir(), "other-"))}`, "about:blank"], { stdio: "ignore" });

const note = (words) => process.stderr.write(`[${((Date.now() - began) / 1000).toFixed(1)}s] ${words}\n`);

async function readByKeys(run) {
  await run.said("heading, level 1, Hello");
  note("loaded");
  const client = await devtools();
  note("connected");
  const press = await client.keyboard("/");
  note("keyboard");
  const tab = () => press("Tab", 9);
  await tab(); await run.said("Second page, link");
  await tab(); await run.said("Name, edit");
  await press("q", 81, "q");
  await until(() => /"cause":"typed"|  typed /.test(run.out), "the echo of the key");
  await tab(); await run.said("protected");
  await tab(); await run.said("Save, button");
  await press("Enter", 13, "\r"); await run.said("Name is required"); await run.said("Saved nothing");
  await tab(); await run.said("Open in a new tab");
  await press("Enter", 13, "\r"); await run.said("Second, document");
  const opened = await client.keyboard("second.html");
  await opened("Tab", 9); await run.said("Back, link");
  await opened("Enter", 13, "\r"); await until(() => run.out.split("heading, level 1, Hello").length > 2, "the page the link led to");
  return client;
}

for (const form of ["lines", "events"]) {      // Ctrl+C after a reading by keys
  const run = open([site.url, ...(form === "events" ? ["--jsonl"] : [])]);
  const client = await readByKeys(run);
  const started = below(run.child.pid);
  client.close();
  run.child.kill("SIGINT");
  got[form] = { started: started.length, ...(await leftBy(run, started, client.port)), out: run.out, err: run.err };
}
got.events.parsed = events(got.events.out).map(({ kind, text, status, reason, incomplete }) => ({ kind, text, status, reason, incomplete }));

async function ending(name, end, args = ["--jsonl"]) {
  note(name);
  const run = open([site.url, ...args]);
  await run.said("heading, level 1, Hello");
  const client = await devtools();
  const started = below(run.child.pid);
  await end(run, client);
  client.close();
  const stuck = setTimeout(() => { note(name + " did not end: " + run.err); run.child.kill("SIGKILL"); }, 30000);
  got[name] = { ...(await leftBy(run, started, client.port)), out: run.out, err: run.err };
  clearTimeout(stuck);
}
await ending("twice", async (run) => {
  const engine = below(run.child.pid).find((pid) => readFileSync(`/proc/${pid}/cmdline`, "utf8").includes("main.py"));
  process.kill(engine, "SIGSTOP");      // the drain is not answered, so the second Ctrl+C has one to skip
  run.child.kill("SIGINT"); await pause(700); run.child.kill("SIGINT");
});
await ending("terminated", (run) => run.child.kill("SIGTERM"));
await ending("hungUp", (run) => run.child.kill("SIGHUP"));
await ending("browserClosed", (run, client) => { client.send("Browser.close"); });
await ending("pagesClosed", async (run, client) => { for (const { targetId } of await client.pages()) await client.send("Target.closeTarget", { targetId }); });
await ending("readerGone", async (run, client) => {
  run.child.stdout.destroy();
  const press = await client.keyboard("/");
  for (let i = 0; i < 20 && run.child.exitCode === null; i += 1) { press("Tab", 9); await pause(300); }
});
await ending("killed", (run) => run.child.kill("SIGKILL"));
got.afterKill = await (async () => {      // the next start removes what the killed command left
  const dead = profiles();
  const run = open([site.url]);
  await run.said("heading, level 1, Hello");
  const now = profiles();
  run.child.kill("SIGINT");
  await run.ended;
  return { dead: dead.length, stillThere: dead.filter((name) => now.includes(name)), profiles: profiles() };
})();

const scripts = mkdtempSync(join(tmpdir(), "scripts-"));
const script = (name, body) => { const path = join(scripts, name); writeFileSync(path, "#!/bin/sh\n" + body + "\n"); chmodSync(path, 0o755); return path; };
const brokenBundle = mkdtempSync(join(tmpdir(), "broken-"));
mkdirSync(join(brokenBundle, "python", "bin"), { recursive: true });
writeFileSync(join(brokenBundle, "bundle.json"), readFileSync(join(process.env.ANNOUNCEMENT_EMULATOR_BUNDLE, "bundle.json")));
writeFileSync(join(brokenBundle, "python", "bin", "python3"), "#!/bin/sh\nexit 1\n", { mode: 0o755 });
const version = 'if [ "$1" = --version ]; then echo "Chromium 161.0.0.0"; exit 0; fi';
const failures = {
  noBrowser: [[site.url], { executable: "/nowhere/chrome" }],
  browserDies: [[site.url], { executable: script("dies", version + "\nexit 1") }],
  noEngine: [[site.url], { env: { ANNOUNCEMENT_EMULATOR_BUNDLE: "/nowhere" } }],
  engineDies: [[site.url], { env: { ANNOUNCEMENT_EMULATOR_BUNDLE: brokenBundle } }],
  noServer: [["http://127.0.0.1:9/"], {}],
};
got.failures = {};
for (const [name, [args, how]] of Object.entries(failures)) {
  const run = open([...args, "--jsonl"], how);
  const started = new Set();
  const look = setInterval(() => { for (const pid of below(run.child.pid)) started.add(pid); }, 20);
  const code = await run.ended;
  clearInterval(look);
  got.failures[name] = { code, processes: await left([...started]), profiles: profiles(), kinds: events(run.out).map((e) => e.kind), err: run.err };
}
{      // Ctrl+C while it starts
  const run = open([site.url, "--jsonl"]);
  await until(() => profiles().length > 0, "the start");
  const started = below(run.child.pid);
  run.child.kill("SIGINT");
  got.cancelled = { ...(await leftBy(run, started)), out: run.out, err: run.err };
}

got.otherAlive = alive(other.pid);
other.kill("SIGKILL");
await site.close();
console.log(JSON.stringify({ got }));
"""

CLEAN = {'processes': [], 'profiles': [], 'listening': False}


@unittest.skipUnless(NODE, 'node is not installed')
@unittest.skipUnless(HAVE and BUNDLED, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS (middleware/bundle/build.sh --layout-only)")
class ForesayOpen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isdir('/proc'): raise unittest.SkipTest('the processes are read from /proc: Linux only')
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(shutil.rmtree, made.name, True)
        folder = pathlib.Path(made.name)
        (folder / 't').mkdir(); (folder / 'bundle').mkdir()
        env = {**os.environ, 'ANNOUNCEMENT_EMULATOR_BUNDLE': str(bundle_over(DOWNLOADS, folder / 'bundle')), 'TMPDIR': str(folder / 't')}
        env.pop('FORESAY_BROWSER', None)
        ran = subprocess.run([NODE, '--input-type=module', '-e', DRIVE], capture_output=True, text=True, timeout=600, cwd=MIDDLEWARE, env=env)
        if ran.returncode: raise RuntimeError(ran.stderr[-6000:])
        said = json.loads(ran.stdout)
        if 'skip' in said: raise unittest.SkipTest(said['skip'])
        cls.got = said['got']

    def left(self, name):
        return {key: self.got[name][key] for key in CLEAN}

    def assertCleanExit(self, name, code):
        self.assertEqual((self.got[name]['code'], self.left(name)), (code, CLEAN), self.got[name]['err'])

    def test_a_reading_by_keys_is_printed_in_the_reports_form_with_a_line_for_each_page(self):
        out = self.got['lines']['out']
        places = [out.find(words) for words in ('heading, level 1, Hello', 'Second page, link', 'Name, edit', 'protected', 'Save, button', 'Name is required', 'Saved nothing', 'Open in a new tab', 'Second, document', 'Back, link')]
        self.assertNotIn(-1, places, out)
        self.assertEqual(places, sorted(places), out)
        self.assertRegex(out, r'(?m)^\+\d+\.\d\ds  focus   Save, button')
        self.assertRegex(out, r'(?m)^\+\d+\.\d\ds  page    http://127\.0\.0\.1:\d+/second\.html$')
        self.assertRegex(out, r'(?m)^\+\d+\.\d\ds  lists: 2 headings, ')
        self.assertIn('never evidence', self.got['lines']['err'])
        self.assertNotIn('never evidence', out)

    def test_jsonl_writes_nothing_but_events_and_ends_with_why(self):
        parsed = self.got['events']['parsed']
        self.assertTrue(any(event['kind'] == 'speech' and 'Save, button' in event['text'] for event in parsed))
        self.assertEqual((parsed[-1]['kind'], parsed[-1]['status'], parsed[-1]['reason']), ('status', 'closed', 'closed'))

    def test_ctrl_c_ends_with_130_and_leaves_nothing(self):
        self.assertGreater(self.got['lines']['started'], 2)
        for name in ('lines', 'events', 'twice'): self.assertCleanExit(name, 130)
        self.assertIn('the drain was skipped', self.got['twice']['err'])
        self.assertCleanExit('terminated', 143)
        self.assertCleanExit('hungUp', 129)
        self.assertCleanExit('cancelled', 130)
        self.assertEqual(self.got['cancelled']['out'], '')

    def test_a_closed_browser_ends_with_0_after_a_last_drain(self):
        self.assertCleanExit('browserClosed', 0)
        last = json.loads(self.got['browserClosed']['out'].splitlines()[-1])
        self.assertEqual((last['status'], last['reason'], last.get('incomplete', [])), ('closed', 'browser-closed', []))
        self.assertCleanExit('pagesClosed', 0)

    def test_a_reader_that_goes_ends_the_session(self):
        self.assertCleanExit('readerGone', 0)

    def test_a_killed_command_leaves_no_process_and_the_next_start_removes_its_profile(self):
        killed = self.got['killed']
        self.assertEqual((killed['code'], killed['processes'], killed['listening']), ('SIGKILL', [], False))
        self.assertEqual(len(killed['profiles']), 1)
        self.assertEqual(self.got['afterKill'], {'dead': 1, 'stillThere': [], 'profiles': []})

    def test_a_start_that_fails_at_each_stage_says_what_to_do_and_leaves_nothing(self):
        wanted = {'noBrowser': 'is not a file', 'browserDies': 'the browser did not start', 'noEngine': 'foresay install', 'engineDies': 'the engine ended', 'noServer': 'ERR_'}
        for name, words in wanted.items():
            with self.subTest(name):
                failed = self.got['failures'][name]
                self.assertEqual((failed['code'], failed['processes'], failed['profiles']), (1, [], []), failed['err'])
                self.assertIn(words, failed['err'])
                self.assertRegex(failed['err'], r'(?m)^foresay: (Name another|Run `|Check the address|`npx foresay doctor`)')

    def test_a_browser_that_is_not_foresays_is_untouched(self):
        self.assertTrue(self.got['otherAlive'])


if __name__ == '__main__': unittest.main()
