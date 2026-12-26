"""A11-1008: the name the browser gave at the focus (`axName`) stands for the tree's, where the tree may show the element without the focus. A counter that counts up as it scrolls into view has set its number back by
the time of the tree that answers the move.

No NVDA: the rules run with nothing built."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from media_notice import NOTICE
from predictor import names
from test_focus_trees import Moving
from test_lost_events import focused, page_tree
from test_node_loss import node
from test_round3_tab_stops import button, tree_of

MOVED = 10


def asked(name='10 TH', backend=2): return {'t': MOVED, 'axName': name, 'backendNodeId': backend}


def told(name='0 TH', t=20, focus_ix=1, event=asked(), typed=False, **extra):
    """What `named_on_focus` answers for the second button, named `name`, in a tree whose read began at `t` with the focus on `focus_ix`."""
    snap = tree_of(button(1, 'Other'), button(2, name, **extra), focus_ix=focus_ix, t=t)
    return names.named_on_focus(snap, snap['nodes'][2], event, typed=typed)


class ANodeTheTreeNamed(unittest.TestCase):
    def test_a_later_tree_with_the_focus_elsewhere_gives_way_to_the_name_at_the_focus(self):
        self.assertEqual(told(), '10 TH')

    def test_so_does_a_tree_whose_read_began_before_the_move_though_it_has_the_focus_on_the_element(self):
        self.assertEqual(told(t=MOVED - 1, focus_ix=2), '10 TH')

    def test_a_tree_read_after_the_move_with_the_focus_on_the_element_keeps_its_name(self):
        self.assertIsNone(told(focus_ix=2))
        self.assertIsNone(told(t=MOVED, focus_ix=2))

    def test_an_event_of_another_dom_node_or_of_none_renames_nothing(self):
        self.assertIsNone(told(event=asked(backend=1)))
        self.assertIsNone(told(event={'t': MOVED, 'axName': '10 TH'}))

    def test_a_blank_or_missing_name_at_the_focus_leaves_the_trees(self):
        for event in (asked(''), asked('  '), asked(None), {'t': MOVED, 'backendNodeId': 2}):
            self.assertIsNone(told(event=event), event)

    def test_a_name_with_the_notice_of_a_failed_video_stays(self):
        self.assertIsNone(told(f'{NOTICE} Research', event=asked('Research')))

    def test_the_offer_to_describe_an_image_stays(self):
        self.assertIsNone(told('To get missing image descriptions, open the context menu.', event=asked('North'), unnamedImage=True))

    def test_names_that_differ_in_white_space_alone_are_one_name(self):
        self.assertIsNone(told('10\n TH ', event=asked('10 TH')))


class TheMoveThatIsTold(Moving):
    def test_it_is_told_with_the_name_at_the_focus(self):
        self.see(1, ('0 TH', 7), ('Next', 8))
        self.hear(focused(5, '10 TH', 7))
        self.see(10, ('0 TH', 7), ('Next', 8))
        self.assertEqual([name for _, name, _ in self.told()[0]], ['10 TH'])

    def test_a_field_the_test_typed_into_is_told_with_the_trees_name(self):
        self.predictor.on_key = lambda page, event: None      # the echo needs NVDA
        self.see(1, ('Search', 7), ('Next', 8))
        self.hear(focused(5, 'Searching', 7), {'e': 'keydown', 't': 6, 'key': 'a', 'url': 'http://x/', 'pageUrl': 'http://x/', 'at': {'editable': True}})
        self.see(10, ('Search', 7), ('Next', 8))
        self.assertEqual([name for _, name, _ in self.told()[0]], ['Search'])

    def later(self, first_name, t, name):
        """The focused button's name in the newest tree, after a move at 5 to a button the tree named `first_name` and the browser named `10 TH`, then a tree read at `t` with the focus on it and `name`."""
        self.see(1, (first_name, 7))
        self.hear(focused(5, '10 TH', 7))
        self.see(10, (first_name, 7))
        self.see(t, (name, 7), focusIx=7)
        page = next(iter(self.predictor.pages.values()))
        return next(n['name'] for n in page.last['nodes'] if n['ix'] == 7)

    def test_a_tree_whose_read_began_before_the_move_does_not_bring_the_old_name_back(self):
        self.assertEqual(self.later('0 TH', 4, '0 TH'), '10 TH')

    def test_a_tree_read_after_the_move_has_what_the_page_made_of_it(self):
        self.assertEqual(self.later('0 TH', 12, '11 TH'), '11 TH')

    def test_so_does_one_that_lost_the_name_the_tree_of_the_move_had(self):
        self.assertEqual(self.later('0 TH', 12, ''), '')

    def test_a_node_the_tree_of_the_move_had_no_name_for_keeps_it_in_later_trees(self):
        self.assertEqual(self.later('', 12, ''), '10 TH')

    def test_so_is_the_tree_a_silent_tab_is_told_from(self):
        self.see(1, ('0 TH', 7), focusIx=7)
        page = next(iter(self.predictor.pages.values()))
        page.focus_uid, page.focus_name, page.focus_stale_before, page.silent_tab = 7, '10 TH', 5, {'tree': page.last, 't': 100}
        self.moves.clear()
        self.predictor.speak = lambda cause, t, page, node, action, **_: self.moves.append((t, node['name'], None))
        self.predictor.tell_silent_tab(page)
        self.assertEqual([name for _, name, _ in self.moves], ['10 TH'])

    def test_so_is_the_element_that_keeps_nvdas_focus_where_the_browsers_goes_to_one_it_does_not_take(self):
        self.see(1, ('0 TH', 7), focusIx=7)
        page = next(iter(self.predictor.pages.values()))
        page.focus_uid, page.focus_name, page.focus_stale_before, page.tab_at = 7, '10 TH', 5, 100
        self.moves.clear()
        self.predictor.speak = lambda cause, t, page, node, action, **_: self.moves.append((t, node['name'], None))
        self.predictor.document_for, self.predictor.muted, self.predictor.read_from = (lambda *_: None for _ in range(3))
        self.predictor.tell_focus_not_taken(page, 100)
        self.assertEqual([name for _, name, _ in self.moves], ['10 TH'])


if __name__ == '__main__':
    unittest.main()
