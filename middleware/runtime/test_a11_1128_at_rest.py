"""A11-1128: a Tab stop is read once the work its focus began has ended, and what NVDA's code then says.

`off screen` is said for NVDA+Tab alone (`states.py:62/67`, NVDA 2026.3.2), from the focus as it is when the key is pressed (`globalCommands.py:2948`). In an agreement run the walk presses no Tab before the stop's
reading has ended (page_script.py `sample`). What is waited for is tested in sample-suite/tests/field/a11-1128-at-rest.spec.ts. Here: the words of the runtime with real NVDA over the generated pages of
sample-suite/pages/a11-1128, walked as the corpus walk walks them. The tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, shutil, sys, unittest, unittest.mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from predictor import off_screen
from test_a11_791_off_screen import MOVE, button, tree_of
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven

NODE = shutil.which('node')
SUITE = RUNTIME.parent / 'sample-suite'
TABS = {'slider': 3, 'header': 1, 'skip-link': 1}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, suite, tabs] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const {tabThrough} = await import(pathToFileURL(suite + '/tests/corpus/walk.ts').href);
  const {noteFocusTimers} = await import(pathToFileURL(suite + '/tests/corpus/focus-timers.ts').href);
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const [name, count] of Object.entries(JSON.parse(tabs))) {
    // a runtime and a page of its own for each case, so that none depends on the one before
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext({viewport: {width: 1008, height: 729}});
    await noteFocusTimers(context);
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${suite}/pages/a11-1128/${name}.html`, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    await page.goto(`https://pages.test/?case=${name}`);
    await loaded;
    await page.waitForTimeout(1000);      // the load has gone quiet
    await tabThrough(page, {waitForReading: true, tabs: count});
    await page.waitForTimeout(1500);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    got[name] = {
      focus: records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => r.repeatFocus),
      errors: records.filter((r) => r.kind === 'error').map((r) => r.message),
    };
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


class TheGeometryRow(unittest.TestCase):
    """The measure's row of a stop says what its reading waited for, so that a slow stop can be explained."""
    def reading_of(self, **said):
        tree = tree_of(button(1, 'Email'), t=1)
        with unittest.mock.patch.object(off_screen, 'answer_at_stop', return_value=(False, 'reading')):
            return off_screen.focus_geometry([tree], tree['nodes'][1], {**MOVE, 'reading': {'stop': 'd:1', 'ended': 'still', 'waitedMs': 400, 'costMs': 1.5, **said}}, False)['reading']

    def test_what_was_waited_for_is_carried(self):
        self.assertEqual(self.reading_of(waitedFor=['timer']), {'ended': 'still', 'waitedMs': 400, 'costMs': 1.5, 'waitedFor': ['timer']})

    def test_a_reading_that_waited_for_nothing_has_no_such_key(self):
        self.assertEqual(self.reading_of(), {'ended': 'still', 'waitedMs': 400, 'costMs': 1.5})


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class AtRest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(SUITE), json.dumps(TABS))
        print(json.dumps({name: got['focus'] for name, got in cls.got.items()}, indent=1), file=sys.stderr)      # the words, for the pull request

    def told(self, name, *names):
        self.assertEqual(self.got[name]['errors'], [], name)
        focus = self.got[name]['focus']
        self.assertEqual(len(focus), len(names), focus)
        for said, expected in zip(focus, names):
            self.assertIn(expected, said)
            self.assertNotIn('off screen', said)

    def test_each_slide_is_said_where_the_slider_brings_it(self):
        self.told('slider', 'Slide one', 'Slide two', 'Slide three')

    def test_a_link_in_a_header_that_slides_in_is_said_on_the_screen(self):
        self.told('header', 'Home')

    def test_a_skip_link_that_shows_itself_after_a_delay_is_said_on_the_screen(self):
        self.told('skip-link', 'Skip to the content')


if __name__ == '__main__':
    unittest.main()
