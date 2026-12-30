"""A11-1162: the corpus walk opens no page before Foresay listens, and a press the listener never heard shows in what each page told by name.

The walk keeps two of NVDA's keys from the page with a listener on `window` (sample-suite/tests/corpus/start.ts), and listeners there are heard in the order they were added. The runtime reaches the browser after a
worker's first test has begun: a document made before it did had the runtime's listener only after its own scripts, behind the guard, and its `Control+Home` and first Tab were never heard. Here the runtime is started
after `openPage` has been asked for the first page, over a real Chromium and real NVDA: no runtime of its own, no page of its own is left over from another case. The tests skip where node, playwright
(`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, os, pathlib, shutil, sys, tempfile, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven

NODE = shutil.which('node')
SUITE = RUNTIME.parent / 'sample-suite'
LINKS = '<a href="#one">One</a> <a href="#two">Two</a> <a href="#three">Three</a>'
PAGES = {
    'three-links': f'<!doctype html><title>Three links</title>{LINKS}',
    # as page 18164 does: the page's scripts leave a `Date.now` that gives no number, which a listener that came after them would read
    'no-clock': f'<!doctype html><title>No clock</title><script>Date.now = () => ({{}});</script>{LINKS}',
}
# `wait`: whether `openPage` waits for the listener, as an agreement run's does
CASES = {'the first page': {'page': 'three-links', 'wait': True}, 'a page with no clock': {'page': 'no-clock', 'wait': True}, 'not waited for': {'page': 'three-links', 'wait': False}, 'a page with no clock, not waited for': {'page': 'no-clock', 'wait': False}}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, suite, folder, pages, cases] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

(async () => {
  const {holdKeysFromThePage, startAtDocumentStart} = await import(pathToFileURL(suite + '/tests/corpus/start.ts').href);
  const {openPage} = await import(pathToFileURL(suite + '/tests/corpus/open.ts').href);
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const [name, steps] of Object.entries(JSON.parse(cases))) {
    const context = await browser.newContext();
    const first = await context.newPage();
    await holdKeysFromThePage(first);
    const address = 'https://pages.test/' + steps.page;
    await first.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: JSON.parse(pages)[steps.page]}));
    const loaded = first.waitForEvent('load');
    const opening = openPage(first, address, {waitForListener: steps.wait});
    // the runtime comes late, as in a worker's first test: once the page has loaded where nothing held it back, and after a second where `openPage` did
    await Promise.race([loaded, sleep(1000)]);
    const recording = `${folder}/${name.replaceAll(' ', '-')}.jsonl`;
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit'], env: {...process.env, AE_RECORD: recording}});
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => heard(JSON.parse(line)));
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(message); }; });
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    await attached;
    const {page} = await opening;
    await page.waitForFunction(() => window.__aeKeys === true);      // late or not, it listens now
    await startAtDocumentStart(page);
    for (let i = 0; i < 3; i += 1) { await page.keyboard.press('Tab'); await page.waitForTimeout(200); }
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    const {stats} = await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await new Promise((resolve) => runtime.on('close', resolve));
    await context.close();
    const events = readFileSync(recording, 'utf8').split('\n').filter(Boolean).map((row) => JSON.parse(row)).filter((row) => row.k === 'page').map((row) => row.body);
    got[name] = {keys: stats.heard.map((h) => h.byKey).reduce((all, each) => { for (const [key, n] of Object.entries(each)) all[key] = (all[key] || 0) + n; return all; }, {}),
                 firstDatedBy: events.filter((e) => e.pageUrl === address).map((e) => e.clock || 'page')[0]};
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheFirstPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(SUITE), folder, json.dumps(PAGES), json.dumps(CASES))

    def presses(self, name): return {key: self.got[name]['keys'].get(key, 0) for key in ('Control+Home', 'Tab')}

    def test_every_press_of_the_first_page_s_walk_is_heard(self):
        self.assertEqual(self.presses('the first page'), {'Control+Home': 1, 'Tab': 3})

    def test_the_listener_is_there_ahead_of_the_page_s_own_scripts(self):
        """The first thing a page tells is sent as the listener arrives: its time is the page's own only where no script of the page, which takes the clock away here, has run by then."""
        self.assertEqual(self.presses('a page with no clock'), {'Control+Home': 1, 'Tab': 3})
        self.assertEqual(self.got['a page with no clock']['firstDatedBy'], 'page')
        self.assertEqual(self.got['a page with no clock, not waited for']['firstDatedBy'], 'runtime')

    def test_a_listener_that_comes_late_is_short_of_both_presses_by_name(self):
        """What the reporter sets against the test's own presses (src/silence.ts)."""
        self.assertEqual(self.presses('not waited for'), {'Control+Home': 0, 'Tab': 2})


if __name__ == '__main__': unittest.main()
