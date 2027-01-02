"""A11-1285: what NVDA's Control+Home said is what the next Tab is compared with. NVDA counts the containers of what it says against those of what it last spoke in the document (speech/speech.py:1588, :1636-1645, :1992 of
release-2026.3.2), and Control+Home speaks the top line (cursorManager.py:526, :242), so a clickable or a landmark round the top is not said again at the stop.

Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import sys, types, unittest
from unittest import mock

from predictor.speaking import Speaking
from predictor.speech_state import REMEMBERED
from predictor.tabs import Tabs

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import URL, node, run, stops, tab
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
OTHER, OUTSIDE = 'http://pages.test/other', link(30, 'Wind')
def elsewhere(t):
    """Another page is read and hears a key, so NVDA's document is that page's; the one built for the first page after it is new."""
    return [('snap', tree(words(40, 'Elsewhere'), t=t, page=2, url=OTHER)), ('page', {'e': 'keydown', 't': t, 'page': 2, 'url': OTHER, 'pageUrl': OTHER, 'key': 'Escape', 'at': {'editable': False}})]


ELSEWHERE = elsewhere(190)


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
        for kind in KINDS:
            with self.subTest(kind[2]): self.check(self.with_a_link_outside(kind, HOME, *ELSEWHERE, ('page', tab(200)), ('page', focusin(20, 201))), False, kind)

    def test_a_focus_move_without_tab_is_compared_with_it_after_another_page(self):
        """No Tab: the move is told through a document that was built again."""
        for kind in KINDS:
            with self.subTest(kind[2]): self.check(self.with_a_link_outside(kind, HOME, *ELSEWHERE, ('page', focusin(20, 201))), False, kind)

    def test_another_page_read_between_the_tab_and_its_move_changes_nothing(self):
        for kind in KINDS:
            with self.subTest(kind[2]): self.check(self.with_a_link_outside(kind, HOME, ('page', tab(185)), *ELSEWHERE, ('page', focusin(20, 201))), False, kind)

    def test_after_a_stop_it_is_that_stop_and_not_the_top_that_is_compared_with(self):
        """The focus has moved on to another link outside, so NVDA last spoke there, and the container is new to it."""
        other_link = link(31, 'Waves')
        for kind in KINDS:
            with self.subTest(kind[2]):
                body = (*round_both(kind), OUTSIDE, other_link)
                feed = [('snap', tree(TOP, STOP, OUTSIDE, other_link)), ('page', focusin(30, 120)), ('snap', tree(TOP, STOP, OUTSIDE, other_link, t=130, focus=30)), ('snap', tree(*body, t=150, focus=30)), HOME,
                        ('page', focusin(31, 182)), ('snap', tree(*body, t=185, focus=31)), *ELSEWHERE, ('page', focusin(20, 201)), ('snap', tree(*body, t=300, focus=20))]
                self.check(feed, True, kind)

    def test_the_top_is_said_from_the_keys_tree_after_the_trees_of_then_are_dropped(self):
        for kind in KINDS:
            with self.subTest(kind[2]):
                bare, late = (TOP, STOP, OUTSIDE), (*round_both(kind), OUTSIDE)
                feed = [('snap', tree(*bare)), ('page', focusin(30, 120)), ('snap', tree(*bare, t=130, focus=30)), ('snap', tree(*bare, t=150, focus=30)), HOME,
                        *[('snap', tree(*late, t=t, focus=30)) for t in range(5000, 7000, 100)], *elsewhere(7000),
                        ('page', tab(7100)), ('page', focusin(20, 7101)), ('snap', tree(*late, t=7200, focus=20))]
                self.check(feed, True, kind)

    def with_a_link_outside(self, kind, *events):
        """A link outside the container has the focus as the container is put round the rest; `events` follow."""
        body = (*round_both(kind), OUTSIDE)
        return [('snap', tree(TOP, STOP, OUTSIDE)), ('page', focusin(30, 120)), ('snap', tree(TOP, STOP, OUTSIDE, t=130, focus=30)), ('snap', tree(*body, t=150, focus=30)), *events,
                ('snap', tree(*body, t=300, focus=20))]


    def test_a_language_the_top_line_said_is_not_said_again(self):
        """NVDA did say the top line, so what it remembers of it is what it goes on from."""
        def body(language, said):
            part = lambda uid, words: made(uid, 'staticText', words, language=language)
            return (made(10, 'paragraph', '', part(11, said), display='block', language=language), made(20, 'link', 'Tides', part(21, 'Tides'), focusable=True, language=language))
        before, after = body('de-DE', 'Guten Tag'), body('en-US', 'Hello there')
        self.assertEqual(at_the_stop(run(*walk(before, after, HOME))), 'Tides, link')
        self.assertEqual(at_the_stop(run(*walk(before, after))), 'English, Tides, link')


class WhereTheCaretIs(unittest.TestCase):
    def test_saying_the_top_leaves_the_caret_and_what_moved_it(self):
        """Each alone keeps the next Tab right after a focus move (test_a11_1224_order_in_one_ms), and NVDA's Tab reads both."""
        buffer = types.SimpleNamespace(selection='the focus', _lastCaretMoveWasFocus=True)
        def press(b, key): b.selection, b._lastCaretMoveWasFocus = 'the top', False
        predictor = Speaking()
        predictor.driver = types.SimpleNamespace(press=press)
        predictor.read_from, predictor.doc = lambda snap: None, types.SimpleNamespace(b=buffer, refresh=lambda: None)
        predictor.press_control_home(types.SimpleNamespace(top_said={'t': 1, 'tree': {}}))
        self.assertEqual((buffer.selection, buffer._lastCaretMoveWasFocus), ('the focus', True))


class ADocumentBuiltAnew(unittest.TestCase):
    def test_saying_the_top_again_leaves_what_nvda_remembers_and_the_document_on_the_tree_asked_for(self):
        """What the page's other words left is newer than the top line."""
        state = types.SimpleNamespace(**{**dict.fromkeys(REMEMBERED), 'lastReportedLanguage': 'de'})
        def press(b, key): state.lastReportedLanguage = 'fr'
        predictor, done = Speaking(), []
        predictor.driver = types.SimpleNamespace(SPY=types.SimpleNamespace(sequences=[]), _flush=lambda: None, press=press)
        predictor.read_from, predictor.doc = done.append, types.SimpleNamespace(b=types.SimpleNamespace(selection=None, _lastCaretMoveWasFocus=False), refresh=lambda: done.append('read'))
        with mock.patch.dict(sys.modules, {'speech.speech': types.SimpleNamespace(_speechState=state)}):
            predictor.say_the_top_again(types.SimpleNamespace(top_said={'t': 1, 'tree': 'the keys'}), 'asked for')
        self.assertEqual((state.lastReportedLanguage, done), ('de', ['the keys', 'read', 'asked for', 'read']))


class TheKeysWords(unittest.TestCase):
    def press(self, control_home_of_nvda):
        """`note_caret_to_top` on a stand-in, whose Control+Home is `control_home_of_nvda`: (the page, the trees read, the records, what NVDA has been heard to say)."""
        page, read, records, said = types.SimpleNamespace(last={'t': 100, 'ms': 5}, trees=[], caret_top=None, remembered=None, uid=1, url=URL), [], [], ['said before']
        predictor = Tabs()
        predictor.document_for, predictor.read_from, predictor.emit = lambda page, snap: None, read.append, records.append
        predictor.doc = types.SimpleNamespace(b=types.SimpleNamespace(passThrough=False, selection=None, _lastCaretMoveWasFocus=False), refresh=lambda: None)
        predictor.driver = types.SimpleNamespace(SPY=types.SimpleNamespace(sequences=said), _flush=lambda: None, press=lambda b, key: control_home_of_nvda(said))
        for real in (Speaking.press_control_home, Speaking.unrecorded): setattr(predictor, real.__name__, types.MethodType(real, predictor))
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
        self.assertEqual((page.caret_top['t'], read[-1], said, [(r['t'], r['where'], r['message']) for r in records]), (180, page.last, ['said before'], [(180, 'top-said', 'ValueError: made tree')]))


if __name__ == '__main__': unittest.main()
