"""A11-1024: what a page says does not depend on the page its worker read before it.

NVDA says a language where it differs from the one it last said, and what it has said of the elements round the focus is not said again, and the list level it last said decides where the next one is said. One NVDA reads every page of a worker, so all of it passed from page to page.

Run through NVDA's source where it is installed, over small trees made here."""
import json, os, pathlib, subprocess, sys, types, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from predictor.speaking import Speaking
from predictor.speech_state import REMEMBERED
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
import sweeper
from predictor.predictor import Predictor

def node(role, *kids, **extra): return (dict({'role': role, 'state': {}, 'defaultActionVerb': 'clickAncestor', 'indexInParent': 0, 'standardActions': [], 'hasPopup': '', 'value': '', 'display': 'block', 'location': {'left': 0, 'top': 0, 'width': 300, 'height': 20}}, **extra), kids)

def words(*parts): return node('paragraph', *[node('staticText', name=said, language=lang) for said, lang in parts], language=parts[0][1])

def tree(title, lang, *kids, focus=None):
    nodes = []
    def place(made, depth):
        fields, under = made
        out = dict(fields, ix=len(nodes), uid=len(nodes) + 1000 * trees_of[title], depth=depth, backendId=len(nodes) + 1000 * trees_of[title])
        out.setdefault('language', lang)
        nodes.append(out)
        ixs = [place(kid, depth + 1) for kid in under]
        for n, k in enumerate(ixs): nodes[k]['indexInParent'] = n
        if ixs: out['childrenIx'] = ixs
        return out['ix']
    trees_of.setdefault(title, len(trees_of) + 1)
    url = 'http://%s.test/' % title.lower()
    place(node('rootWebArea', *kids, name=title, url=url, docUrl=url, docTitle=title, docLoaded=True, state={'focusable': True}), 0)
    focus_ix = 0 if focus is None else next(n['ix'] for n in nodes if n.get('name') == focus)
    nodes[focus_ix]['state'] = dict(nodes[focus_ix]['state'], focused=True)
    return {'nodes': nodes, 'focusIx': focus_ix, 'url': url, 'title': title, 'sel': None, 'ms': 1, 'why': ['mutation']}
trees_of = {}

def english(**kw): return tree('Plain', 'en-US', words(('Hello there', 'en-US')), **kw)
def german(**kw): return tree('Deutsch', 'de-DE', words(('Guten Tag', 'de-DE')), **kw)
def mixed(**kw): return tree('Gemischt', 'de-DE', words(('Guten Tag ', 'de-DE'), ('Hello there', 'en-US')), **kw)
def field(name, lang, *before, **kw): return tree(name, lang, *before, node('textField', name='Search', state={'focusable': True, 'editable': True}), **kw)
def german_field(**kw): return field('Feld', 'de-DE', words(('Guten Tag', 'de-DE')), **kw)
def links(**kw): return tree('Links', 'en-US', node('genericContainer', node('link', node('staticText', name='One'), name='One', url='http://links.test/one', state={'focusable': True}), defaultActionVerb='click'), **kw)

def levelled(title, level, **kw):
    item = node('listItem', node('staticText', name=title + ' item'), name=title + ' item', hierarchicalLevel=level, posInSet=1, setSize=2, state={'focusable': True})
    return tree(title, 'en-US', node('list', item, state={'focusable': True}), **kw)

class Worker:
    'One runtime from its start: NVDA has said no language yet.'
    def __init__(self):
        self.records = []; self.t = 1000
        self.predictor = Predictor(self.records.append, sweeps=False)      # boots NVDA where no worker before has
        import speech.speech
        speech.speech._speechState.lastReportedLanguage = None

    def read(self, page, snap, why='mutation'):
        self.t += 100
        self.predictor.on_snapshot(dict(snap, page=page, t=self.t, why=[why]))

    def focus(self, page, snap):
        self.t += 100
        focused = snap['nodes'][snap['focusIx']]
        self.predictor.on_page_event({'e': 'focusin', 'url': snap['url'], 'page': page, 't': self.t, 'backendNodeId': focused['backendId'], 'tag': 'input' if focused['role'] == 'textField' else 'a'})
        self.read(page, snap, why='focusin')

    def type(self, page, snap):
        self.t += 100
        self.predictor.on_page_event({'e': 'keydown', 'url': snap['url'], 'page': page, 't': self.t, 'key': 'a', 'at': {'editable': True}})
        self.read(page, snap, why='keydown')

    def said(self, page, cause):
        return [r['text'] for r in self.records if r['kind'] == 'speech' and r['page'] == page and r['cause'] == cause]

def loads(*pages):
    worker = Worker()
    for n, snap in enumerate(pages, 1): worker.read(n, snap)
    return [worker.said(n, 'load')[0] for n in range(1, len(pages) + 1)]

def typed(between):
    worker = Worker()
    worker.read(1, german_field()); worker.focus(1, german_field(focus='Search'))
    if between: worker.read(2, english())
    worker.type(1, german_field(focus='Search'))
    return worker.said(1, 'typed')

def item_line(another_between):
    worker = Worker()
    worker.read(1, levelled('Top', 1))
    if another_between: worker.read(2, levelled('Other', 1)); worker.focus(2, levelled('Other', 1, focus='Other item'))
    worker.focus(1, levelled('Top', 1, focus='Top item'))
    return worker.said(1, 'focus')

def first_stop(keys_after_the_load):
    worker = Worker()
    worker.read(1, field('Form', 'en-US')); worker.focus(1, field('Form', 'en-US', focus='Search'))
    if not keys_after_the_load: worker.type(1, field('Form', 'en-US', focus='Search'))
    worker.read(2, links())
    if keys_after_the_load: worker.type(1, field('Form', 'en-US', focus='Search'))
    worker.focus(2, links(focus='One'))
    return {'load': worker.said(2, 'load'), 'stop': worker.said(2, 'focus'), 'typed': worker.said(1, 'typed')}

out = {'english': loads(english(), english(), german(), english()), 'mixed': [loads(mixed())[0], loads(english(), mixed())[1], loads(german(), mixed())[1]],
       'typed': [typed(False), typed(True)], 'items': [item_line(False), item_line(True)], 'stops': [first_stop(False), first_stop(True)]}
import driver
out['buffers'] = len(driver.L.buffers)
modules = Worker().predictor.nvda
def swept(before):
    sweeper.sweep_snapshot(dict(before, t=0), modules)
    start = len(driver.SPY.sequences)
    found = sweeper.sweep_snapshot(dict(tree('Heading', 'en-US', node('heading', node('staticText', name='Welcome'), name='Welcome', hierarchicalLevel=1), words(('More', 'en-US'))), t=0), modules)
    said = [[part for part in sequence if isinstance(part, str)] for sequence in driver.SPY.sequences[start:]]
    return dict(found['lists'], errors=found['errors'], said=said)
out['swept'] = [swept(german()), swept(english())]
print(json.dumps(out))"""


def speaking(state, press=lambda *_: None):
    """A `Speaking` over stand-ins: `state` is NVDA's speech state, and `press` what NVDA+Tab does."""
    it = Speaking()
    it.driver = types.SimpleNamespace(SPY=types.SimpleNamespace(sequences=[]), _flush=lambda: None, press=press)
    it.doc = types.SimpleNamespace(b=None); it.stats = {'speechMs': 0.0}; it.report_focus = True; it.records = []; it.emit_record = lambda record: None
    return it, {'speech.speech': types.SimpleNamespace(_speechState=state), 'shapes': types.SimpleNamespace(shape_of=lambda text: ())}


class WithNvdaStoodIn(unittest.TestCase):
    def setUp(self):
        remembered = dict.fromkeys(REMEMBERED)
        self.state = types.SimpleNamespace(**{**remembered, 'lastReportedLanguage': 'de'})
        self.page = types.SimpleNamespace(uid=1, url='http://x/', remembered={**remembered, 'lastReportedLanguage': 'en', 'oldTreeLevel': 2}, spoke_load=False, focus_uid=None, top_said=None)

    def test_nvda_tab_starts_from_the_language_the_action_left(self):
        heard_from = []
        it, modules = speaking(self.state, press=lambda *_: heard_from.append(self.state.lastReportedLanguage))
        def action(): self.state.lastReportedLanguage = 'fr'; it.driver.SPY.sequences.append(['Link'])
        with mock.patch.dict(sys.modules, modules): it.speak('focus', 0, self.page, None, action, report=True)
        self.assertEqual(heard_from, ['fr'])

    def test_nvda_tab_alone_is_said_from_the_pages_language_and_leaves_its_own_to_the_page(self):
        heard_from = []
        def press(*_): heard_from.append(self.state.lastReportedLanguage); self.state.lastReportedLanguage = 'fr'
        it, modules = speaking(self.state, press)
        with mock.patch.dict(sys.modules, modules): it.repeat_focus(self.page)
        self.assertEqual((heard_from, self.page.remembered['lastReportedLanguage']), (['en'], 'fr'))

    def test_a_pages_words_go_on_from_the_table_cell_said_for_that_page_and_leave_their_own_to_it(self):
        cell = ('oldTableID', 'oldRowNumber', 'oldRowSpan', 'oldColumnNumber', 'oldColumnSpan')
        it, modules = speaking(self.state); heard_from = []
        self.page.remembered.update(dict.fromkeys(cell, 3)); vars(self.state).update(dict.fromkeys(cell, 7))
        def action(): heard_from.extend(getattr(self.state, name) for name in cell); vars(self.state).update(dict.fromkeys(cell, 5))
        with mock.patch.dict(sys.modules, modules): it.speak('focus', 0, self.page, None, action)
        self.assertEqual((heard_from, [self.page.remembered[name] for name in cell]), ([3] * len(cell), [5] * len(cell)))

    def test_what_is_not_heard_changes_nothing_remembered(self):
        it, modules = speaking(self.state); before = dict(vars(self.state))
        with mock.patch.dict(sys.modules, modules): it.muted(lambda: vars(self.state).update(dict.fromkeys(REMEMBERED, 9)))
        self.assertEqual(vars(self.state), before)

    def rebuilt(self):
        """What is loaded, unheard, as the document of a page whose focus is on the document is built again."""
        it, modules = speaking(self.state); loaded = []
        it.doc = None; it.doc_page = None; it.load_speech = loaded.append
        it.live = types.SimpleNamespace(LiveDoc=lambda session: types.SimpleNamespace(b=types.SimpleNamespace()))
        snap = {'focusIx': 0, 'sel': None, 'nodes': [{'ix': 0, 'uid': 0, 'role': 'rootWebArea'}]}
        with mock.patch.dict(sys.modules, modules): it.document_for(self.page, snap)
        return len(loaded)

    def test_a_page_whose_load_was_not_told_is_not_loaded_unheard(self):
        self.assertEqual(self.rebuilt(), 0)

    def test_a_page_whose_load_was_told_is(self):
        self.page.spoke_load = True
        self.assertEqual(self.rebuilt(), 1)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class EachPageItsOwnSpeechState(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-4000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_an_english_page_says_the_same_load_line_after_any_page_and_never_english(self):
        first, after_english, _, after_german = self.found['english']
        self.assertEqual((after_english, after_german), (first, first))
        self.assertIn('Hello there', first)
        self.assertNotIn('English', first)

    def test_a_german_page_says_english_before_its_english_part_wherever_it_is_read(self):
        alone, after_english, after_german = self.found['mixed']
        self.assertEqual((after_english, after_german), (alone, alone))
        self.assertIn('English, Hello there', alone)

    def test_a_typed_character_is_said_the_same_whatever_another_page_said_between(self):
        alone, between = self.found['typed']
        self.assertEqual(len(alone), 1)
        self.assertEqual(between, alone)

    def test_a_list_item_says_its_level_where_a_new_nvda_would_after_a_page_with_a_list_of_the_same_level(self):
        alone, between = self.found['items']
        self.assertEqual(between, alone)
        self.assertIn('level 1, Top item', alone[0])

    def test_keys_told_after_the_next_pages_load_leave_its_first_stop_as_it_was(self):
        before, after = self.found['stops']
        self.assertEqual((len(before['stop']), len(after['typed'])), (1, 1))
        self.assertIn('clickable', before['load'][0])
        self.assertEqual(after['stop'], before['stop'])

    def test_a_sweep_reads_and_lists_the_same_after_any_tree(self):
        after_german, after_english = self.found['swept']
        self.assertIn('Welcome', json.dumps(after_german['headings']))
        self.assertIn('Welcome', json.dumps(after_german['said']))
        self.assertEqual(after_german, after_english)

    def test_one_live_buffer_is_held(self):
        self.assertEqual(self.found['buffers'], 1)


if __name__ == '__main__': unittest.main()
