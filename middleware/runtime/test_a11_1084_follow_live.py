"""A11-1084: with `followNvdaFocus` a Tab NVDA takes over moves the test's focus, and is held until it has: the focus is on NVDA's element when `press` returns, the page's own focus handlers have run, and the page
never heard the key. Without it the browser's focus is left alone and the report notes the difference.

In a real Chromium, with the runtime reading it and real NVDA, on the generated pages (sample-suite/pages/a11-1084). Skips where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME`
names another Chromium to run."""
import json, os, pathlib, shutil, subprocess, unittest

from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

NODE = shutil.which('node')
RUNTIME = pathlib.Path(__file__).resolve().parent
MIDDLEWARE = RUNTIME.parent
PAGES = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1084'

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, pages] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

async function walk(name, follow) {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { return {skip: 'no Chromium: ' + String(error.message).split('\n')[0]}; }
  const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', ...(follow ? ['--follow-nvda-focus'] : [])], {stdio: ['pipe', 'pipe', 'inherit']});
  const records = [];
  let heard = () => {};
  createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
  const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
  await until((m) => m.type === 'ready');
  const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
  const page = await browser.newPage();
  await attached;
  await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${pages}/${name}.html`, 'utf8')}));
  await page.route('https://pages.test:81/**', (route) => route.fulfill({contentType: 'text/html', body: '<!doctype html><title>Offer</title><button>Take the offer</button>'}));
  const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
  await page.goto('https://pages.test/');
  await loaded;
  await page.waitForTimeout(1500);      // the load has gone quiet, as a test's first assertion would have it
  await page.evaluate(() => {
    window.heard = [];
    document.addEventListener('keydown', (e) => window.heard.push(`key ${e.key}`));
    document.addEventListener('focusin', (e) => window.heard.push(`focus ${e.target.textContent}`));
  });
  const active = () => page.evaluate(() => document.activeElement.textContent.trim());
  await page.keyboard.press('Control+Home');
  const stops = [];
  for (let i = 0; i < 3; i += 1) { await page.keyboard.press('Tab'); stops.push(await active()); }      // no wait of the test's own
  const events = await page.evaluate(() => window.heard);
  const drained = until((m) => m.type === 'drained');
  runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
  await drained;
  runtime.stdin.end('{"cmd": "quit"}\n');
  await browser.close();
  return {stops, events, followed: records.filter((r) => r.kind === 'focus-followed').map((r) => r.node.name), differs: records.filter((r) => r.kind === 'tab-differs').map((r) => [r.nvda.name, r.browser && r.browser.name]),
          errors: records.filter((r) => r.kind === 'error').map((r) => r.message)};
}

(async () => {
  const got = {};
  for (const name of ['trap', 'let-go', 'none', 'skip-link', 'sandboxed-frame', 'other-origin-frame']) for (const follow of [false, true]) {
    got[`${name} ${follow ? 'on' : 'off'}`] = await walk(name, follow);
  }
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class FollowingNvdasFocus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): raise unittest.SkipTest('playwright is not installed: pnpm --dir middleware install')
        ran = subprocess.run([NODE, '-e', DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES)], capture_output=True, text=True, timeout=600, cwd=MIDDLEWARE,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'PYTHONUTF8': '1'})
        if ran.returncode: raise RuntimeError(ran.stderr[-4000:])
        cls.got = json.loads(ran.stdout.splitlines()[-1])
        skipped = next((walk['skip'] for walk in cls.got.values() if 'skip' in walk), None)
        if skipped: raise unittest.SkipTest(skipped)

    def walk(self, name):
        self.assertEqual(self.got[name]['errors'], [], name)
        return self.got[name]

    def test_a_trap_is_left_with_the_option_on_and_noted_with_it_off(self):
        self.assertEqual(self.walk('trap off')['stops'], ['Reject all', 'Settings', 'Accept all'])
        self.assertEqual(self.walk('trap off')['differs'], [['Before two', 'Reject all']])
        self.assertEqual(self.walk('trap off')['followed'], [])
        self.assertEqual(self.walk('trap on')['stops'], ['Before two', 'Accept all', 'Reject all'])      # from there the browser's order, into the trap
        self.assertEqual(self.walk('trap on')['followed'], ['Before two'])
        self.assertEqual(self.walk('trap on')['differs'], [])

    def test_the_focus_is_moved_before_the_key_has_ended_and_the_page_never_hears_it(self):
        self.assertEqual(self.walk('trap on')['events'][:4], ['key Control', 'key Home', 'focus Before two', 'key Tab'])      # that `key Tab` is the second press's

    def test_focus_taken_by_a_script(self):
        self.assertEqual(self.walk('let-go off')['stops'][0], 'Reject all')
        self.assertEqual(self.walk('let-go on')['stops'], ['Before two', 'Accept all', 'Reject all'])

    def test_a_plain_page_is_walked_from_the_top_as_nvda_walks_it(self):
        self.assertEqual(self.walk('none off')['stops'], ['Before one', 'Before two', 'Accept all'])
        self.assertEqual(self.walk('none on')['stops'], ['Before two', 'Accept all', 'Reject all'])

    def test_a_skip_link_is_stepped_over(self):
        self.assertEqual(self.walk('skip-link on')['stops'][0], 'Before one')
        self.assertEqual(self.walk('skip-link off')['stops'][0], 'Skip to content')

    def test_no_move_is_told_that_was_not_seen_in_a_frame_of_another_origin(self):
        """NVDA's element is in a frame the page's window cannot reach: sandboxed, or of another port in the page's own process."""
        for name in ('sandboxed-frame', 'other-origin-frame'):
            with self.subTest(name=name):
                got = self.got[f'{name} on']
                self.assertEqual(got['followed'], [])
                self.assertEqual(len(got['errors']), 1)
                self.assertIn('"Offer"', got['errors'][0])
                self.assertIn('frame of another origin', got['errors'][0])      # the page's own process: a frame of another one is refused before anything is handed over
                self.assertEqual(got['stops'][0], 'Reject all')      # the browser's own Tab went on


if __name__ == '__main__': unittest.main()
