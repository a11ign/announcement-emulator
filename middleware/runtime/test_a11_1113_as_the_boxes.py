"""A11-1113: the test reaches a control as NVDA and the boxes do, and what NVDA's code then says.

A field is focused and never clicked (sample-suite/tests/corpus/field.ts `reachField`), so the selection an earlier Tab made comes back; the first Tab after `Control+Home` is kept from the page (start.ts). What the
page hears and which element has the focus are tested in sample-suite/tests/field/a11-1113-as-the-boxes.spec.ts. Here: the rule that takes the noted selection (predictor/control_note.py `as_noted`), and the words
of the runtime with real NVDA over the generated pages of sample-suite/pages/a11-1113. The words' tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME`
names another Chromium to run."""
import json, pathlib, shutil, sys, types, unittest
from unittest import mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven, report, told, tree, NOTED_AT
from predictor import tabs
from predictor.predictor import Predictor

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


class ThePassedStop(unittest.TestCase):
    """`tab_override`: NVDA's own Tab went to an element the page passed the focus on from, which its `setFocus()` is passed on from too."""
    def overridden(self, order, **event):
        """(what `tab_override` gives for the browser's move to `two`, how often it emitted or told) where NVDA's Tab asked for `one`, the nodes standing in `order`."""
        nodes = {name: {'uid': uid, 'role': 'button', 'name': name} for uid, name in enumerate(('one', 'two'), 1)}
        snap = {'nodes': [nodes[name] for name in order]}
        p = Predictor.__new__(Predictor)
        said = []
        p.emit = said.append
        p.node_info = lambda node: node['name']
        p.tab_target_of = lambda *args: nodes['one']
        p.move_focus = lambda *args, **more: said.append('told') or True
        page = types.SimpleNamespace(tab_target={}, trees=[], url='u', uid=1, focus_sampled=None)
        with mock.patch.object(tabs, 'as_nvdas_focus_leaves', lambda trees, snap, wanted: (snap, wanted)), mock.patch.object(tabs, 'seen_as_next', lambda *args: {}):
            got, _ = p.tab_override(page, snap, nodes['two'], {'t': 1, **event})
        return got['name'], len(said)

    def test_the_element_passed_on_from_is_not_told(self):
        self.assertEqual(self.overridden(('one', 'two'), passedOn=True), ('two', 0))

    def test_without_that_nvda_s_target_is_told_before_the_browser_s_stop(self):
        self.assertEqual(self.overridden(('one', 'two')), ('two', 2))

    def test_a_target_after_the_browser_s_element_is_still_told_in_its_place(self):
        self.assertEqual(self.overridden(('two', 'one'), passedOn=True)[1], 2)


PASSED = r"""
const {chromium} = require('@playwright/test');
const listener = require('node:fs').readFileSync(0, 'utf8');
const two = '<button id="one">One</button><button id="two">Two</button>';
const inShadow = '<div id="host"></div><script>const root = host.attachShadow({mode: "open"}); root.innerHTML = `' + two + '`; const [a, b] = root.children; a.addEventListener("focus", () => b.focus());</script>';
const CASES = {
  'moved on from a focus handler': [two + '<script>one.addEventListener("focus", () => two.focus());</script>', 1],
  'moved on within a shadow tree': [inShadow, 1],
  'not moved': [two, 2],
  'not moved within a shadow tree': ['<div id="host"></div><script>host.attachShadow({mode: "open"}).innerHTML = `' + two + '`;</script>', 2],
  'moved on by a timer': [two + '<script>one.addEventListener("focus", () => setTimeout(() => two.focus(), 20));</script>', 1],
  'blurred at once, and then another Tab': [two + '<script>one.addEventListener("focus", () => one.blur());</script>', 2],
};
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { return console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); }
  const got = {};
  for (const [name, [html, tabs]] of Object.entries(CASES)) {
    const page = await browser.newPage();
    await page.addInitScript('window.__sent = []; window.__ae = (s) => window.__sent.push(s);');
    await page.addInitScript(listener);
    await page.goto('data:text/html,<!doctype html>' + encodeURIComponent(html));
    for (let i = 0; i < tabs; i += 1) { await page.keyboard.press('Tab'); await page.waitForTimeout(200); }
    got[name] = await page.evaluate(() => window.__sent.map((s) => JSON.parse(s)).filter((m) => m.e === 'focusin').map((m) => !!m.passedOn));
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class ThePageSaysItPassedTheFocusOn(unittest.TestCase):
    """page_script.py `LISTENER` in a real Chromium."""
    def test_only_a_move_from_an_element_that_had_no_focusin_says_so(self):
        from page_script import LISTENER
        self.assertEqual(driven(PASSED, stdin=LISTENER), {'moved on from a focus handler': [True], 'moved on within a shadow tree': [True], 'not moved': [False, False], 'not moved within a shadow tree': [False, False],
                                                          'moved on by a timer': [False, False], 'blurred at once, and then another Tab': [False]})


# what each case's test does with its page: `start` puts the walk at the document's start as the corpus walk does (start.ts), `tabs` presses that many Tabs, `reach` reaches the walk's field and types into it
CASES = {
    'tabbed': {'tabs': 2, 'reach': True},
    'untabbed': {'tabs': 1, 'reach': True},
    'held': {'page': 'tabbed', 'tabs': 1, 'reach': True},
    'textarea': {'tabs': 2, 'reach': True},
    'one-field': {'start': True, 'tabs': 2, 'reach': True},
    'one-field-untabbed': {'start': True, 'tabs': 2, 'reach': True},
    'one-textarea': {'start': True, 'tabs': 2, 'reach': True},
    'moves-on-keyup': {'start': True, 'tabs': 2},
    'window-moves': {'start': True, 'tabs': 2},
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
  const {holdKeysFromThePage, startAtDocumentStart} = await import(pathToFileURL(suite + '/tests/corpus/start.ts').href);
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
    await holdKeysFromThePage(page);      // after the runtime's listener, which hears the keys first
    const file = `${suite}/pages/${steps.folder ?? 'a11-1113'}/${steps.page ?? name}.html`;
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

    def test_a_field_that_is_the_first_stop_is_told_as_the_boxes_tell_it(self):
        """The fleet NVDA 2026.3.2's words (`fixtures/a11-1113/nvda.json`): at the field's stop and where its edit-field key lands on it."""
        boxes = json.loads((RUNTIME / 'fixtures' / 'a11-1113' / 'nvda.json').read_text(encoding='utf-8'))
        for name in ('one-field', 'one-field-untabbed', 'one-textarea'):
            told = [repeat for _, repeat in self.told(name)]
            self.assertEqual((told[0], told[-1]), (boxes[name]['focusOrder'][0], boxes[name]['typedInto']), name)

    def stops(self, name): return [announced.split(',')[0] for announced, _ in self.told(name)]

    def test_a_first_stop_the_test_s_own_tab_would_have_moved_is_kept(self):
        self.assertEqual(self.stops('moves-on-keyup'), ['One', 'Three'])
        self.assertEqual(self.stops('window-moves'), ['One', 'Two'])      # the page's capture listener on `window` hears no first Tab either

    def test_a_first_stop_the_page_moves_on_is_still_dropped(self):
        for name in ('moves-on-focus', 'moves-on-timer'): self.assertEqual(self.stops(name), ['Two'], name)


if __name__ == '__main__': unittest.main()
