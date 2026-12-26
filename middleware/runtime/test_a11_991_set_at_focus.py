"""A11-991: a page that loads more as the focus scrolls it holds a larger set by the time the tree is read than it did when NVDA spoke. The page counts the elements of the focused element's kind at the focus
(page_script.py `LISTENER`, `ofKind`), and the move is told with the set as it was then (predictor/as_at_focus.py `set_as_at_focus`).

The recording is of sample-suite/tests/misses/a11-991-set-at-focus.spec.ts: a made-up feed of three `<article tabindex="0">`, whose third scrolls the page as it takes the focus, with three more arriving 150 ms later.
The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import unittest

from predictor import as_at_focus
from test_node_loss import node
from test_replay import HAVE, replay

RECORDING = 'misses/a11-991-set-at-focus'


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    def test_the_card_that_brought_the_batch_is_told_with_the_set_as_it_was_and_the_next_with_the_new_one(self):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']
        self.assertEqual([stop.split(', ')[-2] for stop in stops], ['1 of 3', '2 of 3', '3 of 3', '4 of 6'])


def feed(t, items, size, ms=10, holder_size=None):
    """A list of `items` list items that says it holds `holder_size` (`items` unless given), each at its position in a set of `size`."""
    holder = dict(node(1, 'list'), childrenIx=list(range(2, 2 + items)), setSize=holder_size or items, htmlTag='ul')
    held = [dict(node(2 + i, 'listItem', backendId=2 + i), htmlTag='li', posInSet=i + 1, setSize=size) for i in range(items)]
    return {'t': t, 'ms': ms, 'focusIx': -1, 'nodes': [dict(node(0, 'rootWebArea'), childrenIx=[1]), holder, *held]}


def told(trees, snap, of_kind=3, tag='li'):
    """`(position, size, the list's size)` the third item is told with, for a focus at time 100 that counted `of_kind` elements."""
    event = {'t': 100, 'tag': tag, **({} if of_kind is None else {'ofKind': of_kind})}
    out, item = as_at_focus.set_as_at_focus(trees, snap, snap['nodes'][4], event)
    return item['posInSet'], item['setSize'], out['nodes'][1]['setSize']


class SetAsAtFocus(unittest.TestCase):
    def test_a_set_that_grew_after_the_focus_is_told_as_it_was_and_so_is_its_list(self):
        self.assertEqual(told([feed(50, 3, 3)], feed(200, 6, 6)), (3, 3, 3))

    def test_the_trees_given_are_left_as_they_are(self):
        snap = feed(200, 6, 6)
        told([feed(50, 3, 3)], snap)
        self.assertEqual((snap['nodes'][1]['setSize'], snap['nodes'][4]['setSize']), (6, 6))

    def test_a_set_that_grew_before_the_page_counted_it_is_told_as_it_is_now(self):
        self.assertEqual(told([feed(50, 3, 3)], feed(200, 6, 6), of_kind=6), (3, 6, 6))

    def test_a_size_the_page_said_for_the_same_elements_is_told_as_it_is_now(self):
        self.assertEqual(told([feed(50, 3, 3)], feed(200, 3, 40, holder_size=40)), (3, 40, 40))

    def test_a_set_that_grew_at_the_focus_as_another_shut_is_not_restored_for_one_item_that_came_after(self):
        # the page counts 3 at the focus (its set of 6, less another list it hid), and one item of another list arrives: that does not account for the 3 the set grew by
        self.assertEqual(told([feed(50, 3, 3)], feed(200, 7, 6), of_kind=6), (3, 6, 7))
        self.assertEqual(told([feed(50, 3, 3)], feed(200, 4, 6, holder_size=6)), (3, 6, 6))

    def test_a_recording_without_the_count_is_told_as_before(self):
        self.assertEqual(told([feed(50, 3, 3)], feed(200, 6, 6), of_kind=None), (3, 6, 6))

    def test_a_tree_still_being_read_at_the_focus_is_not_the_one_before_it(self):
        self.assertEqual(told([feed(50, 3, 3), feed(95, 6, 6, ms=20)], feed(200, 6, 6)), (3, 3, 3))

    def test_with_no_tree_read_before_the_focus_nothing_changes(self):
        self.assertEqual(told([], feed(200, 6, 6)), (3, 6, 6))


if __name__ == '__main__': unittest.main()
