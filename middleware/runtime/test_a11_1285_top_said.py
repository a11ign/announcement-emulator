"""A11-1285: what NVDA's Control+Home said is what the next Tab is compared with. NVDA counts the containers of what it says against those of what it last spoke in the document (speech/speech.py:1588, :1636-1645, :1992 of
release-2026.3.2), and Control+Home speaks the top line (cursorManager.py:526, :242), so a clickable or a landmark round the top is not said again at the stop.

Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import types, unittest

from predictor.tabs import Tabs

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import URL, node, run, stops, tab, told
from test_a11_1084_walk_start import control_home

CLICKABLE = ('genericContainer', {'defaultActionVerb': 'click'}, 'clickable')
LANDMARK = ('navigation', {}, 'navigation landmark')
KINDS = (CLICKABLE, LANDMARK)


def made(uid, role, name='', *kids, **extra): return (uid, role, name, kids, extra)
def words(uid, said, **extra): return made(uid, 'paragraph', '', made(uid + 1, 'staticText', said, **extra), display='block', **extra)      # a block: else the top line runs on into what follows
def link(uid, name, **extra): return made(uid, 'link', name, focusable=True, **extra)
def wrapper(kind, *kids): return made(90, kind[0], '', *kids, display='block', **kind[1])
EMPTY = made(80, 'genericContainer', display='block')      # without it the wrapper takes the index of the first node it wraps, which is what NVDA knows a node by here


def tree(*top, t=100, focus=None, page=1, url=URL):
    """A loaded document of `top`, depth first; each node keeps its uid whatever its index, and the browser's focus is on the node `focus`."""
    nodes = []

    def place(spec, depth):
        uid, role, name, kids, extra = spec
        focusable = extra.get('focusable', False)
        out = node(len(nodes), role, name, focusable=focusable, **{k: v for k, v in extra.items() if k != 'focusable'})
        out.update(uid=uid, backendId=uid, depth=depth)
        if uid == focus: out['state'] = dict(out['state'], focused=True)
        nodes.append(out)
        out['childrenIx'] = [place(kid, depth + 1) for kid in kids]
        return out['ix']

    place(made(1, 'rootWebArea', 'Test page', *top, htmlTag='#document', url=url, docUrl=url, docTitle='Test page', docLoaded=True), 0)
    focus_ix = next((n['ix'] for n in nodes if n['uid'] == focus), 0)
    return {'nodes': nodes, 'focusIx': focus_ix, 'sel': None, 'url': url, 'title': 'Test page', 't': t, 'ms': 5, 'page': page, 'viewport': {'pageX': 0, 'pageY': 0, 'clientWidth': 900, 'clientHeight': 600}}


def focusin(uid, t): return {'e': 'focusin', 't': t, 'page': 1, 'url': URL, 'pageUrl': URL, 'backendNodeId': uid, 'tag': 'a', 'names': []}


TOP, STOP = words(10, 'Harbour weather'), link(20, 'Tides')
BARE = (TOP, STOP)
def round_both(kind): return (EMPTY, wrapper(kind, TOP, STOP))
def round_the_stop(kind): return (TOP, EMPTY, wrapper(kind, STOP))


def walk(before, after, *keys):
    """The page loads as `before` and is then as `after`; `keys` are pressed, and the Tab after them reaches the link."""
    return [('snap', tree(*before)), ('snap', tree(*after, t=150)), *keys, ('page', tab(200)), ('page', focusin(20, 201)), ('snap', tree(*after, t=300, focus=20))]


def at_the_stop(records): return stops(records)[-1]
def errors(records): return [r for r in records if r['kind'] == 'error']


HOME = ('page', control_home(180))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WhatControlHomeSaid(unittest.TestCase):
    def check(self, feed, said, kind):
        records = run(*feed)
        self.assertEqual(errors(records), [])
        self.assertEqual(at_the_stop(records), f'{kind[2]}, Tides, link' if said else 'Tides, link')

    def test_a_container_round_the_top_and_the_stop_is_not_said_again(self):
        for kind in KINDS:
            with self.subTest(kind[2]): self.check(walk(BARE, round_both(kind), HOME), False, kind)

    def test_without_control_home_it_is_said(self):
        for kind in KINDS:
            with self.subTest(kind[2]): self.check(walk(BARE, round_both(kind)), True, kind)

    def test_one_round_the_stop_alone_is_said(self):
        for kind in KINDS:
            with self.subTest(kind[2]): self.check(walk(BARE, round_the_stop(kind), HOME), True, kind)

    def test_one_put_round_both_after_the_key_is_said(self):
        """The top line is said from the tree in force at the key, not from the newest."""
        for kind in KINDS:
            with self.subTest(kind[2]):
                late = tree(*round_both(kind), t=190)
                feed = [('snap', tree(*BARE)), ('snap', tree(*BARE, t=150)), ('snap', late), HOME, ('page', tab(200)), ('page', focusin(20, 201)), ('snap', tree(*round_both(kind), t=300, focus=20))]
                self.check(feed, True, kind)

    def test_in_focus_mode_the_key_says_nothing(self):
        field = made(30, 'textField', 'Search', focusable=True, state={'editable': True}, display='block')
        for kind in KINDS:
            with self.subTest(kind[2]):
                body = (EMPTY, wrapper(kind, TOP, field, STOP))
                def feed(*keys): return [('snap', tree(field, STOP)), ('page', focusin(30, 120)), ('snap', tree(field, STOP, t=130, focus=30)), ('snap', tree(*body, t=150, focus=30)), *keys,
                                         ('page', tab(200)), ('page', focusin(20, 201)), ('snap', tree(*body, t=300, focus=20))]
                self.assertEqual(stops(run(*feed(('page', control_home(180, at={'editable': True}))))), stops(run(*feed())))

    def test_it_is_still_compared_with_after_another_page_has_been_read(self):
        """The document is then built again, with the focus on a link outside the container: nothing else tells it what NVDA said of the top."""
        other, outside = 'http://pages.test/other', link(30, 'Wind')
        for kind in KINDS:
            with self.subTest(kind[2]):
                body = (*round_both(kind), outside)
                feed = [('snap', tree(TOP, STOP, outside)), ('page', focusin(30, 120)), ('snap', tree(TOP, STOP, outside, t=130, focus=30)), ('snap', tree(*body, t=150, focus=30)), HOME,
                        ('snap', tree(words(40, 'Elsewhere'), t=190, page=2, url=other)), ('page', tab(200)), ('page', focusin(20, 201)), ('snap', tree(*body, t=300, focus=20))]
                self.check(feed, False, kind)


    def test_a_language_the_top_line_said_is_not_said_again(self):
        """NVDA did say the top line, so what it remembers of it is what it goes on from."""
        def body(language, said):
            part = lambda uid, words: made(uid, 'staticText', words, language=language)
            return (made(10, 'paragraph', '', part(11, said), display='block', language=language), made(20, 'link', 'Tides', part(21, 'Tides'), focusable=True, language=language))
        before, after = body('de-DE', 'Guten Tag'), body('en-US', 'Hello there')
        self.assertEqual(at_the_stop(run(*walk(before, after, HOME))), 'Tides, link')
        self.assertEqual(at_the_stop(run(*walk(before, after))), 'English, Tides, link')


class TheKeysWords(unittest.TestCase):
    def press(self, control_home_of_nvda):
        """`note_caret_to_top` on a stand-in, whose Control+Home is `control_home_of_nvda`: (the page, the trees read after, the records, what NVDA has been heard to say)."""
        page, read, records, said = types.SimpleNamespace(last={'t': 100, 'ms': 5}, trees=[], caret_top=None, remembered=None, uid=1, url=URL), [], [], ['said before']
        predictor = Tabs()
        predictor.document_for, predictor.read_from, predictor.emit = lambda page, snap: None, read.append, records.append
        predictor.press_control_home = lambda snap, key: control_home_of_nvda(said)
        predictor.doc = types.SimpleNamespace(b=types.SimpleNamespace(passThrough=False))
        predictor.driver = types.SimpleNamespace(SPY=types.SimpleNamespace(sequences=said), _flush=lambda: None)
        predictor.note_caret_to_top(page, control_home(180))
        return page, read, records, said

    def test_they_are_dropped(self):
        _, _, records, said = self.press(lambda said: said.append('the top line'))
        self.assertEqual((said, records), (['said before'], []))

    def test_where_nvdas_code_fails_it_is_recorded_and_the_caret_is_at_the_top_all_the_same(self):
        def fails(said):
            said.append('half a line')
            raise ValueError('made tree')
        page, read, records, said = self.press(fails)
        self.assertEqual((page.caret_top['t'], read, said, [(r['where'], r['message']) for r in records]), (180, [page.last], ['said before'], [('top-said', 'ValueError: made tree')]))


if __name__ == '__main__': unittest.main()
