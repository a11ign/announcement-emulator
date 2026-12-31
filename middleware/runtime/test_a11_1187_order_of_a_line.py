"""A11-1187: where a field's placeholder is said, and `current` in a list, with real NVDA over the generated pages of sample-suite/pages/a11-1187.

NVDA says a field's name before its states and the placeholder of an empty field after them (source/speech/speech.py `getObjectSpeech`), so the order tells which of the two the browser gave the words as. 18710's footer field had
two: the walk's focus on a menu's button adds a second copy of the form, the copy takes the label's `for`, and the field is named by its placeholder. The box loads a page again after a walk that left it, before it types
(screenreader-worker `takeKeyboardBack`), so its field has its empty label back and no name. The corpus walk does the same (sample-suite/tests/corpus/walk-start.ts `loadAgainWhereTheWalkLeft`). The tests skip where node,
playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven

NODE = shutil.which('node')
SUITE = RUNTIME.parent / 'sample-suite'
CASES = ('menu-copy', 'trap', 'no-label', 'empty-label', 'label', 'aria-label', 'current')

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, suite, cases] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const load = (name) => import(pathToFileURL(suite + '/tests/corpus/' + name).href);
  const {reachField, walkField} = await load('field.ts');
  const {tabThrough} = await load('walk.ts');
  const {loadAgainWhereTheWalkLeft} = await load('walk-start.ts');
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const name of JSON.parse(cases)) {
    // a runtime and a page of its own for each case, so that none depends on the one before
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext({viewport: {width: 1008, height: 729}});
    const page = await context.newPage();
    await attached;
    await context.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${suite}/pages/a11-1187/${name}.html`, 'utf8')}));
    const swept = until((m) => m.type === 'record' && m.rec.kind === 'sweep' && m.rec.url.startsWith('https://pages.test/'));
    const address = `https://pages.test/?case=${name}`;
    await page.goto(address);
    await swept;
    await page.waitForTimeout(1000);      // the load has gone quiet
    let walk = {hasLeft: false}, walked = page;
    if (name === 'menu-copy' || name === 'trap') {
      walk = await tabThrough(page, {waitForReading: false, tabs: 6});
      if (walk.hasLeft) walked = await loadAgainWhereTheWalkLeft(page, address);
    }
    await walked.waitForTimeout(1000);
    if (name !== 'current') {
      await reachField(await walkField(walked), {waitForReading: true});
      await walked.keyboard.type('zq');
    }
    await walked.waitForTimeout(1500);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    const focus = records.filter((r) => r.kind === 'speech' && r.cause === 'focus');
    got[name] = {
      left: walk.hasLeft,
      field: focus.length ? focus[focus.length - 1].repeatFocus : null,
      lists: records.filter((r) => r.kind === 'sweep' && r.url.startsWith('https://pages.test/')).pop().lists.lists,
      errors: records.filter((r) => r.kind === 'error').map((r) => r.message),
    };
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class OrderOfALine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, PYTHON, str(RUNTIME / 'main.py'), str(SUITE), json.dumps(CASES))

    def field(self, name): return self.got[name]['field']

    def test_no_case_ends_in_an_error(self):
        self.assertEqual({name: case['errors'] for name, case in self.got.items() if case['errors']}, {})

    def test_after_a_walk_that_left_the_page_the_field_has_its_empty_label_back(self):
        self.assertTrue(self.got['menu-copy']['left'])
        self.assertEqual(self.field('menu-copy'), 'edit, focused, required, Email address star, blank')

    def test_a_walk_that_stayed_in_the_page_did_not_leave_it(self):
        self.assertFalse(self.got['trap']['left'])

    def test_a_placeholder_that_names_the_field_is_said_first(self):
        self.assertEqual(self.field('no-label'), 'Email address star, edit, focused, required, blank')

    def test_a_placeholder_under_an_empty_label_is_said_after_the_states(self):
        self.assertEqual(self.field('empty-label'), 'edit, focused, required, Email address star, blank')

    def test_a_label_with_words_and_aria_label_are_the_name(self):
        self.assertEqual(self.field('label'), 'Work, edit, focused, required, Email address star, blank')
        self.assertEqual(self.field('aria-label'), 'Yours, edit, focused, required, Email address star, blank')

    def test_current_is_said_before_the_item_that_is_current(self):
        self.assertEqual(self.got['current']['lists'], ['list, with 3 items, 1, current, 2, 3'])


if __name__ == '__main__': unittest.main()
