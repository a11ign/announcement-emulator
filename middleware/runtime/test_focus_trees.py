"""A11-597: a focus move whose element the newest tree of its page does not hold was not told. An element that takes the focus and goes (a cookie button on the click that removes its banner, a menu item as its menu closes)
is in the tree that was in force then, and the move is told from it. One the browser leaves out of its accessibility tree is reported with its reasons and not guessed at.

No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`, and what it would have said is told by a stand-in that names the element the focus moved to."""
import os, sys, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import page_events
from test_lost_events import Predicting, focus, focused, page_tree
from test_node_loss import node


class Moving(Predicting):
    def setUp(self):
        super().setUp()
        self.moves = []      # (time of the move, name of the element, time of the earlier tree it was told from, or None)
        self.predictor.speak = self.say

    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        """What `Predictor.speak` does for a move that is told: the stand-in notes it and returns a record, as the real one does (a move that says nothing returns None, and is `lost` as `silent`)."""
        if cause != 'focus': return None
        self.moves.append((t, node['name'], tree_at))
        return {'kind': 'speech', 'cause': cause, 't': t}

    def see(self, t, *holding, url='http://x/', root=0, **extra):
        """A tree read at `t` that holds buttons: (name, DOM node). Each has a uid of its own, as two elements of one tree do."""
        snap = page_tree(t, url=url, root=root)
        for name, backend in holding:
            snap['nodes'].append(node(backend, 'button', name, htmlTag='button', backendId=backend))
            snap['nodes'][0]['childrenIx'].append(backend)
        self.predictor.on_snapshot(dict(snap, **extra))

    def told(self):
        stats = self.predictor.finish()
        return self.moves, (stats['focusEvents'], stats['unresolvedFocus'], stats['earlierTreeFocus']), [(r['cause'], r.get('reasons')) for r in self.lost()]


def gone(t, backend, **extra):
    """The focus of a button that was gone when the browser was asked about it."""
    return focus(t, tag='button', names=['Reject'], backendNodeId=backend, axIgnored=['notRendered'], **extra)


class AFocusInsideAClosedShadowRoot(Moving):
    """The page's script is told of the host only (cdp.py); the browser's part of the tree at the move has the focus on a button inside it."""
    def hosted(self, host={}, button={'focused': True, 'focusable': True}):
        snap = page_tree(1)
        snap['nodes'] += [node(20, 'genericContainer', '', backendId=20, childrenIx=[22]), node(22, 'button', 'Accept', htmlTag='button', backendId=22)]
        snap['nodes'][0]['childrenIx'].append(20)
        self.predictor.on_snapshot(snap)
        inside = [{'ix': 0, 'backendId': 20, 'role': 'genericContainer', 'state': host, 'childrenIx': [1]}, {'ix': 1, 'backendId': 22, 'role': 'button', 'name': 'Accept', 'state': button}]
        self.hear(focus(5, tag='x-consent', names=[], backendNodeId=20, axName='', axRole='genericContainer', focusTree={'ancestors': [], 'nodes': inside}))
        self.see(10)
        return [name for _, name, _ in self.told()[0]]

    def test_the_element_inside_is_told_and_not_the_host(self):
        self.assertEqual(self.hosted(), ['Accept'])

    def test_a_host_that_takes_the_focus_itself_is_told(self):
        self.assertEqual(self.hosted(host={'focusable': True}), [''])

    def test_so_is_one_with_no_focused_element_inside(self):
        self.assertEqual(self.hosted(button={'focusable': True}), [''])


class AnElementThatHasGone(Moving):
    def test_a_move_to_an_element_removed_before_the_next_tree_is_told_from_the_tree_in_force_when_it_moved(self):
        self.see(1, ('Reject', 7))
        self.hear(gone(5, 7))
        for t in (10, 20, 30): self.see(t)
        self.assertEqual(self.told(), ([(5, 'Reject', 1)], (1, 0, 1), []))

    def test_so_is_one_the_browser_still_named(self):
        self.see(1, ('Reject', 7))
        self.hear(focused(5, 'Reject', 7))
        self.see(10)
        self.assertEqual(self.told(), ([(5, 'Reject', 1)], (1, 0, 1), []))

    def test_it_is_told_before_the_move_that_came_after_it(self):
        self.see(1, ('Reject', 7), ('Next', 8))
        self.hear(gone(5, 7), focused(8, 'Next', 8))
        self.see(10, ('Next', 8)); self.see(20, ('Next', 8))
        self.assertEqual(self.told()[0], [(5, 'Reject', 1), (8, 'Next', None)])

    def test_an_event_that_comes_after_the_tree_that_no_longer_has_its_element_is_still_told(self):
        """cdp.py holds a focus move while it asks the browser which element it is, and a tree read meanwhile can arrive first."""
        self.see(1, ('Reject', 7))
        self.see(10)
        self.hear(gone(5, 7))
        self.see(20)
        self.assertEqual(self.told(), ([(5, 'Reject', 1)], (1, 0, 1), []))

    def test_a_tree_whose_read_had_not_ended_at_the_move_is_not_the_one_in_force(self):
        self.see(1, ('Reject', 7))
        self.see(4, ms=3)      # began before the move and ended after it, with the button gone
        self.hear(gone(5, 7))
        self.see(10)
        self.assertEqual(self.told()[0], [(5, 'Reject', 1)])

    def test_a_tree_begun_after_the_move_does_not_answer_where_none_was_in_force(self):
        self.see(4, ('Reject', 7), ms=3)
        self.hear(focused(2, 'Reject', 7))
        self.see(10)
        self.assertEqual(self.told(), ([], (1, 1, 0), [('no-node', None)]))

    def test_a_tree_still_being_read_at_the_move_does_not_answer_where_none_was_in_force(self):
        self.see(1, ('Reject', 7), ms=3)      # the document's first: no read had ended when the focus moved
        self.hear(gone(2, 7))
        self.see(10)
        self.assertEqual(self.told(), ([], (1, 1, 0), [('ignored', ['notRendered'])]))

    def test_where_none_was_in_force_no_namesake_in_a_later_tree_is_told_in_its_place(self):
        self.see(4, ('Close', 7), ms=3)
        self.hear(focused(2, 'Close', 7))
        self.see(10, ('Close', 9))
        self.assertEqual(self.told(), ([], (1, 1, 0), [('no-node', None)]))

    def test_the_newest_tree_still_answers_where_it_holds_the_element_and_none_was_in_force(self):
        """A Tab before the page's first read has ended: the element is still there, and no earlier tree is asked."""
        self.see(4, ('Next', 7), ms=3)
        self.hear(focused(2, 'Next', 7))
        self.assertEqual(self.told(), ([(2, 'Next', None)], (1, 0, 0), []))

    def test_a_tree_older_than_the_one_in_force_does_not_answer(self):
        self.see(1, ('Reject', 7))
        self.see(3)
        self.hear(focused(5, 'Reject', 7))
        self.see(10)
        self.assertEqual(self.told(), ([], (1, 1, 0), [('no-node', None)]))

    def test_the_trees_of_another_document_do_not_answer(self):
        self.see(1, ('Reject', 7))
        self.see(3, root=50)
        self.hear(focused(5, 'Reject', 7))
        self.see(10, root=50)
        self.assertEqual(self.told(), ([], (1, 1, 0), [('no-node', None)]))

    def test_the_newest_tree_answers_where_it_holds_the_element(self):
        self.see(1, ('Reject', 7))
        self.hear(focused(5, 'Reject', 7))
        self.see(10, ('Reject', 7))
        self.assertEqual(self.told(), ([(5, 'Reject', None)], (1, 0, 0), []))

    def test_an_earlier_tree_does_not_answer_with_another_element_of_the_same_name(self):
        """The Close of the dialog before is not the Close that took the focus."""
        self.see(1, ('Close', 7))
        self.hear(focused(5, 'Close', 99))
        for t in (10, 20, 30): self.see(t)
        self.assertEqual(self.told(), ([], (1, 1, 0), [('no-node', None)]))

    def test_a_namesake_in_the_newest_tree_is_not_taken_for_the_element_that_has_gone(self):
        self.see(1, ('Close', 7))
        self.hear(focused(5, 'Close', 7))
        self.see(10, ('Close', 9))
        self.assertEqual(self.told(), ([(5, 'Close', 1)], (1, 0, 1), []))

    def test_a_move_is_told_from_an_earlier_tree_when_the_page_has_since_moved_to_another_address(self):
        """A menu that closes and then routes: the event comes late, after the tree without the item, and the next tree is at another address."""
        self.see(1, ('Settings', 7))
        self.see(10)
        self.hear(focused(5, 'Settings', 7, page=1))
        self.see(30, url='http://x/settings')
        self.assertEqual(self.told(), ([(5, 'Settings', 1)], (1, 0, 1), []))

    def test_so_is_one_told_after_the_tree_of_the_new_address(self):
        """cdp.py holds the move while it asks the browser about it, and the tree at the new address can be read in that time."""
        self.see(1, ('Settings', 7))
        self.see(10, url='http://x/settings')
        self.hear(focused(5, 'Settings', 7, page=1))
        self.see(20, url='http://x/settings')
        self.assertEqual(self.told(), ([(5, 'Settings', 1)], (1, 0, 1), []))

    def test_a_move_that_waited_when_its_page_moved_on_is_counted_and_said_to_be_not_found(self):
        """It was looked for in a tree of its page, so it is not one whose page was left before a tree was read."""
        self.see(1)
        self.hear(gone(5, 7, page=1))
        self.see(10)
        self.see(20, url='http://x/next')
        self.assertEqual(self.told(), ([], (1, 1, 0), [('ignored', ['notRendered'])]))

    def test_a_move_counts_once_however_many_trees_it_waited_for(self):
        self.see(1)
        self.hear(focused(5, 'Late', 7))
        self.see(10); self.see(20)
        self.see(30, ('Late', 7))
        self.assertEqual(self.told()[1], (1, 0, 0))


class AnElementTheBrowserHides(Moving):
    def test_it_is_reported_with_the_browsers_reasons_and_no_other_element_is_taken_for_it(self):
        """A `menuitem` has a role of its own: it was taken for whatever element of its tag the tree had."""
        self.see(1, ('Open menu', 8))
        self.hear(dict(gone(5, 7), axIgnored=['ariaHiddenSubtree'], names=['Open menu'], role='menuitem'))
        self.see(10, ('Open menu', 8))
        self.assertEqual(self.told(), ([], (1, 1, 0), [('ignored', ['ariaHiddenSubtree'])]))

    def test_one_that_a_later_tree_holds_the_node_of_is_told(self):
        self.see(1)
        self.hear(gone(5, 7))
        self.see(10, ('Reject', 7))
        self.assertEqual(self.told(), ([(5, 'Reject', None)], (1, 0, 0), []))


class TheTreesAPageKeeps(Moving):
    def trees(self): return [snap['t'] for snap in self.predictor.pages[1].trees]

    def test_no_more_than_the_cap_while_a_move_waits(self):
        self.see(1)
        self.hear(focused(2, 'Never', 7))
        self.predictor.answer = lambda page, e, final: False      # it waits for ever
        for t in range(10, 410, 10): self.see(t)
        self.assertEqual((len(self.trees()), self.trees()[-1]), (page_events.KEPT_TREES, 400))

    def test_those_from_the_one_in_force_at_a_move_that_waits(self):
        self.see(1); self.see(10)
        self.hear(focused(15, 'Late', 7))
        self.see(10_000); self.see(20_000)      # long past what a late event needs
        self.assertEqual(self.trees(), [10, 10_000, 20_000])
        self.see(30_000)      # given up on at its third tree: what is kept is what a late event may need
        self.assertEqual(self.trees(), [20_000, 30_000])

    def test_none_for_a_move_of_an_address_the_page_has_left(self):
        self.see(1)
        self.hear(focused(5, 'Never', 7, page=1))
        for t in range(10_000, 60_000, 10_000): self.see(t, url='http://x/next')
        self.assertEqual(self.trees(), [40_000, 50_000])

    def test_one_that_was_in_force_counts_though_the_cap_has_dropped_it(self):
        """A page that keeps changing and is quick to read is read many times before a late event comes."""
        for t in range(1, 200, 10): self.see(t, ('Reject', 7))
        self.see(201)
        self.hear(gone(5, 7))
        self.see(211)
        self.assertEqual(self.told(), ([(5, 'Reject', 191)], (1, 0, 1), []))

    def test_only_those_a_late_event_may_need_when_none_waits(self):
        for t in (1, 2000, 4000, 5000): self.see(t)
        self.assertEqual(self.trees(), [2000, 4000, 5000])

    def test_only_the_newest_once_the_page_has_been_quiet_too_long_for_a_late_event(self):
        for t in (1, 2, 3): self.see(t)
        self.predictor.settle_events(time.time())
        self.assertEqual(self.trees(), [3])


if __name__ == '__main__': unittest.main()
