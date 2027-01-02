"""A11-1210: `foresay record` and `foresay replay` in a real browser with the runtime. The commands run as a person runs them, over pages made here, and a DevTools client of the test's own types. Passwords and tokens
are typed, one of them edited in the middle, and the unpacked bytes of the file and all that was printed are searched for them. The stored predictions are played back, and the engine rows are run again.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing."""
import gzip, json, os, pathlib, re, shutil, stat, subprocess, tempfile, unittest

import main

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_replay import DOWNLOADS, HAVE

PASSWORD, TOKEN, EDITED, QUERY = 'Sw0rdfishPw', 'tk9f8e7d6c5b4a', 'hunter2', 'querysecret'

DRIVE = r"""
import { spawn } from "node:child_process";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";

let browser = process.env.AE_CHROME;
if (!browser) {
  try { browser = (await import("@playwright/test")).chromium.executablePath(); } catch {}
}
if (!browser || !existsSync(browser)) { console.log(JSON.stringify({ skip: "no Chromium" })); process.exit(0); }

const [OUT, PASSWORD, TOKEN, EDITED, QUERY] = process.argv.slice(1);
const pause = (ms = 50) => new Promise((done) => setTimeout(done, ms));
async function until(found, what, ms = 60000) {
  for (const end = Date.now() + ms; Date.now() < end; await pause()) { const value = await found(); if (value) return value; }
  throw new Error("timed out: " + what);
}
const folders = (prefix) => readdirSync(tmpdir()).filter((name) => name.startsWith(prefix));
const recordingFolders = () => folders("foresay-recording-");

const page = (title, body) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title}</title></head><body><main>${body}</main></body></html>`;
const PAGES = {
  "/": page("Shop", `<h1>Hello</h1><a href="second.html">Second page</a> <a href="/">This page</a>
<label>Token <input type="text" id="token"></label> <label>Nickname <input type="text" id="nick"></label> <label>Password <input type="password" id="password"></label>
<button type="button" id="save">Save</button><div aria-live="polite" id="live"></div>
<script>document.getElementById("save").addEventListener("click", () => {
  document.getElementById("live").textContent = "Saved " + document.getElementById("token").value + " for " + document.getElementById("nick").value;
});</script>`),
  "/second.html": page("Second", `<h1>Second page</h1><a href="/">Back</a>`),
};
const server = createServer((request, response) => {
  const found = PAGES[new URL(request.url, "http://localhost").pathname];
  response.writeHead(found ? 200 : 404, { "content-type": "text/html; charset=utf-8" }).end(found ?? "not found");
});
await new Promise((done) => server.listen(0, "127.0.0.1", done));
const site = `http://127.0.0.1:${server.address().port}/?ref=${QUERY}`;

function cli(args) {
  const child = spawn(process.execPath, ["src/cli.ts", ...args], { stdio: ["ignore", "pipe", "pipe"] });
  const run = { child, out: "", err: "" };
  child.stdout.on("data", (data) => { run.out += data; });
  child.stderr.on("data", (data) => { run.err += data; });
  run.ended = new Promise((done) => child.on("close", (code, signal) => done(signal ?? code)));
  run.said = (words, times = 1) => until(() => run.out.split(words).length > times, `"${words}" ${times} times in ${run.out}\n${run.err}`);
  return run;
}
const record = (file, more = []) => cli(["record", site, "--output", file, "--browser", browser, "--headless", "--no-sandbox", ...more]);
const ran = async (args) => { const run = cli(args); const code = await run.ended; return { code, out: run.out, err: run.err }; };

async function devtools() {
  const file = await until(() => folders("foresay-profile-").map((name) => join(tmpdir(), name, "DevToolsActivePort")).find((path) => existsSync(path) && readFileSync(path, "utf8").includes("\n")), "the browser's port");
  const [port, path] = readFileSync(file, "utf8").split("\n");
  const ws = new WebSocket(`ws://127.0.0.1:${port}${path}`);
  await new Promise((done, fail) => { ws.onopen = done; ws.onerror = fail; });
  const waiting = new Map(); let id = 0;
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); waiting.get(m.id)?.(m.result); };
  const send = (method, params = {}, sessionId) => new Promise((done) => { id += 1; waiting.set(id, done); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  const { targetInfos } = await send("Target.getTargets");
  const { sessionId } = await send("Target.attachToTarget", { targetId: targetInfos.find((t) => t.type === "page").targetId, flatten: true });
  await send("Page.bringToFront", {}, sessionId);
  const key = async (name, windowsVirtualKeyCode, text) => {
    await send("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key: name, windowsVirtualKeyCode, text }, sessionId);
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: name, windowsVirtualKeyCode }, sessionId);
    await pause(120);
  };
  const type = async (words) => { for (const c of words) await key(c, c.toUpperCase().charCodeAt(0), c); };
  return { send, key, type, tab: () => key("Tab", 9), enter: () => key("Enter", 13, "\r"), left: () => key("ArrowLeft", 37), close: () => ws.close() };
}

async function typeSecrets(run) {
  await run.said("heading, level 1, Hello");
  const client = await devtools();
  await client.tab(); await run.said("Second page, link");
  await client.enter(); await run.said("Second, document");
  await client.tab(); await run.said("Back, link");
  await client.enter(); await run.said("heading, level 1, Hello", 2);
  await client.tab(); await run.said("visited");
  await client.tab(); await run.said("This page, ");
  await client.tab(); await run.said("Token, edit");
  await client.type(TOKEN);
  await client.tab(); await run.said("Nickname, edit");
  await client.type(EDITED.slice(0, 3) + EDITED.slice(5)); await client.left(); await client.left(); await client.type(EDITED.slice(3, 5));
  await client.tab(); await run.said("Password, edit");
  await client.type(PASSWORD);
  await client.tab(); await run.said("Save, button");
  await client.enter(); await run.said("Saved ");
  await pause(1500);
  client.close();
}

const got = {};
const file = join(OUT, "typed.foresay");
{
  const run = record(file, ["--with-input"]);
  await typeSecrets(run);
  run.child.kill("SIGINT");
  got.record = { code: await run.ended, out: run.out, err: run.err, mode: statSync(file).mode & 0o777, part: existsSync(file + ".part"), folders: recordingFolders() };
}
got.replay = await ran(["replay", file]);
got.events = await ran(["replay", file, "--jsonl"]);
got.again = await ran(["replay", file, "--recompute", "--jsonl"]);
got.foldersAfterReplay = recordingFolders();
got.existing = await ran(["record", site, "--output", file, "--browser", browser, "--headless", "--no-sandbox"]);

/** A recording of the first page alone, ended by `end`. */
async function ending(name, end) {
  const path = join(OUT, name + ".foresay");
  const run = record(path, ["--with-input"]);
  await run.said("heading, level 1, Hello");
  await end(run);
  const code = await run.ended;
  await pause(500);
  got[name] = { code, err: run.err, there: existsSync(path), part: existsSync(path + ".part"), folders: recordingFolders(), replay: await ran(["replay", existsSync(path) ? path : path + ".part"]) };
}
const engineOf = (pid) => readdirSync("/proc").filter((n) => /^\d+$/.test(n)).map(Number).find((child) => {
  try { return new RegExp(`^PPid:\\s+${pid}$`, "m").test(readFileSync(`/proc/${child}/status`, "utf8")) && readFileSync(`/proc/${child}/cmdline`, "utf8").includes("main.py"); } catch { return false; }
});
await ending("twice", async (run) => { process.kill(engineOf(run.child.pid), "SIGSTOP"); run.child.kill("SIGINT"); await pause(700); run.child.kill("SIGINT"); });
await ending("browserClosed", async () => { const client = await devtools(); void client.send("Browser.close"); });
await ending("engineDied", (run) => { process.kill(engineOf(run.child.pid), "SIGKILL"); });
await ending("killed", (run) => { run.child.kill("SIGKILL"); });
got.afterKill = { ran: await ran(["replay", file, "--recompute"]), folders: recordingFolders() };

server.close(); server.closeAllConnections();
console.log(JSON.stringify({ got }));
"""


def timeless(out):
    """The lines with each time as `+T`, and the query's value, which the file holds as a code, as `Q`."""
    return [re.sub(r'ref=\w+', 'ref=Q', re.sub(r'\+\d+\.\d\ds', '+T', line)) for line in out.splitlines()]


def words(jsonl):
    return [event['text'] for event in map(json.loads, jsonl.splitlines()) if event['kind'] == 'speech']


@unittest.skipUnless(NODE, 'node is not installed')
@unittest.skipUnless(HAVE and BUNDLED, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS (middleware/bundle/build.sh --layout-only)")
class ForesayRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isdir('/proc'): raise unittest.SkipTest('the processes are read from /proc: Linux only')
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(shutil.rmtree, made.name, True)
        folder = pathlib.Path(made.name)
        for name in ('t', 'bundle', 'out'): (folder / name).mkdir()
        env = {**os.environ, 'ANNOUNCEMENT_EMULATOR_BUNDLE': str(bundle_over(DOWNLOADS, folder / 'bundle')), 'TMPDIR': str(folder / 't')}
        env.pop('FORESAY_BROWSER', None)
        ran = subprocess.run([NODE, '--input-type=module', '-e', DRIVE, str(folder / 'out'), PASSWORD, TOKEN, EDITED, QUERY], capture_output=True, text=True, timeout=900, cwd=MIDDLEWARE, env=env)
        if ran.returncode: raise RuntimeError(ran.stderr[-6000:])
        said = json.loads(ran.stdout)
        if 'skip' in said: raise unittest.SkipTest(said['skip'])
        cls.got = said['got']
        cls.bytes = gzip.decompress((folder / 'out' / 'typed.foresay').read_bytes()).decode()

    def test_a_recording_is_written_whole_and_readable_by_its_owner_alone(self):
        record = self.got['record']
        self.assertEqual((record['code'], record['mode'], record['part'], record['folders']), (130, 0o600, False, []), record['err'])
        self.assertIn('What you type is masked, on this screen too.', record['err'])
        self.assertRegex(record['err'], r'the recording is in .*typed\.foresay, and is complete')
        end = json.loads(self.bytes.splitlines()[-1])['end']
        self.assertEqual((end['complete'], end['fullyMasked']), (True, True), end)
        self.assertGreater(end['input'], 10)

    def test_no_password_token_or_query_value_is_in_the_file_or_on_the_screen(self):
        places = {'the file': self.bytes, **{f'{name} {stream}': self.got[name][stream] for name in ('record', 'replay', 'events', 'again') for stream in ('out', 'err')}}
        for where, text in places.items():
            for secret in (PASSWORD, TOKEN, EDITED, QUERY):
                if secret == QUERY and where.startswith('record '): continue      # the screen of `record` shows the address the person typed, as `open` does
                with self.subTest(where=where, secret=secret): self.assertNotIn(secret.lower(), text.lower())

    def test_replay_prints_the_stored_predictions_as_they_were_printed_under_their_label(self):
        replay = self.got['replay']
        self.assertEqual(replay['code'], 0, replay['err'])
        self.assertEqual(timeless(replay['out']), timeless(self.got['record']['out']))
        for line in ('never evidence', 'stored predictions'): self.assertIn(line, replay['err'])

    def test_the_engine_run_again_says_the_same_words_in_the_same_order(self):
        again = self.got['again']
        self.assertEqual(again['code'], 0, again['err'])
        self.assertIn('recomputed with engine ', again['err'])
        stored = words(self.got['events']['out'])
        self.assertTrue(any(re.search(r'This page, .*link', text) for text in stored), stored)
        self.assertTrue(any('visited' in text for text in stored), stored)
        self.assertIn('star', stored)      # what NVDA says for a character typed into a protected field
        self.assertTrue(any('bullet' in text for text in stored), stored)
        self.assertEqual(words(again['out']), stored)
        self.assertEqual(self.got['foldersAfterReplay'], [])

    def test_a_file_that_is_there_is_refused_before_anything_starts(self):
        existing = self.got['existing']
        self.assertEqual((existing['code'], existing['out']), (1, ''))
        self.assertIn('is there already', existing['err'])
        self.assertIn('--force', existing['err'])

    def test_each_ending_leaves_a_file_that_says_how_whole_it_is_and_no_private_folder(self):
        for name, code, words_said in (('twice', 130, 'is incomplete'), ('browserClosed', 0, None), ('engineDied', 1, 'the engine ended')):
            with self.subTest(name):
                ending = self.got[name]
                self.assertEqual((ending['code'], ending['there'], ending['part'], ending['folders']), (code, True, False, []), ending['err'])
                self.assertEqual(ending['replay']['code'], 0, ending['replay']['err'])
                if words_said: self.assertIn(words_said, ending['replay']['err'])
                else: self.assertNotIn('is incomplete', ending['replay']['err'])

    def test_a_killed_command_leaves_a_part_file_that_is_refused_and_the_next_start_removes_its_folder(self):
        killed = self.got['killed']
        self.assertEqual((killed['code'], killed['there'], killed['part'], len(killed['folders'])), ('SIGKILL', False, True, 1), killed['err'])
        self.assertEqual((killed['replay']['code'], killed['replay']['out']), (1, ''))
        self.assertIn('is refused', killed['replay']['err'])
        self.assertEqual(self.got['afterKill']['folders'], [])


class Full:
    """A file on a disk that takes no more."""
    def write(self, _): raise OSError(28, 'No space left on device')
    close = flush = lambda self: self.write('')


class EngineRowsOnAFullDisk(unittest.TestCase):
    def full(self, on_lost):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        recording = main.Recording(os.path.join(folder.name, 'input.jsonl'))
        recording.file.close()
        recording.file, recording.on_lost = Full(), on_lost
        return recording

    def test_with_the_mask_the_rows_are_given_up_once_and_the_run_goes_on(self):
        lost = []
        recording = self.full(lost.append)
        for _ in range(3): recording.step('tick', arrived=1)
        recording.close()
        self.assertEqual([error.errno for error in lost], [28])

    def test_without_it_a_failed_write_raises_as_before(self):
        recording = self.full(None)
        recording.step('tick', arrived=1)
        with self.assertRaises(OSError): recording.flush()


if __name__ == '__main__': unittest.main()
