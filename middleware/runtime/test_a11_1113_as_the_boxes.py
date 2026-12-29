"""A11-1113: the test reaches a control as NVDA and the boxes do, and what NVDA's code then says.

A field is focused and never clicked (sample-suite/tests/corpus/field.ts `reachField`), so the selection an earlier Tab made comes back; the first Tab after `Control+Home` is kept from the page (start.ts). What the
page hears and which element has the focus are tested in sample-suite/tests/field/a11-1113-as-the-boxes.spec.ts. Here: the rule that takes the noted selection (predictor/control_note.py `as_noted`), and the words
of the runtime with real NVDA over the generated pages of sample-suite/pages/a11-1113. The words' tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME`
names another Chromium to run."""
import json, pathlib, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven, report, told, tree, NOTED_AT

NODE = shutil.which('node')
SUITE = RUNTIME.parent / 'sample-suite'


class TheSelection(unittest.TestCase):
    def test_a_tree_from_before_the_focus_with_the_same_value_takes_the_noted_selection(self):
        snap = tree(900, 90, 'hello')
        now, node = told(snap, report(value='hello', sel=[0, 5]))
        self.assertEqual((node['textSelStart'], node['textSelEnd']), (0, 5))
        self.assertEqual((snap['nodes'][1]['textSelStart'], snap['nodes'][1]['textSelEnd']), (5, 5))      # the tree kept is as it was read
        self.assertIs(now['nodes'][node['ix']], node)

    def test_a_tree_begun_after_the_focus_stands(self):
        snap = tree(NOTED_AT + 1, 90, 'hello')
        self.assertIs(told(snap, report(value='hello', sel=[0, 5]))[0], snap)

    def test_a_note_with_no_selection_leaves_the_tree_s(self):
        snap = tree(900, 90, 'hello', textSelStart=1, textSelEnd=2)
        self.assertIs(told(snap, report(value='hello'))[0], snap)

    def test_a_node_that_has_no_selection_is_given_none(self):
        snap = tree(900, 90, 'hello')
        for key in ('textSelStart', 'textSelEnd'): del snap['nodes'][1][key]
        self.assertNotIn('textSelStart', told(snap, report(value='hello', sel=[0, 5]))[1])


# what each case's test does with its page: `start` puts the walk at the document's start as the corpus walk does (start.ts), `tabs` presses that many Tabs, `reach` reaches the walk's field and types into it
CASES = {
    'tabbed': {'tabs': 2, 'reach': True},
    'untabbed': {'tabs': 1, 'reach': True},
    'held': {'page': 'tabbed', 'tabs': 1, 'reach': True},
    'textarea': {'tabs': 2, 'reach': True},
    'moves-on-keyup': {'start': True, 'tabs': 2},
    'moves-on-focus': {'start': True, 'tabs': 1},
    'moves-on-timer': {'start': True, 'tabs': 1},
}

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
  const {startAtDocumentStart} = await import(pathToFileURL(suite + '/tests/corpus/start.ts').href);
  const {reachField, walkField} = await import(pathToFileURL(suite + '/tests/corpus/field.ts').href);
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const [name, steps] of Object.entries(JSON.parse(cases))) {
    // a runtime and a page of its own for each case, so that none depends on the one before
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext();
    const page = await context.newPage();
    await attached;
    const file = `${suite}/pages/a11-1113/${steps.page ?? name}.html`;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    await page.goto(`https://pages.test/?case=${name}`);
    await loaded;
    await page.waitForTimeout(1000);      // the load has gone quiet
    if (steps.start) await startAtDocumentStart(page);
    for (let i = 0; i < steps.tabs; i += 1) { await page.keyboard.press('Tab'); await page.waitForTimeout(1000); }
    if (steps.reach) {
      await reachField(await walkField(page));
      await page.keyboard.type('zq');      // no wait of the test's own
    }
    await page.waitForTimeout(1000);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    const passed = records.filter((r) => r.kind === 'focus-passed').map((r) => r.stopAt);
    got[name] = {
      focus: records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => ({text: r.text, repeat: r.repeatFocus, passed: passed.includes(r.t)})),
      errors: records.filter((r) => r.kind === 'error').map((r) => r.message),
    };
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class AsTheBoxes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(SUITE), json.dumps(CASES))
        print(json.dumps({name: got['focus'] for name, got in cls.got.items()}, indent=1), file=sys.stderr)      # the words, for the pull request

    def told(self, name):
        """What NVDA says at each focus move that is a stop, as (the announcement, NVDA+Tab)."""
        self.assertEqual(self.got[name]['errors'], [], name)
        return [(move['text'], move['repeat']) for move in self.got[name]['focus'] if not move['passed']]

    def last(self, name): return ' / '.join(self.told(name)[-1])

    def test_a_field_an_earlier_tab_selected_is_told_selected(self):
        self.assertIn('selected hello', self.last('tabbed'))
        self.assertIn('selected hello', self.last('held'))

    def test_a_field_no_tab_reached_is_told_with_no_selection(self):
        for name in ('untabbed', 'textarea'):
            self.assertIn('hello', self.last(name), name)
            self.assertNotIn('selected', self.last(name), name)

    def stops(self, name): return [announced.split(',')[0] for announced, _ in self.told(name)]

    def test_a_first_stop_the_test_s_own_tab_would_have_moved_is_kept(self):
        self.assertEqual(self.stops('moves-on-keyup'), ['One', 'Three'])

    def test_a_first_stop_the_page_moves_on_is_still_dropped(self):
        for name in ('moves-on-focus', 'moves-on-timer'): self.assertEqual(self.stops(name), ['Two'], name)


if __name__ == '__main__': unittest.main()
