"""A11-1127: the parts of the walk of a live page (lists_as_scrolled.py, predictor/asked.py) that need no browser and no NVDA: what is sent of a changed tree, the number a node keeps through a walk, and a scroll
answered from a recording whose walk asked for another node."""
import collections, pathlib, re, sys, threading, time, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lists_as_scrolled import LiveSession, applied, changes
from predictor.asked import Asked, AskedLists, dom_node_of
from cdp import Cdp


def node(ix, uid, name='', children=(), **more):
    return {'ix': ix, 'uid': uid, 'name': name, 'role': 'button', 'childrenIx': list(children), 'state': {}, **more}


def tree(*nodes, focus=0): return {'nodes': list(nodes), 'focusIx': focus, 'sel': None, 'url': 'u', 't': 1}


class WhatIsSentOfATree(unittest.TestCase):
    def test_a_move_or_offscreen_alone_is_no_change(self):
        before = tree(node(0, 'a', location=[0, 0, 1, 1], state={'offscreen': True}))
        self.assertIsNone(changes(before, tree(node(0, 'a', location=[0, 9, 1, 1]))))

    def test_the_tree_is_made_again_from_what_changed_where_it_grew_and_where_it_shrank(self):
        before = tree(node(0, 'a', children=[1]), node(1, 'b', 'Next'))
        for after in (tree(node(0, 'a', children=[1, 2]), node(1, 'b', 'Next'), node(2, 'c', 'Back')), tree(node(0, 'a'))):
            self.assertEqual(applied(before, changes(before, after))['nodes'], after['nodes'])

    def test_only_the_changed_nodes_are_sent(self):
        before = tree(node(0, 'a', children=[1]), node(1, 'b', 'Next'))
        self.assertEqual([place for place, _ in changes(before, tree(node(0, 'a', children=[1]), node(1, 'b', 'Next', state={'disabled': True})))['nodes']], [1])


class TheNumberOfANode(unittest.TestCase):
    def test_a_node_keeps_its_number_when_a_read_numbers_the_tree_afresh(self):
        session = LiveSession(tree(node(0, 'a', children=[1]), node(1, 'b')), ask=None)
        first, _ = session.dump()
        session.snap = tree(node(0, 'a', children=[1, 2]), node(1, 'new'), node(2, 'b'), focus=2)
        nodes, focus = session.dump()
        self.assertEqual([(n['uid'], n['ix']) for n in nodes], [('a', 0), ('new', 2), ('b', 1)])
        self.assertEqual((nodes[0]['childrenIx'], focus), ([2, 1], 1))


class AScrollFromARecording(AskedLists):
    def __init__(self):
        self.stats = collections.Counter(); self.answers = []
        self.sweeper = mock.Mock(answer=lambda number, reply: self.answers.append(reply))


class TheSecondWalk(unittest.TestCase):
    def test_what_changed_is_told_against_the_tree_it_began_from_and_not_where_the_first_walk_ended(self):
        replayed = AScrollFromARecording()
        replayed.ask_page = mock.Mock()
        replayed.sweeper.answer = lambda number, reply: replayed.answers.append(reply)
        page = mock.Mock(uid=1, url='u', root_uid='a')
        page.asked = walk = Asked(page, 'call', 0, 0)
        walk.start = tree(node(0, 'a', children=[1]), node(1, 'b'))
        walk.tree = tree(node(0, 'a', children=[1, 2]), node(1, 'b'), node(2, 'added'))
        replayed.walk_asks(walk, {'ask': 'scroll', 'uids': ['b'], 'fresh': True})
        self.assertIs(walk.tree, walk.start)


class TheRestBetweenReads(unittest.TestCase):
    def rested(self, wanted):
        cdp = Cdp.__new__(Cdp); cdp.begun = {}; cdp.wake = threading.Condition(); cdp.stopped = False; cdp.wanted = {'s': wanted}
        began = time.monotonic(); cdp._rest('s', 0.3)
        return time.monotonic() - began

    def test_the_read_a_walk_waits_for_is_not_rested_before(self):
        self.assertLess(self.rested({'mutation', 'asked-scrolled'}), 0.2)

    def test_a_page_that_only_changed_is_rested(self):
        self.assertGreaterEqual(self.rested({'mutation'}), 0.3)


class APageThatNeverRests(unittest.TestCase):
    def sent_by_a_tree(self, waited):
        """What is queued and sent when a tree comes, `waited` seconds after the call, with no idle moment since."""
        did = []
        lists = AskedLists()
        lists.calls, lists.queue_walk, lists.run_sweep = {}, lambda walk: did.append('queued'), lambda: did.append('sent')
        lists.seen_now, lists.tell_at_work = time.time, lambda number, word: None
        page = mock.Mock(last={}, state={'snap': {}}, asked=None)
        page.asked = Asked(page, 'call', 0, time.time() - waited)
        lists.pages = {1: page}
        lists.take_walk_tree(page, {})
        return did

    def test_a_call_that_has_waited_its_limit_is_walked_as_a_tree_comes(self):
        self.assertEqual(self.sent_by_a_tree(waited=11), ['queued', 'sent'])

    def test_a_call_that_has_not_waits_for_the_page_to_be_quiet(self):
        self.assertEqual(self.sent_by_a_tree(waited=1), [])


class TheNamesInThePage(unittest.TestCase):
    def test_no_name_the_call_and_the_runtime_leave_in_the_page_is_one_of_the_page_scripts(self):
        """Both run in the page's own world: a name of one that the other has takes its place (`__aeHear` is how the runtime asks whether a frame is heard)."""
        here = pathlib.Path(__file__).resolve().parent
        def names(path): return set(re.findall(r'__ae\w+', path.read_text(encoding='utf-8')))
        ours = names(here / 'asked_page.py') | names(here.parent.parent / 'foresay-playwright' / 'src' / 'lists-as-nvda.ts')
        self.assertTrue(ours)
        self.assertEqual(ours & names(here / 'page_script.py'), set())


class TheScrollAnswered(unittest.TestCase):
    def test_a_walk_that_asks_for_another_node_than_the_recorded_one_is_told_nothing_changed_and_counted(self):
        replayed = AScrollFromARecording()
        page = mock.Mock(uid=1, url='u', root_uid='a')
        page.asked = walk = Asked(page, 'call', 0, 0)
        walk.question = {'n': 1, 'uid': 'b', 'fresh': False}
        replayed.walk_scrolled(page, {'id': 'call', 'n': 1, 'uid': 'other', 'moved': True, 't': 5})
        self.assertEqual((replayed.answers, replayed.stats['askedElsewhere']), ([{'tree': None}], 1))

    def test_a_node_with_no_dom_node_of_its_own_is_scrolled_to_by_the_one_above(self):
        made = tree(node(0, 'a', children=[1], backendId=7), node(1, 'text'))
        self.assertEqual(dom_node_of(made, 'text'), 7)
        self.assertIsNone(dom_node_of(made, 'gone'))


if __name__ == '__main__': unittest.main()
