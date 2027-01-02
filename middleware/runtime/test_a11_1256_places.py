"""A11-1256: a scroll of the walk of a live page that only moved things sends the sweeper nothing, so that NVDA's buffer is not made again for the same words; and the walk holds the last tree read apart from the
one the sweeper was sent. No browser and no NVDA: the trees are made here, and by the converter from a made page."""
import collections, pathlib, sys, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lists_as_scrolled import applied, changes
from predictor.asked import Asked, AskedLists
from predictor.read_again import BROUGHT_BY_THE_SCROLL
from test_a11_1196_converted_again import Element, Made
from test_incremental import Browser
import incremental


def node(ix, uid, name='', children=(), **more):
    return {'ix': ix, 'uid': uid, 'backendId': ix + 1, 'name': name, 'role': 'button', 'childrenIx': list(children), 'state': {}, **more}


def box(top): return {'left': 0, 'top': top, 'width': 80, 'height': 20}


def tree(*below, scrolled=0, url='https://made.example/'):
    root = {**node(0, 'root', children=range(1, len(below) + 1)), 'role': 'rootWebArea', 'docUrl': url, 'docLoaded': True}
    return {'nodes': [root, *below], 'focusIx': 0, 'sel': None, 'url': url, 't': 10, 'viewport': {'pageY': scrolled, 'clientHeight': 600}}


class APageAtTwoPlaces(unittest.TestCase):
    def test_a_stop_a_box_cuts_off_at_one_place_and_not_the_other_is_no_change(self):
        """The real converter, so that a field it comes to write that only a scroll moves fails this too."""
        inside = Element('button', 'button', 'In the drawer', box=(0, 120, 80, 20), properties={'focusable': True})
        drawer = Element('div', 'genericContainer', box=(0, 100, 200, 100), style={'overflow-x': 'hidden', 'overflow-y': 'hidden'})
        made = Made(drawer.add(inside))
        reader = incremental.Reader()
        def read(): return reader.full(Browser(made.raw()).call_many, 'a change')
        shown = read()
        inside.box, made.scroll = [0, 250, 80, 20], 100
        cut_off = read()
        moved = [next(n for n in t['nodes'] if n.get('backendId') == inside.backend) for t in (shown, cut_off)]
        self.assertEqual(['clippedBy' in n for n in moved], [False, True])
        self.assertIsNone(changes(shown, cut_off))
        self.assertIsNone(changes(cut_off, shown))


class WhatAScrollMoves(unittest.TestCase):
    def test_each_field_alone_is_no_change(self):
        before = tree(node(1, 'a', location=box(0), unclippedLocation=box(0), clippedBy=7, clippedShut=False))
        for field, value in (('unclippedLocation', box(9)), ('clippedBy', 8), ('clippedShut', True)):
            with self.subTest(field): self.assertIsNone(changes(before, tree({**before['nodes'][1], field: value})))

    def test_a_name_a_state_or_a_new_node_beside_them_is_a_change(self):
        before = tree(node(1, 'a', unclippedLocation=box(0)))
        for label, after in (('name', tree(node(1, 'a', 'Next', unclippedLocation=box(9)))), ('state', tree(node(1, 'a', unclippedLocation=box(9), state={'disabled': True}))),
                             ('node', tree(node(1, 'a', unclippedLocation=box(9)), node(2, 'b')))):
            with self.subTest(label): self.assertIsNotNone(changes(before, after))

    def test_another_address_of_the_document_is_a_change(self):
        """A link is "same page" or not by the address of the document as the sweeper's tree has it (predictor/nvda.py `dump`): the root node holds it (`docUrl`), so a move of the address alone is sent."""
        self.assertIsNotNone(changes(tree(), tree(url='https://made.example/#part')))


class Walked(AskedLists):
    """A walk of a page, as it is once it has begun; `sent` is what the sweeper was told."""
    def __init__(self, start):
        self.stats = collections.Counter(); self.sent = []
        self.sweeper = mock.Mock(answer=lambda number, reply: self.sent.append(reply))
        self.ask_page, self.say_at_work, self.seen_now = mock.Mock(), mock.Mock(), lambda: 0
        self.page = mock.Mock(uid=1, url=start['url'], root_uid='root')
        self.page.asked = self.walk = Asked(self.page, 'call', 0, 0)
        self.walk.tree = self.walk.held = self.walk.start = start
        self.walk.began, self.walk.url, self.walk.requests = 1, start['url'], ['asked']

    def scrolled(self, snap):
        self.walk.question, self.walk.after = {'n': 1}, 0
        self.take_walk_tree(self.page, snap)
        return self.sent[-1]['tree']


class TheTwoTreesOfAWalk(unittest.TestCase):
    def test_a_tree_that_only_moved_is_not_sent_and_the_next_change_brings_the_places_too(self):
        start = tree(node(1, 'a', location=box(0), unclippedLocation=box(0)), node(2, 'b'))
        walked = Walked(start)
        moved = tree(node(1, 'a', location=box(9), unclippedLocation=box(9)), node(2, 'b'))
        self.assertIsNone(walked.scrolled(moved))
        self.assertIs(walked.walk.tree, moved)
        named = tree(node(1, 'a', location=box(9), unclippedLocation=box(9)), node(2, 'b', 'Next'))
        changed = walked.scrolled(named)
        self.assertEqual(applied(start, changed)['nodes'], named['nodes'])
        self.assertIs(walked.walk.held, named)

    def test_a_listener_is_judged_by_the_window_of_the_tree_read_just_before_and_not_of_the_one_last_sent(self):
        """The link is below the window of the tree sent and in the window of the one read after it: the listener it then gains was not brought by a scroll."""
        link = node(1, 'a', location=box(900), defaultActionVerb='')
        walked = Walked(tree(link))
        self.assertIsNone(walked.scrolled(tree(link, scrolled=500)))
        walked.scrolled(tree({**link, 'defaultActionVerb': 'click'}, scrolled=500))
        self.assertNotIn(BROUGHT_BY_THE_SCROLL, walked.walk.tree['nodes'][1])

    def test_a_second_walk_begins_from_the_first_tree_in_both(self):
        walked = Walked(tree(node(1, 'a')))
        walked.scrolled(tree(node(1, 'a'), node(2, 'added')))
        walked.walk_asks(walked.walk, {'ask': 'scroll', 'uids': ['a'], 'fresh': True})
        self.assertIs(walked.walk.tree, walked.walk.start)
        self.assertIs(walked.walk.held, walked.walk.start)


if __name__ == '__main__': unittest.main()
