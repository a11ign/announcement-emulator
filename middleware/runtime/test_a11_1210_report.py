"""A11-1210: `foresay diff` and `foresay report`. The commands record the test site twice as it is and once as a copy of it with a link added, a heading taken out and two buttons swapped, the keys pressed by a
DevTools client of the test's own, and compare and report them. A recording whose every string is markup, a script, a `style` end tag or an address to load is reported, and the page is opened in a browser
with its requests watched; the same markup with no escaping is opened first, so that a browser that would not load it cannot pass.

The first needs NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout), the second a Chromium alone; `AE_CHROME` names another Chromium to run. Each skips where what it needs is missing."""
import gzip, json, os, pathlib, shutil, subprocess, tempfile, unittest

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_replay import DOWNLOADS, HAVE

BROWSER = r"""
import { existsSync } from "node:fs";
let browser = process.env.AE_CHROME;
if (!browser) {
  try { browser = (await import("@playwright/test")).chromium.executablePath(); } catch {}
}
if (!browser || !existsSync(browser)) { console.log(JSON.stringify({ skip: "no Chromium" })); process.exit(0); }
"""

COMMANDS = BROWSER + r"""
import { spawn } from "node:child_process";
import { cpSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [OUT] = process.argv.slice(1);
const pause = (ms = 50) => new Promise((done) => setTimeout(done, ms));
async function until(found, what, ms = 60000) {
  for (const end = Date.now() + ms; Date.now() < end; await pause()) { const value = await found(); if (value) return value; }
  throw new Error("timed out: " + what);
}

function cli(args) {
  const child = spawn(process.execPath, ["src/cli.ts", ...args], { stdio: ["ignore", "pipe", "pipe"] });
  const run = { child, out: "", err: "" };
  child.stdout.on("data", (data) => { run.out += data; });
  child.stderr.on("data", (data) => { run.err += data; });
  run.ended = new Promise((done) => child.on("close", (code, signal) => done(signal ?? code)));
  run.said = (words) => until(() => run.out.includes(words), `"${words}" in ${run.out}\n${run.err}`);
  return run;
}
const ran = async (args) => { const run = cli(args); const code = await run.ended; return { code, out: run.out, err: run.err }; };

async function keyboard() {
  const file = await until(() => readdirSync(tmpdir()).filter((name) => name.startsWith("foresay-profile-")).map((name) => join(tmpdir(), name, "DevToolsActivePort")).find((path) => existsSync(path) && readFileSync(path, "utf8").includes("\n")), "the browser's port");
  const [port, path] = readFileSync(file, "utf8").split("\n");
  const ws = new WebSocket(`ws://127.0.0.1:${port}${path}`);
  await new Promise((done, fail) => { ws.onopen = done; ws.onerror = fail; });
  const waiting = new Map(); let id = 0;
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); waiting.get(m.id)?.(m.result); };
  const send = (method, params = {}, sessionId) => new Promise((done) => { id += 1; waiting.set(id, done); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  const { targetInfos } = await send("Target.getTargets");
  const { sessionId } = await send("Target.attachToTarget", { targetId: targetInfos.find((t) => t.type === "page").targetId, flatten: true });
  await send("Page.bringToFront", {}, sessionId);
  const tab = async () => {
    for (const type of ["rawKeyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, sessionId);
  };
  return { tab, close: () => ws.close() };
}

/** Records the site served by `folder`, read by five presses of Tab, into `name`. */
async function record(folder, name) {
  const { serve } = await import(pathToFileURL(join(folder, "serve.mjs")).href);
  const site = await serve();
  const file = join(OUT, name + ".foresay");
  const run = cli(["record", site.url, "--output", file, "--browser", browser, "--headless", "--no-sandbox"]);
  await run.said("heading, level 1, Hello");
  const client = await keyboard();
  for (let press = 0; press < 5; press += 1) {
    const heard = run.out.split(" focus ").length;
    await client.tab();
    await until(() => run.out.split(" focus ").length > heard, `speech after Tab ${press + 1}: ${run.out}`);
  }
  await pause(1500);
  client.close();
  run.child.kill("SIGINT");
  const code = await run.ended;
  await site.close();
  return { file, code, err: run.err };
}

const changed = join(OUT, "site");
cpSync("test-site", changed, { recursive: true });
const SAVE = '<button type="button" id="save">Save</button>', OPEN = '<button type="button" id="open">Open in a new tab</button>';
const index = readFileSync(join(changed, "index.html"), "utf8");
const edited = index.replace("<h2>Sign in</h2>\n", "").replace('Second page</a>', 'Second page</a> <a href="second.html">Help</a>')
  .replace(SAVE, "SWAPPED").replace(OPEN, SAVE).replace("SWAPPED", OPEN);
writeFileSync(join(changed, "index.html"), edited);

const got = { edits: edited !== index };
const before = await record("test-site", "before"), same = await record("test-site", "same"), after = await record(changed, "after");
got.records = [before, same, after];
got.same = await ran(["diff", before.file, same.file]);
got.diff = await ran(["diff", before.file, after.file]);
got.report = await ran(["report", after.file, "--format", "html"]);
got.mode = statSync(after.file + ".html").mode & 0o777;
got.page = readFileSync(after.file + ".html", "utf8");
console.log(JSON.stringify(got));
process.exit(0);
"""

HOSTILE_PAGE = BROWSER + r"""
import { readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
const { chromium } = await import("@playwright/test");
const { readRecording, htmlReport } = await import(process.cwd() + "/src/core.ts");

const [OUT] = process.argv.slice(1);
const asked = [];
const server = createServer((request, response) => { asked.push(request.url); response.writeHead(200).end(""); });
await new Promise((done) => server.listen(0, "127.0.0.1", done));
const outside = `http://127.0.0.1:${server.address().port}`;
const hostile = `</style></title><script src="${outside}/script.js"></script><script>document.title = "ran"; alert(1)</script><img src="${outside}/image.png" onerror="alert(2)"><link rel="stylesheet" href="${outside}/style.css"><iframe src="${outside}/frame"></iframe><meta http-equiv="refresh" content="0;url=${outside}/refresh">`;

const header = { format: "foresay-recording", v: 1, eventSchema: 1, package: hostile, engine: hostile, nvda: hostile, browserBuild: hostile, viewport: null, options: { sweeps: true, headless: true }, level: "events", inputVersion: null, typedTextMasked: true, label: hostile };
const base = { v: 1, session: "s", t: 1000, clock: "page", page: { id: 0, url: hostile }, prediction: "predicted", browser: null };
const events = [
  { ...base, seq: 1, kind: "speech", text: hostile, utterances: [hostile], cause: hostile },
  { ...base, seq: 2, kind: "list", trigger: hostile, lists: { [hostile]: [hostile] }, counts: { [hostile]: 1 } },
  { ...base, seq: 3, kind: "flag", flag: hostile, detail: hostile },
  { ...base, seq: 4, kind: "error", where: hostile, message: hostile },
];
const lines = [header, ...events.map((event) => ({ row: "event", event })), { row: "end", end: { events: events.length, input: 0, complete: true, incomplete: [], ended: hostile, fullyMasked: true } }];
const { gzipSync } = await import("node:zlib");
const file = join(OUT, "hostile.foresay");
writeFileSync(file, gzipSync(lines.map((line) => JSON.stringify(line) + "\n").join("")));

const launched = await chromium.launch({ executablePath: browser, args: ["--no-sandbox"] });
async function opened(path) {
  const page = await launched.newPage();
  const requests = [], dialogs = [];
  page.on("request", (request) => { if (request.url() !== pathToFileURL(path).href) requests.push(request.url()); });
  page.on("dialog", (dialog) => { dialogs.push(dialog.message()); void dialog.dismiss(); });
  await page.goto(pathToFileURL(path).href);
  await page.waitForTimeout(1500);
  const seen = { requests, dialogs, url: page.url(), title: await page.title(), text: await page.evaluate(() => document.body.innerText), active: await page.evaluate(() => document.querySelectorAll("script, img, iframe, link, form, a, object, embed").length) };
  await page.close();
  return seen;
}

const bare = join(OUT, "bare.html");
writeFileSync(bare, "<!doctype html><title>bare</title><body>" + hostile.replace(/<meta [^>]*>/, ""));
const control = await opened(bare);
const report = join(OUT, "hostile.html");
writeFileSync(report, htmlReport(await readRecording(file)));
const askedBefore = asked.length;
const got = await opened(report);
await launched.close();
server.close();
console.log(JSON.stringify({ control: { requests: control.requests.length, dialogs: control.dialogs.length }, got: { ...got, asked: asked.length - askedBefore, shown: got.text.includes(hostile) }, report }));
process.exit(0);
"""


def drive(case, script, env, folder):
    done = subprocess.run([NODE, '--input-type=module', '-e', script, str(folder)], cwd=MIDDLEWARE, capture_output=True, text=True, timeout=600, env=env)
    case.assertEqual(done.returncode, 0, done.stderr[-4000:] + done.stdout[-4000:])
    got = json.loads(done.stdout.strip().splitlines()[-1])
    if 'skip' in got: case.skipTest(got['skip'])
    return got


def folder_for(case):
    folder = tempfile.TemporaryDirectory()
    case.addClassCleanup(folder.cleanup)
    return pathlib.Path(folder.name)


@unittest.skipUnless(NODE and HAVE and BUNDLED, "needs node and a bundle's full layout in $EMU_DOWNLOADS (python, NVDA's source)")
class TheCommandsOverTheTestSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = folder_for(cls)
        (folder / 'bundle').mkdir()
        env = {**os.environ, 'TMPDIR': str(folder), 'ANNOUNCEMENT_EMULATOR_BUNDLE': str(bundle_over(DOWNLOADS, folder / 'bundle'))}
        cls.got = drive(cls(), COMMANDS, env, folder)

    def test_the_copy_of_the_site_was_changed_and_each_session_was_recorded(self):
        self.assertTrue(self.got['edits'])
        for record in self.got['records']: self.assertEqual(record['code'], 130, record['err'])

    def test_two_sessions_over_the_same_site_differ_in_nothing(self):
        self.assertEqual(self.got['same']['code'], 0, self.got['same']['out'] + self.got['same']['err'])
        self.assertIn('no difference in what is predicted', self.got['same']['out'])

    def test_the_comparison_shows_the_addition_the_omission_and_the_changed_order(self):
        diff = self.got['diff']
        self.assertEqual(diff['code'], 1, diff['err'])
        lines = diff['out'].splitlines()
        self.assertIn('never evidence', diff['out'])
        for mark, words in (('+', 'Help'), ('-', 'Sign in'), ('~', 'Save')):
            self.assertTrue(any(line.startswith(f'  {mark} ') and words in line for line in lines), f'{mark} {words}\n' + diff['out'])

    def test_the_report_of_a_session_is_a_page_of_it_readable_by_its_owner_alone(self):
        self.assertEqual(self.got['report']['code'], 0, self.got['report']['err'])
        self.assertEqual(self.got['mode'], 0o600)
        for words in ('never evidence', 'heading, level 1, Hello', 'Help, link', 'Predicted headings list'): self.assertIn(words, self.got['page'])


@unittest.skipUnless(NODE, 'needs node')
class TheReportOfAHostileRecording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = folder_for(cls)
        cls.got = drive(cls(), HOSTILE_PAGE, {**os.environ, 'TMPDIR': str(folder)}, folder)

    def test_the_markup_would_run_and_load_if_it_were_not_escaped(self):
        self.assertGreater(self.got['control']['requests'], 0)
        self.assertGreater(self.got['control']['dialogs'], 0)

    def test_the_report_loads_nothing_runs_nothing_and_shows_the_text_as_it_is(self):
        got = self.got['got']
        self.assertEqual((got['requests'], got['asked'], got['dialogs'], got['active']), ([], 0, [], 0))
        self.assertTrue(got['url'].endswith('/hostile.html'), got['url'])
        self.assertTrue(got['title'].startswith('Foresay report: predicted NVDA speech'), got['title'])
        self.assertTrue(got['shown'], got['text'][:2000])


if __name__ == '__main__': unittest.main()
