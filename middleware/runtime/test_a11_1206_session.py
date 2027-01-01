"""A11-1206: the SDK alone, with no test runner and no Playwright launch. A session opens the local site (`test-site/`) in a real browser with the runtime, gives the first announcement and the ones after each key,
follows a second tab and a page a page opens, drains, closes, and leaves no process and no profile. The keys are pressed by a DevTools client of the test's own, as a person presses them.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, tempfile, unittest

from test_replay import DOWNLOADS, HAVE

NODE = shutil.which('node')
RUNTIME = pathlib.Path(__file__).resolve().parent
MIDDLEWARE = RUNTIME.parent
BUNDLED = (pathlib.Path(DOWNLOADS) / 'python' / 'bin' / 'python3').exists()


def bundle_over(downloads, folder):
    """A bundle in `folder` that is `downloads` with this checkout's runtime in it."""
    for source, target, but in ((pathlib.Path(downloads), folder, 'middleware'), (pathlib.Path(downloads) / 'middleware', folder / 'middleware', 'runtime')):
        target.mkdir(exist_ok=True)
        for entry in source.iterdir() if source.is_dir() else ():
            if entry.name != but: (target / entry.name).symlink_to(entry)
    (folder / 'middleware' / 'runtime').symlink_to(RUNTIME)
    return folder


DRIVE = r"""
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
const { foresay } = await import(process.cwd() + "/src/core.ts");
const { serve } = await import(process.cwd() + "/test-site/serve.mjs");

let executablePath = process.env.AE_CHROME;
if (!executablePath) {
  try { executablePath = (await import("@playwright/test")).chromium.executablePath(); } catch {}
}
if (!executablePath || !existsSync(executablePath)) { console.log(JSON.stringify({ skip: "no Chromium" })); process.exit(0); }

const options = { executablePath, bundle: process.env.AE_TRIAL_BUNDLE, headless: true, sandbox: false };
const within = (promise, what, ms = 60000) => { let timer; return Promise.race([promise, new Promise((_, no) => { timer = setTimeout(() => no(new Error("timed out: " + what)), ms); })]).finally(() => clearTimeout(timer)); };
const profiles = () => readdirSync(tmpdir()).filter((name) => name.startsWith("foresay-profile-"));
const alive = (pid) => { try { return !/^State:\s+Z/m.test(readFileSync(`/proc/${pid}/status`, "utf8")); } catch { return false; } };
/** Every process under this one. */
function below(root = process.pid) {
  const children = new Map();
  for (const pid of readdirSync("/proc").filter((name) => /^\d+$/.test(name))) {
    try { const parent = Number(/^PPid:\s+(\d+)/m.exec(readFileSync(`/proc/${pid}/status`, "utf8"))[1]); children.set(parent, [...(children.get(parent) ?? []), Number(pid)]); } catch {}
  }
  const walk = (pid) => (children.get(pid) ?? []).flatMap((child) => [child, ...walk(child)]);
  return walk(root);
}
/** Waits a while for each of `pids` to end: a child of a child is reaped by another. */
async function left(pids) {
  for (let i = 0; i < 100 && pids.some(alive); i += 1) await new Promise((done) => setTimeout(done, 100));
  return pids.filter(alive).map((pid) => readFileSync(`/proc/${pid}/cmdline`, "utf8").slice(0, 200));
}

/** A DevTools client of the test's own, over the browser's port: it presses keys as a person does. */
async function devtools(session) {
  const profile = session.history().find((e) => e.kind === "session").flags.find((f) => f.startsWith("--user-data-dir=")).split("=")[1];
  const [port, path] = readFileSync(profile + "/DevToolsActivePort", "utf8").split("\n");
  const ws = new WebSocket(`ws://127.0.0.1:${port}${path}`);
  await new Promise((done, fail) => { ws.onopen = done; ws.onerror = fail; });
  const waiting = new Map(); let id = 0;
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); waiting.get(m.id)?.(m.result); };
  const send = (method, params = {}, sessionId) => new Promise((done) => { id += 1; waiting.set(id, done); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  const page = async (ending) => {
    const { targetInfos } = await send("Target.getTargets");
    const { targetId } = targetInfos.find((t) => t.type === "page" && new URL(t.url).pathname.endsWith(ending));
    const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
    await send("Page.bringToFront", {}, sessionId);
    return async (key, code, windowsVirtualKeyCode, text) => {
      await send("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key, code, windowsVirtualKeyCode, text }, sessionId);
      await send("Input.dispatchKeyEvent", { type: "keyUp", key, code, windowsVirtualKeyCode }, sessionId);
    };
  };
  return { page, send, close: () => ws.close() };
}

const got = {};
const site = await serve();
const before = { listeners: process.listenerCount("exit") };

{
  const session = await foresay.launch(options);
  const heard = [], all = [], hearers = new Set();
  session.on("speech", (e) => { heard.push(e.text); for (const hear of hearers) hear(); });
  const iterated = (async () => { for await (const event of session.events({ since: 0 })) all.push(event); })();
  /** Waits for speech that holds `words`. */
  const said = (words) => within(new Promise((done) => {
    const look = () => { if (heard.some((text) => text.includes(words))) { hearers.delete(look); done(); } };
    hearers.add(look); look();
  }), "speech of " + words + " in " + JSON.stringify(heard));

  await session.navigate(site.url);
  await said("heading, level 1, Hello");
  const client = await devtools(session);
  const press = await client.page("/");
  await press("Tab", "Tab", 9); await said("Second page, link");
  await press("Tab", "Tab", 9); await said("Name, edit");
  await press("Tab", "Tab", 9); await said("protected");
  await press("Tab", "Tab", 9); await said("Save, button");
  await press("Enter", "Enter", 13, "\r"); await said("Name is required"); await said("Saved nothing");
  await press("Tab", "Tab", 9); await said("Open in a new tab");
  await press("Enter", "Enter", 13, "\r"); await said("Second, document");      // a page the page opened
  await within((async () => { while (session.pages().length < 2) await new Promise((done) => setTimeout(done, 50)); })(), "the opened page to be listed");
  const popup = session.pages().find((p) => !p.managed);
  got.popupRefused = await session.navigate(site.url, { page: popup }).then(() => null, (error) => error.code);
  const own = await session.openPage();
  heard.length = 0;
  await session.navigate(site.url + "second.html", { page: own }); await said("Second, document");
  got.pages = session.pages().map(({ id, url, managed }) => ({ id, path: new URL(url).pathname, managed }));
  got.drain = await session.drain();
  got.again = (await session.drain()).complete;
  client.close();

  const processes = below();
  got.started = processes.length;
  await Promise.all([session.close(), session.close()]);
  await within(iterated, "the iterator to end");
  got.left = await left(processes);
  got.profilesLeft = profiles();
  got.gaps = all.filter((e) => e.kind === "gap").map((e) => e.source);
  got.events = all.map(({ source, ...event }) => event);
  got.history = session.history().at(-1);
  got.owns = session.owns;
}

{      // ten sessions, one after another
  const processes = new Set();
  for (let i = 0; i < 10; i += 1) {
    const session = await foresay.launch(options);
    for (const pid of below()) processes.add(pid);
    await session.close();
  }
  got.repeats = { left: await left([...processes]), profiles: profiles(), exitListeners: process.listenerCount("exit") - before.listeners };
}

for (const how of ["engine", "browser"]) {      // each process dies under a session
  const session = await foresay.launch(options);
  const events = [];
  const iterated = (async () => { for await (const event of session.events()) events.push(event); })();
  const processes = below();
  if (how === "engine") process.kill(processes.find((pid) => readFileSync(`/proc/${pid}/cmdline`, "utf8").includes("main.py")), "SIGKILL");
  else { const client = await devtools(session); client.send("Browser.close"); }
  await within(iterated, "the session to end with its " + how);
  await session.close();
  got[how] = { events: events.filter((e) => ["error", "gap", "status"].includes(e.kind)).map((e) => [e.kind, e.reason ?? e.status ?? e.where]), left: await left(processes), profiles: profiles(), drain: (await session.drain()).incomplete };
}

{      // a launch that is cancelled
  const controller = new AbortController();
  const launching = foresay.launch({ ...options, signal: controller.signal });
  const processes = below();
  controller.abort();
  got.cancelled = { code: await launching.then(() => null, (error) => error.code), started: processes.length, left: await left(processes), profiles: profiles() };
}

await site.close();
await new Promise((done) => setTimeout(done, 100));
got.resources = process.getActiveResourcesInfo().filter((kind) => !["TTYWrap", "PipeWrap", "FSReqCallback", "FileHandle", "Immediate"].includes(kind));
console.log(JSON.stringify({ got }));
"""


@unittest.skipUnless(NODE, 'node is not installed')
@unittest.skipUnless(HAVE and BUNDLED, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS (middleware/bundle/build.sh --layout-only)")
class ASessionWithNoTestRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isdir('/proc'): raise unittest.SkipTest('the processes are read from /proc: Linux only')
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(made.cleanup)
        folder = pathlib.Path(made.name)
        (folder / 'tmp').mkdir(); (folder / 'bundle').mkdir()
        env = {**os.environ, 'AE_TRIAL_BUNDLE': str(bundle_over(DOWNLOADS, folder / 'bundle')), 'TMPDIR': str(folder / 'tmp')}
        ran = subprocess.run([NODE, '--input-type=module', '-e', DRIVE], capture_output=True, text=True, timeout=600, cwd=MIDDLEWARE, env=env)
        if ran.returncode: raise RuntimeError(ran.stderr[-4000:])
        said = json.loads(ran.stdout)
        if 'skip' in said: raise unittest.SkipTest(said['skip'])
        cls.got = said['got']

    def speech(self):
        return [event['text'] for event in self.got['events'] if event['kind'] == 'speech']

    def test_the_first_announcement_and_those_after_each_key_are_heard_in_order(self):
        spoken = ' / '.join(self.speech())
        places = [spoken.find(words) for words in ('heading, level 1, Hello', 'Second page, link', 'Name, edit', 'protected', 'Save, button', 'Name is required', 'Saved nothing', 'Open in a new tab')]
        self.assertNotIn(-1, places, spoken)
        self.assertEqual(places, sorted(places), spoken)

    def test_the_events_are_numbered_with_no_holes_and_name_their_page_and_browser(self):
        events = self.got['events']
        self.assertEqual([event['seq'] for event in events], list(range(1, len(events) + 1)))
        self.assertEqual({event['v'] for event in events}, {1})
        self.assertEqual(len({event['session'] for event in events}), 1)
        self.assertEqual(len({event['browser'] for event in events}), 1)
        self.assertRegex(events[0]['browser'], r'^\d+\.')
        self.assertTrue(all(event['page'] and event['page']['url'] for event in events if event['kind'] == 'speech'))
        self.assertEqual({event['prediction'] for event in events if event['kind'] in ('speech', 'list', 'flag')}, {'predicted'})
        self.assertEqual([event['status'] for event in events if event['kind'] == 'status' and event['status'] != 'browser-reached'], ['engine-ready', 'browser-ready', 'page-ready', 'closed'])
        provenance = next(event for event in events if event['kind'] == 'session')
        self.assertEqual((provenance['viewport'], provenance['nvda'][:8]), ({'width': 1920, 'height': 1009, 'measured': True}, 'release-'))
        self.assertEqual([event for event in events if event['kind'] == 'error'], [])

    def test_the_lists_of_the_page_come_as_events(self):
        self.assertIn(2, [event['counts'].get('headings') for event in self.got['events'] if event['kind'] == 'list'])

    def test_a_page_the_page_opened_is_heard_and_is_not_foresays_to_navigate(self):
        self.assertEqual(self.got['popupRefused'], 'not-managed')
        self.assertEqual([(page['path'], page['managed']) for page in self.got['pages']], [('/', True), ('/second.html', False), ('/second.html', True)])

    def test_a_drain_says_what_it_lost_once_and_can_be_asked_for_again(self):
        drain, lost = self.got['drain'], [gap for gap in self.got['gaps'] if gap['kind'] == 'lost']
        # A page that gets its focus back as another opens tells the focus move again, which the engine reports lost (`same-node`): a drain says what its gaps say.
        self.assertEqual((drain['counts']['lostEvents'], drain['complete'], drain['incomplete']), (len(lost), not lost, ['lost-events'] if lost else []))
        self.assertEqual({gap['cause'] for gap in lost} - {'same-node'}, set())
        self.assertTrue(self.got['again'])
        self.assertGreater(self.got['drain']['counts']['keys'], 0)

    def test_close_leaves_no_process_and_no_profile(self):
        self.assertGreater(self.got['started'], 2)
        self.assertEqual((self.got['left'], self.got['profilesLeft']), ([], []))
        self.assertEqual((self.got['history']['status'], self.got['history']['reason'], self.got['owns']), ('closed', 'closed', {'browser': True, 'profile': True}))

    def test_ten_sessions_leave_no_process_profile_or_listener(self):
        self.assertEqual(self.got['repeats'], {'left': [], 'profiles': [], 'exitListeners': 0})
        self.assertEqual(self.got['resources'], [])

    def test_an_engine_that_dies_ends_the_session_and_says_why(self):
        self.assertEqual(self.got['engine'], {'events': [['error', 'engine'], ['gap', 'engine-exited'], ['status', 'engine-exited']], 'left': [], 'profiles': [], 'drain': ['engine-exited']})

    def test_a_browser_that_closes_ends_the_session_and_says_why(self):
        ended = self.got['browser']
        self.assertEqual(ended['events'][-1], ['status', 'browser-closed'])
        self.assertEqual((ended['left'], ended['profiles']), ([], []))

    def test_a_cancelled_launch_leaves_nothing(self):
        cancelled = self.got['cancelled']
        self.assertEqual((cancelled['code'], cancelled['left'], cancelled['profiles']), ('cancelled', [], []))
        self.assertGreater(cancelled['started'], 0)


if __name__ == '__main__': unittest.main()
