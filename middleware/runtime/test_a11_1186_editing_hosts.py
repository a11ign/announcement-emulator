"""A11-1186: a field's text is in the nodes under it, which NVDA reads, where Chromium marks it a non-atomic text field root: an ARIA text field, or the root of what is editable, whichever kind of editing it
allows (axtree.py `is_non_atomic_text_field_root`). Foresay took the kind of editing for it, so that an editor that is `contenteditable="plaintext-only"` was one text, without the button in it (rules.md `editable-nodes`).

Pure tests of the fact and of what reads it, then the words of the runtime with real NVDA over the generated page sample-suite/pages/a11-1186. The browser tests skip where node, playwright (`pnpm --dir middleware
install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, os, pathlib, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
sys.path.insert(0, str(RUNTIME.parent.parent / 'emu'))
import standin
from test_a11_1110_typed import HAVE, NODE, PYTHON, driven
from axtree import is_non_atomic_text_field_root
from predictor import control_note
from predictor.trees import index_children

PAGE = RUNTIME.parent / 'sample-suite' / 'pages' / 'a11-1186' / 'editors.html'
EDITORS = ('rich', 'plaintext', 'empty', 'bare')
CASES = (*EDITORS, 'named', 'aria', 'nobutton', 'placeholder', 'input', 'editableinput', 'textarea')

BUTTON = 'Pick a colour: teal, menu button, collapsed, sub Menu'
INSIDE = 'Name the, menu button, collapsed, sub Menu, of the boat'      # the role alone: its name is its `aria-label`, which is no text of it
NAMED_BY_WORDS = 'Name the, menu button, collapsed, sub Menu, teal, of the boat'
LISTED = [BUTTON, 'Name the, ' + BUTTON + ', of the boat']


def element(tag, **attrs): return {'type': 1, 'tag': tag, 'attrs': attrs}


class TheFact(unittest.TestCase):
    def marked(self, role, d, editable=False): return is_non_atomic_text_field_root(role, d, d.get('attrs', {}), editable)

    def test_an_editing_host_of_each_kind_is_one(self):
        for value in ('', 'true', 'plaintext-only', 'PlainText-Only', None):
            self.assertTrue(self.marked('genericContainer', element('div', contenteditable=value), True), value)

    def test_an_aria_text_field_is_one_with_no_editing_at_all(self):
        for role in ('textField', 'searchBox'): self.assertTrue(self.marked(role, element('div', role='textbox')), role)

    def test_the_body_of_an_editable_document_is_one(self): self.assertTrue(self.marked('genericContainer', element('body'), True))

    def test_an_input_and_a_textarea_never_are(self):
        for tag in ('input', 'textarea'): self.assertFalse(self.marked('textField', element(tag, contenteditable='true'), True), tag)

    def test_what_only_takes_its_editing_from_its_host_is_not(self):
        self.assertFalse(self.marked('paragraph', element('p'), True))
        self.assertFalse(self.marked('genericContainer', element('div', contenteditable='false')))
        self.assertFalse(self.marked('staticText', {'type': 3, 'tag': '#text', 'attrs': {}}, True))
        self.assertFalse(self.marked('textField', {}))      # a node with no element of the page's own


class TheStandIn(unittest.TestCase):
    def test_a_marked_node_has_its_children_whatever_its_role(self):
        nodes = [{'ix': 0, 'uid': 1, 'depth': 0, 'role': 'slider', 'state': {'editable': True}, 'nameFrom': 'none', 'nonAtomicTextFieldRoot': True},
                 {'ix': 1, 'uid': 2, 'depth': 1, 'role': 'staticText', 'state': {}, 'nameFrom': 'contents', 'name': 'Go'}]
        self.assertFalse(standin.build_platform_tree(nodes).is_leaf)      # AXNode::IsLeaf asks this before the role (ax_node.cc:2433)


class TheTextOfALeaf(unittest.TestCase):
    """AXComputedNodeData::ComputeTextContentUTF8 (ax_computed_node_data.cc:460-486)."""
    def text(self, name_from):
        nodes = [{'ix': 0, 'uid': 1, 'depth': 0, 'role': 'popUpButton', 'state': {}, 'nameFrom': name_from, 'name': 'Flavor'},
                 {'ix': 1, 'uid': 2, 'depth': 1, 'role': 'staticText', 'state': {}, 'nameFrom': 'contents', 'name': 'teal'}]
        return standin.build_platform_tree(nodes).text_content()

    def test_a_leaf_named_by_what_it_does_not_draw_has_none(self):
        for name_from in ('attribute', 'attributeExplicitlyEmpty', 'relatedElement', 'title', 'caption'): self.assertEqual(self.text(name_from), '', name_from)

    def test_one_named_by_its_words_has_them(self):
        for name_from in ('contents', 'value', 'placeholder'): self.assertEqual(self.text(name_from), 'teal', name_from)


class TheNoteOfAFocus(unittest.TestCase):
    def test_a_plain_text_editor_is_compared_by_the_texts_under_it(self):
        field = {'uid': 1, 'role': 'textField', 'value': 'one\ntwo', 'nonAtomicTextFieldRoot': True, 'state': {'editable': True}, 'childrenIx': [1]}
        snap = {'nodes': [dict(field, ix=0, depth=0), {'ix': 1, 'uid': 2, 'role': 'staticText', 'name': 'one two', 'backendId': 4, 'depth': 1, 'state': {}, 'childrenIx': []}]}
        index_children(snap)
        self.assertTrue(control_note.holds(snap, snap['nodes'][0], 'one\n\ntwo'))


# A runtime and a browser context of its own for each case, so that none depends on the one before; the sweeps are made as the drain ends.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, file, cases] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const name of JSON.parse(cases)) {
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext();
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    await page.goto(`https://pages.test/?case=${name}`);
    await loaded;
    await page.waitForTimeout(1000);      // the load has gone quiet
    await page.keyboard.press('Tab');
    await page.waitForTimeout(1000);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    const speech = (stops) => records.filter((r) => r.kind === 'speech' && (r.cause === 'focus') === stops);
    got[name] = {load: speech(false).map((r) => r.text), moves: speech(true).map((r) => r.text), focus: speech(true).map((r) => r.repeatFocus), fields: records.filter((r) => r.kind === 'sweep').at(-1)?.lists.formFields,
                 errors: records.filter((r) => r.kind === 'error').map((r) => r.message)};
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), json.dumps(CASES))

    def said(self, name):
        got = self.got[name]
        self.assertEqual(got['errors'], [], name)
        self.assertEqual(len(got['focus']), 1, (name, got['focus']))
        return got['focus'][0], got['fields']

    def test_an_editor_of_any_kind_of_editing_is_read_with_its_button(self):
        for name in EDITORS:
            focus, fields = self.said(name)
            self.assertTrue(focus.endswith(INSIDE), (name, focus))
            self.assertEqual(fields, LISTED, name)

    def test_a_button_named_by_its_own_words_is_read_with_them(self):
        focus, _ = self.said('named')
        self.assertTrue(focus.endswith(NAMED_BY_WORDS), focus)

    def test_each_is_said_to_have_many_lines(self):
        for name in EDITORS: self.assertIn('multi line', self.said(name)[0], name)

    def test_an_aria_text_field_with_no_editing_has_its_button_too(self):
        focus, fields = self.said('aria')
        self.assertEqual(focus, 'Notes, edit, focused, multi line, Name the \ufffc of the boat')      # IA2TextTextInfo: not editable, so NVDA says the object's own text
        self.assertEqual(fields, [BUTTON])

    def test_the_words_of_the_other_fields_are_as_they_were(self):
        for name, words in (('nobutton', 'Notes, edit, focused, multi line, Name the of the boat'), ('placeholder', 'Notes, edit, focused, multi line, blank'),
                            ('input', 'Notes, edit, focused, selected Name the of the boat'),
 ('textarea', 'Notes, edit, focused, multi line, Name the of the boat')):
            self.assertEqual(self.said(name), (words, []), name)


    def test_an_input_with_contenteditable_is_said_as_any_input_is(self):
        """`editableinput`: the page's note read its text as an editing host's, which an input has none of (A11-1232)."""
        self.assertEqual(self.said('editableinput'), ('Notes, edit, focused, selected Name the of the boat', []))


if __name__ == '__main__': unittest.main()
