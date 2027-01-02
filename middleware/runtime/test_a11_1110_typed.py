"""A11-1110: a field is told as it was when NVDA read it, not as a tree read after the test typed into it holds it.

NVDA reads a control live: for the focus announcement at the focus event, and for NVDA+Tab when that is pressed. The page notes the field's own properties at both (page_script.py `controlNote`), and one rule
says whether the note or the tree tells each (predictor/control_note.py `as_noted`). Pure tests of the rule on small trees; the note as a real Chromium makes it; and the words of the runtime with real NVDA over
the generated page sample-suite/pages/a11-1110, typed into with no delay. The browser tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names
another Chromium to run and `AE_TYPED_LOADS` how often each field is loaded (3 by default)."""
import contextlib, json, os, pathlib, shutil, subprocess, sys, types, unittest
from unittest import mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS
from predictor import control_note, matching, speaking, tabs
from predictor.trees import node_of, index_children
from predictor.keys import typed_after
from predictor import page as predictor_page
from predictor.predictor import Predictor

NODE = shutil.which('node')
CASES = {**{name: 'zqzq' for name in ('empty', 'filled', 'placeholder', 'removed', 'password', 'textarea', 'editable', 'marked', 'locked', 'needed', 'framed')}, 'number': '7788'}
MIDDLEWARE = RUNTIME.parent
PAGE = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1110' / 'typed.html'
FIELD = 7      # the field's DOM node, as the browser numbers it
NOTED_AT, TYPED_AT = 1000, 1040


def tree(t, ms, value='', typed=None, **more):
    """A tree of one atomic text field as Chromium shapes it: the field, its editor, and the text in it. `typed`: the field's and its text's value."""
    text = value if typed is None else typed
    field = {'ix': 1, 'uid': 2, 'backendId': FIELD, 'role': 'textField', 'name': 'Name', 'value': text, 'textSelStart': len(text), 'textSelEnd': len(text), 'state': {'focusable': True, 'editable': True}, 'childrenIx': [2], **more}
    nodes = [{'ix': 0, 'uid': 1, 'role': 'rootWebArea', 'depth': 0, 'childrenIx': [1], 'state': {}}, dict(field, depth=1),
             {'ix': 2, 'uid': 3, 'role': 'genericContainer', 'depth': 2, 'state': {}, **({'childrenIx': [3]} if text else {'children': []})}]
    if text: nodes += [{'ix': 3, 'uid': 4, 'role': 'staticText', 'backendId': 30, 'name': text, 'depth': 3, 'childrenIx': [4], 'state': {}}, {'ix': 4, 'uid': 5, 'role': 'inlineTextBox', 'name': text, 'depth': 4, 'state': {}, 'children': []}]
    return {'t': t, 'ms': ms, 'nodes': nodes, 'focusIx': 1, 'sel': {'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0}}


def report(t=NOTED_AT, **control): return {'t': t, 'control': control}


def told(snap, noted, typed_at=None, backend=FIELD):
    return control_note.as_noted(snap, snap['nodes'][1], noted, backend, typed_at)


def texts(snap): return [n['name'] for n in snap['nodes'] if n['role'] in ('staticText', 'inlineTextBox')]


class TheRule(unittest.TestCase):
    def test_the_note_is_the_report_s_own(self):
        """Rule 1: the reading's note is another moment than the focusin's."""
        snap = tree(900, 90, '')
        self.assertEqual(told(snap, report(value='at focus'))[1]['value'], 'at focus')
        self.assertEqual(told(snap, report(t=1100, value='at NVDA+Tab'))[1]['value'], 'at NVDA+Tab')

    def test_a_tree_begun_after_the_note_stands(self):
        """Rule 2."""
        snap = tree(NOTED_AT + 1, 100, 'newer')
        answer = told(snap, report(value='older'))
        self.assertIs(answer[0], snap)
        self.assertIs(answer[1], snap['nodes'][1])

    def test_a_tree_begun_before_the_note_takes_it(self):
        """Rule 3: in the same millisecond too."""
        for t in (900, NOTED_AT):
            self.assertEqual(told(tree(t, 300, 'before'), report(value='noted'))[1]['value'], 'noted', t)

    def test_a_tree_finished_after_the_typing_takes_it_whenever_it_began(self):
        """Rule 4."""
        self.assertEqual(told(tree(NOTED_AT + 1, 100, typed='123456'), report(value=''), typed_at=TYPED_AT)[1]['value'], '')
        done = tree(NOTED_AT + 1, 20, 'the page s own')
        self.assertIs(told(done, report(value=''), typed_at=TYPED_AT)[0], done)

    def test_what_the_note_does_not_hold_is_the_tree_s(self):
        """Rule 5."""
        snap = tree(900, 90, 'kept', placeholder='kept too', restriction='readOnly', invalidState='true')
        for noted in (report(), {'t': NOTED_AT}, None):
            self.assertIs(told(snap, noted)[0], snap, noted)
        node = told(snap, report(required=True))[1]
        self.assertEqual((node['value'], node['placeholder'], node['restriction'], node['invalidState'], node['state']['required']), ('kept', 'kept too', 'readOnly', 'true', True))

    def test_the_value_is_changed_in_all_that_holds_it(self):
        snap = tree(900, 90, typed='123456')
        now, node = told(snap, report(value=''))
        self.assertEqual((node['value'], node['wordStarts'], node['lineStartOffsets'], node['textSelStart'], node['textSelEnd']), ('', [], [], 0, 0))
        self.assertEqual(texts(now), [])
        self.assertIs(node_of(now, 2), node)
        now, node = told(tree(900, 90, typed='abc123456'), report(value='abc', sel=[0, 3]))
        self.assertEqual((node['value'], node['textSelStart'], node['textSelEnd'], texts(now)), ('abc', 0, 3, ['abc', 'abc']))

    def test_the_tree_the_predictor_keeps_is_left_as_it_was_read(self):
        snap = tree(900, 90, typed='123456', placeholder='p')
        told(snap, report(value='', placeholder='', required=True))
        self.assertEqual({k: v for k, v in snap.items() if not k.startswith('_')}, tree(900, 90, typed='123456', placeholder='p'))

    def test_each_property_is_taken_both_ways(self):
        bare = tree(900, 90)
        marked = tree(900, 90, placeholder='p', restriction='readOnly', invalidState='true', state={'required': True})
        on = told(bare, report(placeholder='p', readOnly=True, required=True, invalid=True))[1]
        self.assertEqual((on['placeholder'], on['restriction'], on['invalidState'], on['state']['required']), ('p', 'readOnly', 'true', True))
        off = told(marked, report(placeholder='', readOnly=False, required=False, invalid=False))[1]
        self.assertEqual(('placeholder' in off, 'restriction' in off, off['invalidState'], 'required' in off['state']), (False, False, 'false', False))

    def test_a_field_named_by_its_placeholder_keeps_it(self):
        self.assertEqual(told(tree(900, 90, placeholder='Search', nameFrom='placeholder'), report(placeholder=''))[1]['placeholder'], 'Search')

    def test_a_disabled_field_stays_disabled(self):
        for read_only in (True, False):
            self.assertEqual(told(tree(900, 90, restriction='disabled'), report(readOnly=read_only))[1]['restriction'], 'disabled', read_only)

    def test_a_spelling_mark_is_not_made_plain(self):
        self.assertEqual(told(tree(900, 90, invalidState='spelling'), report(invalid=True))[1]['invalidState'], 'spelling')

    def test_a_node_of_another_element_is_left_alone(self):
        snap = tree(900, 90, 'kept')
        for backend in (None, FIELD + 1):
            self.assertIs(told(snap, report(value='x'), backend=backend)[0], snap, backend)

    def test_a_richly_editable_field_is_compared_without_white_space(self):
        rich = {'nonAtomicTextFieldRoot': True, 'state': {'editable': True, 'richlyEditable': True}}
        snap = tree(900, 90, 'one two', **rich)
        self.assertIs(told(snap, report(value='one\n\ntwo\n'))[0], snap)

    def test_a_richly_editable_field_read_empty_is_given_the_noted_text(self):
        now, node = told(tree(900, 90, nonAtomicTextFieldRoot=True, state={'editable': True, 'richlyEditable': True}), report(value='Draft'))
        self.assertEqual((node['value'], texts(now)), ('Draft', ['Draft']))
        self.assertEqual(now['nodes'][now['nodes'][-1]['ix']]['name'], 'Draft')

    def rich(self, *texts):
        """A rich editor whose texts are each in a paragraph of its own. `texts`: (name, more of the node)."""
        nodes = [{'ix': 0, 'uid': 1, 'role': 'textField', 'backendId': FIELD, 'depth': 0, 'nonAtomicTextFieldRoot': True, 'state': {'editable': True, 'richlyEditable': True}, 'childrenIx': list(range(1, len(texts) + 1))}]
        nodes += [{'ix': i, 'uid': i + 1, 'role': 'staticText', 'name': name, 'depth': 1, 'state': {}, 'children': [], **more} for i, (name, more) in enumerate(texts, 1)]
        return {'t': 900, 'ms': 90, 'nodes': nodes, 'focusIx': 0, 'sel': {}}

    def of_rich(self, snap, value): return control_note.as_noted(snap, snap['nodes'][0], report(value=value), FIELD, None)[0]

    def test_what_css_draws_in_a_rich_editor_or_the_page_hides_is_not_typed(self):
        for text in (('Write a message', {}), ('12 of 80', {'backendId': 40, 'ariaHidden': 3})):
            snap = self.rich(text)
            self.assertIs(self.of_rich(snap, ''), snap, text)

    def test_a_rich_editor_of_several_texts_keeps_its_shape(self):
        now = self.of_rich(self.rich(('Milk', {'backendId': 40}), ('Eggs123456', {'backendId': 41})), 'Milk\n\nEggs')
        self.assertEqual(texts(now), ['Milk', 'Eggs'])

    def test_one_whose_lines_are_not_its_texts_has_it_all_in_the_first(self):
        now = self.of_rich(self.rich(('a', {'backendId': 40}), ('b123456', {'backendId': 41})), 'ab')
        self.assertEqual(texts(now), ['ab'])

    def test_the_line_breaks_the_typing_made_go_with_its_text(self):
        snap = self.rich(('a123456', {'backendId': 40}))
        snap['nodes'][0]['childrenIx'].append(2)
        snap['nodes'].append({'ix': 2, 'uid': 9, 'role': 'lineBreak', 'name': '\n', 'depth': 1, 'state': {}, 'children': []})
        self.assertEqual([n['role'] for n in self.of_rich(snap, '')['nodes']], ['textField'])

    def test_typing_that_opened_a_combo_box_does_not_tell_it_open(self):
        for noted, state in ((False, {'collapsed': True}), (True, {'expanded': True})):
            node = told(tree(900, 90, state={'expanded' if not noted else 'collapsed': True}), report(expanded=noted))[1]
            self.assertEqual(node['state'], state)
        self.assertEqual(told(tree(900, 90), report(expanded=True))[1]['state'], {'focusable': True, 'editable': True})

    def test_an_atomic_field_read_empty_is_given_no_text_node(self):
        self.assertEqual(texts(told(tree(900, 90), report(value='Draft'))[0]), [])


class AnElementToldInPlaceOfAnother(unittest.TestCase):
    """Its note is of another element, as its boxes are."""
    def test_the_element_focused_within_a_host_has_no_note(self):
        inner = {'ix': 1, 'uid': 9, 'backendId': 8, 'role': 'textField', 'name': 'In', 'state': {'focused': True}}
        host = {'ix': 0, 'uid': 1, 'backendId': FIELD, 'role': 'genericContainer', 'state': {}, 'childrenIx': [1]}
        event = {'backendNodeId': FIELD, 'focusTree': {'nodes': [host, inner]}, 'control': {'value': 'host'}, 'reading': {}, 'stop': 's'}
        self.assertNotIn('control', matching.focused_within(event))

    def test_the_next_element_nvda_s_tab_reaches_has_no_note(self):
        event = {'t': 1, 'reading': {'control': {'value': 'of the browser s'}, 'next': {'names': ['Next'], 'elements': []}}}
        snap = {'nodes': [{'ix': 0, 'uid': 1, 'role': 'link', 'name': 'Here'}, {'ix': 1, 'uid': 2, 'role': 'link', 'name': 'Next', 'state': {'focusable': True}}]}
        self.assertNotIn('control', tabs.seen_as_next(snap, snap['nodes'][0], snap['nodes'][1], event)['reading'])


class ThroughThePredictor(unittest.TestCase):
    """`move_focus` itself: which tree NVDA reads for the focus announcement, and which for NVDA+Tab."""
    def moved(self, report_focus, reading=True, typed=True, began=990):
        """(the field's value as the announcement reads it, as NVDA+Tab reads it or None) of a move whose tree was read across the typing."""
        late = index_children(tree(began, 300, typed='123456'))
        page = predictor_page.Page(3); page.trees = [late]; page.last = late; page.focus_uid = None
        event = {'e': 'focusin', 'page': 3, 't': NOTED_AT, 'backendNodeId': FIELD, 'control': {'value': 'at the focus'}}
        if reading: event['reading'] = {'t': 1030, 'control': {'value': 'at NVDA+Tab'}}
        p = Predictor.__new__(Predictor)
        p.typed = {3: [(TYPED_AT, 'key', None, 0)]} if typed else {}; p.moves_heard = []; p.report_focus = report_focus; p.stats = {'drawnUnread': 0}
        read, heard, asked = [], [], []
        value = lambda: node_of(read[-1], 2)['value']
        def speak(cause, t, page, node, action, report=False, before_repeat=None, **more):
            heard.append(value())
            if report and report_focus:
                if before_repeat: before_repeat()
                asked.append(value())
        p.document_for = lambda page, snap: None
        p.read_from = read.append
        p.speak = speak
        p.muted = lambda action: action()
        p.doc = types.SimpleNamespace(refresh_in_place=lambda: None)
        p.move_focus(page, late, late['nodes'][1], NOTED_AT, event=event)
        self.assertIs(read[-1], late)      # the document is left reading the page's newest tree
        self.assertEqual(late['nodes'][1]['value'], '123456')
        return heard[0], asked[0] if asked else None

    def test_each_of_the_two_moments_has_its_own_note(self):
        self.assertEqual(self.moved(report_focus=True), ('at the focus', 'at NVDA+Tab'))

    def test_with_no_reading_nvda_s_tab_reads_the_note_of_the_focus(self):
        self.assertEqual(self.moved(report_focus=True, reading=False), ('at the focus', 'at the focus'))

    def test_a_user_s_run_reads_the_focus_alone(self):
        self.assertEqual(self.moved(report_focus=False), ('at the focus', None))

    def test_a_tree_begun_after_the_focus_takes_its_note_only_where_the_test_typed(self):
        self.assertEqual(self.moved(report_focus=False, began=NOTED_AT + 1)[0], 'at the focus')
        self.assertEqual(self.moved(report_focus=False, began=NOTED_AT + 1, typed=False)[0], '123456')


class ToldOnItsReading(unittest.TestCase):
    """A stop is told as its reading comes in, which may be ahead of the key that ended the reading (18505): the reading says itself that the test typed."""
    def heard(self, **reading):
        p = Predictor.__new__(Predictor)
        p.report_focus = True
        p.typed = {1: [(NOTED_AT, 'focus', 'd', 0)]}
        waiting = {'e': 'focusin', 'page': 1, 'stop': 's', 't': NOTED_AT, 'doc': 'd'}
        p.events = [waiting]
        seen = []
        p.events_until = lambda t, early: seen.append(typed_after(p.typed, waiting))
        p.note_reading({'e': 'reading', 'page': 1, 'stop': 's', 't': TYPED_AT, 'doc': 'd', **reading})
        return seen

    def test_a_reading_that_a_typed_key_ended_says_the_test_typed(self):
        self.assertEqual(self.heard(ended='next-key', typedNext=True), [TYPED_AT])

    def test_one_that_a_tab_ended_does_not(self):
        self.assertEqual(self.heard(ended='next-key'), [None])


class Speak(unittest.TestCase):
    def test_the_second_tree_is_read_between_the_announcement_and_nvda_s_tab(self):
        done = []
        p = Predictor.__new__(Predictor)
        p.driver = types.SimpleNamespace(SPY=types.SimpleNamespace(sequences=[]), _flush=lambda: None)
        p.report_focus = True; p.stats = {'speechMs': 0}
        p.spoken_since = lambda start: []
        p.repeat_focus = lambda page: done.append("NVDA+Tab") or ''
        with mock.patch.object(speaking, 'going_on_with', lambda page: contextlib.nullcontext()):
            p.speak('focus', 0, types.SimpleNamespace(), {}, lambda: done.append('announced'), report=True, before_repeat=lambda: done.append('second tree'))
        self.assertEqual(done, ['announced', 'second tree', 'NVDA+Tab'])


NOTES = r"""
const {chromium} = require('@playwright/test');
const [listener] = [require('node:fs').readFileSync(0, 'utf8')];
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage();
  await page.addInitScript('window.__sent = []; window.__ae = (s) => window.__sent.push(s);');
  await page.addInitScript(listener);
  const got = {};
  const cases = {
    text: '<input value="abc" placeholder="p">', password: '<input type="password" value="secret">', long: `<input value="${'x'.repeat(201)}" placeholder="${'y'.repeat(201)}">`,
    widest: `<input value="${'\u4e00'.repeat(200)}" placeholder="${'\u4e00'.repeat(200)}">`, textarea: '<textarea readonly>one\ntwo</textarea>', editable: '<div contenteditable="true" tabindex="0" required>hi</div>',
    number: '<input type="number" value="12" aria-required="true">', words: '<input type="number" value="3" aria-valuetext="three">', native: '<input type="email" value="no" aria-label="m">',
    said: '<input aria-invalid="true">', denied: '<input type="email" value="no" aria-invalid="FALSE">', unwilled: '<input type="email" value="no" readonly>', needed: '<input required>', aria: '<input type="email" value="no" aria-invalid="">',
    nested: '<div contenteditable="true"><div tabindex="0" data-again>in</div></div>', bad: '<input type="number">',
    combo: '<input role="combobox" aria-expanded="false">', custom: '<input><script>document.querySelector("input").setCustomValidity("no")</script>', checkbox: '<input type="checkbox">', button: '<button>Go</button>',
  };
  for (const [name, html] of Object.entries(cases)) {
    await page.goto('data:text/html,<!doctype html><meta charset="utf-8">' + encodeURIComponent(html));
    await page.keyboard.press('Tab');
    await page.waitForFunction(() => window.__sent.some((s) => s.includes('"e":"reading"')));
    if (name === 'bad' || name === 'nested') {      // Tab cannot make these: only typing makes a number field hold what is no number, and Tab stops at an editor's host
      if (name === 'bad') await page.keyboard.type('-');
      await page.evaluate(() => { const field = document.querySelector('[data-again]') || document.activeElement; field.blur(); window.__sent.length = 0; field.focus(); });
      await page.waitForFunction(() => window.__sent.some((s) => s.includes('"e":"reading"')));
    }
    got[name] = await page.evaluate(() => Object.fromEntries(window.__sent.map((s) => JSON.parse(s)).filter((m) => m.e === 'focusin' || m.e === 'reading').map((m) => [m.e, m.control === undefined ? null : {control: m.control, bytes: new TextEncoder().encode(JSON.stringify(m.control)).length}])));
    // and what the browser's own accessibility tree says of the same element
    const session = await page.context().newCDPSession(page);
    const {nodes} = await session.send('Accessibility.getFullAXTree');
    const focused = nodes.find((n) => n.role.value !== 'RootWebArea' && (n.properties || []).some((p) => p.name === 'focused' && p.value.value));
    const invalid = focused && (focused.properties || []).find((p) => p.name === 'invalid');
    got[name].browserInvalid = !!invalid && invalid.value.value !== 'false';
    await session.detach();
  }
  // the reading that a key ends says whether that key types
  got.keys = {};
  for (const [name, html, key] of [['typed', '<input>', 'a'], ['tab', '<input>', 'Tab'], ['shortcut', '<input>', 'Control+a'], ['button', '<button>b</button>', 'a']]) {
    await page.goto('data:text/html,<!doctype html>' + encodeURIComponent(html));
    await page.evaluate(() => { window.__sent.length = 0; });
    await page.keyboard.press('Tab');
    await page.keyboard.press(key);      // no wait: the key ends the reading
    await page.waitForFunction(() => window.__sent.some((s) => s.includes('"e":"reading"')));
    got.keys[name] = await page.evaluate(() => { const reading = window.__sent.map((s) => JSON.parse(s)).find((m) => m.e === 'reading'); return reading.ended === 'next-key' ? reading.typedNext ?? null : reading.ended; });
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, file, loads, cases, noting] = process.argv.slice(1);      // `noting`: the cases whose timers are noted, as an agreement run does
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });
const CASES = JSON.parse(cases);      // what each case's test types after its Tab

(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const [name, typed] of Object.entries(CASES)) {
    got[name] = [];
    for (let load = 0; load < Number(loads); load += 1) {
      // a runtime and a page of its own for each load, so that none depends on the one before
      const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
      const records = [];
      let heard = () => {};
      createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
      const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
      await until((m) => m.type === 'ready');
      const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
      const context = await browser.newContext();
      if (JSON.parse(noting || '[]').includes(name)) await require('./sample-suite/tests/corpus/focus-timers.ts').noteFocusTimers(context);
      const page = await context.newPage();
      await attached;
      await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
      const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
      await page.goto(`https://pages.test/?case=${name}`);
      await loaded;
      await page.waitForTimeout(1000);      // the load has gone quiet
      await page.keyboard.press('Tab');
      await page.keyboard.type(typed);      // no wait of the test's own
      await page.waitForTimeout(1000);
      const drained = until((m) => m.type === 'drained');
      runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
      await drained;
      runtime.stdin.end('{"cmd": "quit"}\n');
      await context.close();
      got[name].push({focus: records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => [r.text, r.repeatFocus]), errors: records.filter((r) => r.kind === 'error').map((r) => r.message)});
    }
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


def driven(script, *args, stdin=None):
    if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): raise unittest.SkipTest('playwright is not installed: pnpm --dir middleware install')
    ran = subprocess.run([NODE, '-e', script, *args], input=stdin, capture_output=True, text=True, encoding='utf-8', timeout=3600, cwd=MIDDLEWARE, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'PYTHONUTF8': '1'})
    if ran.returncode: raise RuntimeError(ran.stderr[-4000:])
    got = json.loads(ran.stdout.splitlines()[-1])
    if 'skip' in got: raise unittest.SkipTest(got['skip'])
    return got


@unittest.skipUnless(NODE, 'needs node')
class TheNote(unittest.TestCase):
    """page_script.py `LISTENER` in a real Chromium, with what it sends collected."""
    @classmethod
    def setUpClass(cls):
        from page_script import LISTENER
        cls.got = driven(NOTES, stdin=LISTENER)

    def control(self, name, event='focusin'):
        sent = self.got[name][event]
        return None if sent is None else sent['control']

    def test_it_is_on_the_focusin_and_on_the_reading(self):
        for event in ('focusin', 'reading'):
            self.assertEqual(self.control('text', event), {'disabled': False, 'readOnly': False, 'required': False, 'invalid': False, 'placeholder': 'p', 'value': 'abc', 'sel': [0, 3], 'names': {'placeholder': 'p'}}, event)

    def test_only_a_key_that_types_into_a_field_is_said_to_end_the_reading_with_typing(self):
        self.assertEqual(self.got['keys'], {'typed': True, 'tab': None, 'shortcut': None, 'button': None})

    def test_a_password_is_sent_as_bullets(self):
        self.assertEqual(self.control('password')['value'], '\u2022' * 6)

    def test_a_string_over_the_cut_is_left_out(self):
        self.assertEqual(set(self.control('long')), {'disabled', 'readOnly', 'required', 'invalid', 'names'})
        self.assertEqual(self.control('long')['names'], {})

    def test_a_note_is_at_most_2_kb_as_sent(self):
        self.assertEqual(len(self.control('widest')['value']), 200)
        self.assertLessEqual(self.got['widest']['focusin']['bytes'], 2048)

    def test_the_fields_of_each_kind(self):
        self.assertEqual((self.control('textarea')['value'], self.control('textarea')['readOnly']), ('one\ntwo', True))
        self.assertEqual(self.control('editable')['value'], 'hi')
        self.assertEqual((self.control('number')['value'], self.control('number')['required']), ('12', True))
        self.assertNotIn('value', self.control('words'))
        self.assertNotIn('value', self.control('bad'))
        for name in ('nested', 'checkbox', 'button'): self.assertNotIn('value', self.control(name), name)      # `nested`: an editor's inner part, whose host is the field

    def test_expanded_is_noted_where_the_field_says_it(self):
        self.assertIs(self.control('combo')['expanded'], False)
        self.assertNotIn('expanded', self.control('text'))

    def test_invalid_is_as_blink_has_it(self):
        self.assertEqual({name: self.control(name)['invalid'] for name in ('native', 'said', 'denied', 'unwilled', 'needed', 'aria', 'custom')},
                         {'native': True, 'said': True, 'denied': False, 'unwilled': False, 'needed': False, 'aria': True, 'custom': True})

    def test_invalid_is_what_the_browser_s_own_tree_says(self):
        for name, got in self.got.items():
            if name == 'keys': continue
            if got['focusin'] is not None and 'invalid' in got['focusin']['control']: self.assertEqual(got['focusin']['control']['invalid'], got['browserInvalid'], name)


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TypedIntoAtOnce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), os.environ.get('AE_TYPED_LOADS', '3'), json.dumps(CASES))

    def said(self, name):
        """(the focus announcement, what NVDA+Tab says) of each load's one move to the field."""
        for load in self.got[name]:
            self.assertEqual(load['errors'], [], name)
            self.assertEqual(len(load['focus']), 1, (name, load['focus']))
        return [load['focus'][0] for load in self.got[name]]

    def check(self, name, ending, never=('zq', '7788')):
        for text, repeated in self.said(name):
            for phrase in (text, repeated):
                self.assertTrue(phrase.endswith(ending), (name, phrase))
                for typed in never: self.assertNotIn(typed, phrase, name)

    def test_nvda_s_tab_says_what_the_fleet_heard(self):
        fleet = json.loads((RUNTIME / 'fixtures' / 'a11-1110' / 'nvda.json').read_text(encoding='utf-8'))['typed']['said']
        for name, said in fleet.items(): self.assertEqual({repeated for _, repeated in self.said(name)}, {said}, name)

    def test_an_empty_field(self): self.check('empty', 'blank')
    def test_a_filled_one(self): self.check('filled', 'abc')
    def test_one_with_a_placeholder(self): self.check('placeholder', 'Your name, blank')
    def test_one_whose_page_removes_the_placeholder_at_the_focus(self):
        self.check('removed', 'blank', never=('zq', 'Your name'))
    def test_a_password(self): self.check('password', 'blank', never=('zq', '\u2022', '*'))
    def test_a_textarea(self): self.check('textarea', 'blank')
    def test_a_contenteditable(self): self.check('editable', 'blank')
    def test_a_number_field(self): self.check('number', '', never=('7788',))
    def test_a_field_the_typing_marked_invalid(self): self.check('marked', 'blank', never=('zq', 'invalid'))
    def test_a_field_the_typing_made_read_only(self): self.check('locked', 'blank', never=('zq', 'read only'))
    def test_a_field_the_typing_made_required(self): self.check('needed', 'blank', never=('zq', 'required'))
    def test_a_field_in_a_frame(self): self.check('framed', 'blank')


if __name__ == '__main__': unittest.main()
