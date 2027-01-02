"""A11-1211: `foresay mcp` over stdio, with the MCP SDK's own client and a real browser, over the local site (`test-site/`). A DevTools client of the test's own presses the keys, as a person does.

Two servers run at once, and each is refused the other's session. One client goes by closing the server's input and one server is killed: no process or listening port is left, by PID. Ten sessions opened and closed leave
nothing. A server writes nothing under an empty HOME that `foresay open` does not.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout, a Chromium or the MCP SDK's client is missing."""
import json, os, pathlib, shutil, subprocess, tempfile, unittest

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_replay import DOWNLOADS, HAVE

DRIVE = r"""
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync } from "node:fs";
import { createServer } from "node:http";
import { connect } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";

let Client, StdioClientTransport;
try {
  ({ Client } = await import("@modelcontextprotocol/client"));
  ({ StdioClientTransport } = await import("@modelcontextprotocol/client/stdio"));
} catch { console.log(JSON.stringify({ skip: "no MCP client installed" })); process.exit(0); }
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
const profiles = (folder) => readdirSync(folder).filter((name) => name.startsWith("foresay-profile-"));
const everything = (folder) => readdirSync(folder, { recursive: true }).map(String).sort();

/** The debugging ports and addresses of the browsers whose profiles are in `folder`. */
function debuggers(folder) {
  return profiles(folder).map((name) => join(folder, name, "DevToolsActivePort")).filter((path) => existsSync(path) && readFileSync(path, "utf8").includes("\n")).map((path) => {
    const [port, route] = readFileSync(path, "utf8").split("\n");
    return { port: Number(port), address: `ws://127.0.0.1:${port}${route}` };
  });
}

/** A server of its own for a client of its own, with an empty HOME and a temporary folder of its own. */
async function server() {
  const home = mkdtempSync(join(tmpdir(), "home-")), temporary = mkdtempSync(join(tmpdir(), "tmp-"));
  const env = { ...process.env, HOME: home, TMPDIR: temporary };
  delete env.XDG_CACHE_HOME; delete env.XDG_CONFIG_HOME;
  const transport = new StdioClientTransport({ command: process.execPath, args: ["src/cli.ts", "mcp", "--browser", browser, "--no-sandbox"], env, stderr: "pipe", cwd: process.cwd() });
  let err = "";
  const client = new Client({ name: "test", version: "1" });
  await client.connect(transport);
  transport.stderr?.on("data", (data) => { err += data; });
  const call = async (name, args) => {
    const result = await client.callTool({ name, arguments: args }, { timeout: 55000 });
    return { ...result.structuredContent, isError: result.isError ?? false };
  };
  return { client, call, home, temporary, pid: transport.pid, stderr: () => err };
}

/** Every predicted text of `session` from `from` on, read until `words` are among them; and the cursor after them. */
async function heard(of, session, from, words) {
  let cursor = from;
  const texts = [];
  await until(async () => {
    const read = await of.call("read_speech", { session, cursor, waitMs: 1000 });
    if (read.isError) throw new Error("read_speech: " + JSON.stringify(read) + " after " + JSON.stringify(got.opened) + of.stderr());
    cursor = read.cursor;
    texts.push(...read.events.filter((event) => event.kind === "speech").map((event) => event.predictedText));
    return texts.some((text) => text.includes(words));
  }, `"${words}" in ${JSON.stringify(texts)}`);
  return { texts, cursor };
}

/** Presses Tab in the page of the one browser of `folder`, by a DevTools client of the test's own. */
async function tab(folder) {
  const [{ address }] = debuggers(folder);
  const ws = new WebSocket(address);
  await new Promise((done, fail) => { ws.onopen = done; ws.onerror = fail; });
  const waiting = new Map(); let id = 0;
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); waiting.get(m.id)?.(m.result); };
  const send = (method, params = {}, sessionId) => new Promise((done) => { id += 1; waiting.set(id, done); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  const { targetInfos } = await send("Target.getTargets");
  const { sessionId } = await send("Target.attachToTarget", { targetId: targetInfos.find((target) => target.type === "page").targetId, flatten: true });
  await send("Page.bringToFront", {}, sessionId);
  for (const type of ["rawKeyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, sessionId);
  ws.close();
}

const site = await serve();
const silent = createServer(() => {});
await new Promise((done) => silent.listen(0, "127.0.0.1", done));
const got = {};
const first = await server(), second = await server();
got.tools = (await first.client.listTools()).tools.map((tool) => tool.name).sort();

const opened = await first.call("open_session", { url: site.url, headless: true });
const ofFirst = { session: opened.session };
got.opened = opened;
const load = await heard(first, opened.session, opened.cursor, "heading, level 1, Hello");
got.headings = await first.call("list_headings", ofFirst);
got.links = await first.call("list_links", ofFirst);
got.flags = await first.call("list_flags", ofFirst);
await tab(first.temporary);
got.afterTab = (await heard(first, opened.session, load.cursor, "Second page, link")).texts;
got.focus = await first.call("current_focus", ofFirst);

const other = await second.call("open_session", { url: site.url, headless: true });
got.crossed = [await second.call("read_speech", { session: opened.session, cursor: 0 }), await first.call("close_session", { session: other.session })].map((answer) => answer.code);
await heard(second, other.session, other.cursor, "heading, level 1, Hello");

const closing = { started: below(first.pid), ports: debuggers(first.temporary).map((found) => found.port) };
got.closed = await first.call("close_session", ofFirst);
got.afterClose = { ports: await Promise.all(closing.ports.map(listening)), profiles: profiles(first.temporary), processes: (await left(closing.started)), had: [closing.started.length, closing.ports.length] };

got.silent = await first.call("open_session", { url: `http://127.0.0.1:${silent.address().port}/`, headless: true });
got.afterSilent = { profiles: profiles(first.temporary) };
silent.closeAllConnections(); silent.close();

const rounds = [];
for (let i = 0; i < 10; i += 1) {
  const round = await first.call("open_session", { url: site.url, headless: true });
  rounds.push(...below(first.pid));
  await first.call("close_session", { session: round.session });
}
got.tenTimes = { processes: await left([...new Set(rounds)]), profiles: profiles(first.temporary) };

/** What is left of `of` once `end` has ended it. */
async function ended(of, end) {
  const started = [of.pid, ...below(of.pid)], ports = debuggers(of.temporary).map((found) => found.port);
  await end();
  return { had: [started.length, ports.length], processes: await left(started), ports: await Promise.all(ports.map(listening)), profiles: profiles(of.temporary) };
}
await first.call("open_session", { url: site.url, headless: true });
got.inputClosed = await ended(first, () => first.client.close());
got.killed = await ended(second, async () => process.kill(second.pid, "SIGKILL"));
await second.client.close().catch(() => {});

const home = mkdtempSync(join(tmpdir(), "home-")), temporary = mkdtempSync(join(tmpdir(), "tmp-"));
const env = { ...process.env, HOME: home, TMPDIR: temporary };
delete env.XDG_CACHE_HOME; delete env.XDG_CONFIG_HOME;
const open = spawn(process.execPath, ["src/cli.ts", "open", site.url, "--browser", browser, "--headless", "--no-sandbox"], { env, stdio: ["ignore", "pipe", "pipe"] });
let out = "";
open.stdout.on("data", (data) => { out += data; });
await until(() => out.includes("heading, level 1, Hello"), "foresay open: " + out);
open.kill("SIGINT");
await new Promise((done) => open.on("close", done));
got.homes = { open: everything(home), first: everything(first.home), second: everything(second.home) };

await site.close();
console.log(JSON.stringify({ got }));
process.exit(0);
"""


@unittest.skipUnless(NODE, 'node is not installed')
@unittest.skipUnless(HAVE and BUNDLED, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS (middleware/bundle/build.sh --layout-only)")
class ForesayMcp(unittest.TestCase):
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

    def test_a_client_opens_reads_from_a_cursor_and_asks_for_headings_links_and_flags(self):
        got = self.got
        self.assertEqual(got['tools'], ['close_session', 'current_focus', 'list_flags', 'list_headings', 'list_links', 'open_session', 'read_speech'])
        self.assertFalse(got['opened']['isError'] or got['opened']['loading'], got['opened'])
        self.assertIn('Hello', ' '.join(item['name'] for item in got['headings']['items']), got['headings'])
        self.assertIn('Second page', ' '.join(item['name'] for item in got['links']['items']), got['links'])
        self.assertEqual((got['flags']['isError'], got['flags']['complete'], got['flags']['incomplete']), (False, True, []), got['flags'])
        self.assertTrue(any('Second page, link' in text for text in got['afterTab']), got['afterTab'])
        self.assertFalse(any('heading, level 1' in text for text in got['afterTab']), 'the cursor gave the load again')
        self.assertIn('Second page, link', got['focus']['speech']['predictedText'], got['focus'])

    def test_a_server_that_never_answers_fails_the_open_and_leaves_no_session(self):
        got = self.got['silent']
        self.assertEqual((got['isError'], got['code']), (True, 'browser-timeout'), got)
        self.assertEqual(self.got['afterSilent']['profiles'], [])

    def test_two_clients_do_not_see_each_others_sessions(self):
        self.assertEqual(self.got['crossed'], ['unknown-session', 'unknown-session'])

    def test_a_closed_session_leaves_nothing_and_ten_of_them_leave_nothing(self):
        got = self.got['afterClose']
        self.assertTrue(self.got['closed']['closed'])
        self.assertTrue(got['had'][0] >= 2 and got['had'][1] == 1, got['had'])
        self.assertEqual((got['processes'], got['ports'], got['profiles']), ([], [False], []))
        self.assertEqual(self.got['tenTimes'], {'processes': [], 'profiles': []})

    def test_a_client_that_goes_leaves_nothing_running(self):
        got = self.got['inputClosed']
        self.assertTrue(got['had'][0] >= 3 and got['had'][1] == 1, got['had'])
        self.assertEqual((got['processes'], got['ports'], got['profiles']), ([], [False], []))

    def test_a_server_that_is_killed_leaves_no_process_or_port(self):
        got = self.got['killed']      # its browser's profile stays until Foresay's next start, as docs/mcp.md says
        self.assertTrue(got['had'][0] >= 3 and got['had'][1] == 1, got['had'])
        self.assertEqual((got['processes'], got['ports']), ([], [False]))

    def test_nothing_is_registered_in_anybodys_settings(self):
        homes = self.got['homes']
        for name in ('first', 'second'):
            self.assertEqual([path for path in homes[name] if path not in homes['open'] and not path.startswith('.pki')], [], homes)


if __name__ == '__main__':
    unittest.main()
