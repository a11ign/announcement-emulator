"""A11-971: a change that only follows a scroll is no late load. The corpus walk scrolls to where the box's walk started once the lists are read, and a page whose header drops its menu as it is scrolled (18631,
18689) was then swept again as `late`, without the menu. What a page draws late by itself is still swept (A11-609, A11-713), also where it was scrolled through before its load went quiet. The trees are the tests' own."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor.predictor import Predictor
from test_empty_load_sweep import root, snapshot
from test_node_loss import StandInNvda, node

QUIET = 2e12      # a clock past every tree's quiet


def page(t, depth, *headings, **over):
    """The page scrolled `depth` pixels down, with these headings."""
    nodes = [root(list(range(1, len(headings) + 1))), *(node(i, 'heading', name) for i, name in enumerate(headings, 1))]
    return dict(snapshot(nodes, t), viewport={'pageX': 0, 'pageY': depth, 'clientWidth': 1000, 'clientHeight': 800}, **over)


class APageScrolledAfterItsLoad(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)
        self.t = 0

    def show(self, depth, *headings, quiet=True, **over):
        self.t += 1000
        self.predictor.on_snapshot(page(self.t, depth, *headings, **over))
        if quiet: self.predictor.settle_states(QUIET)

    def swept(self):
        self.predictor.finish()
        return [(bool(r.get('late')), r['lists']['headings']) for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def test_a_header_that_drops_its_menu_as_the_page_is_scrolled_opens_no_late_sweep(self):
        self.show(0, 'Menu', 'News')
        self.show(900, 'News')
        self.assertEqual(self.swept(), [(False, ['Menu', 'News'])])

    def test_the_first_key_on_the_scrolled_page_opens_none_either(self):
        self.show(0, 'Menu', 'News')
        self.show(900, 'News')
        self.show(900, 'News', why=['keydown'], quiet=False)
        self.assertEqual(self.swept(), [(False, ['Menu', 'News'])])

    def test_a_page_back_at_the_top_whose_menu_is_not_back_yet_is_not_swept_again(self):
        """18631: the walk's first Tab finds the page at its top, and the header not yet drawn again."""
        self.show(0, 'Menu', 'News')
        self.show(900, 'News', quiet=False)
        self.show(0, 'News', quiet=False)
        self.show(0, 'News', why=['keydown'], quiet=False)
        self.assertEqual(self.swept(), [(False, ['Menu', 'News'])])

    def test_what_is_drawn_late_on_a_page_whose_menu_never_comes_back_is_swept(self):
        self.show(0, 'Menu', 'News')
        self.show(900, 'News')
        self.show(0, 'News')
        self.show(0, 'News', 'Feedback')
        self.assertEqual(self.swept()[-1], (True, ['News', 'Feedback']))

    def test_once_the_menu_is_back_what_the_page_drew_late_is_swept(self):
        self.show(0, 'Menu', 'News')
        self.show(900, 'News')
        self.show(0, 'News')
        self.show(0, 'Menu', 'News', 'Feedback')
        self.assertEqual(self.swept()[-1], (True, ['Menu', 'News', 'Feedback']))

    def test_a_scroll_before_the_load_is_quiet_does_not_take_the_menu_out_of_it(self):
        """18689: reads so slow that the walk scrolls before the load has gone quiet."""
        self.show(0, 'Menu', 'News', quiet=False)
        self.show(900, 'News')
        self.assertEqual(self.swept(), [(False, ['Menu', 'News'])])

    def test_what_a_scroll_before_the_load_is_quiet_only_adds_is_in_it(self):
        self.show(0, 'News', quiet=False)
        self.show(900, 'News', 'More')
        self.assertEqual(self.swept(), [(False, ['News', 'More'])])

    def test_what_the_page_draws_late_by_itself_is_swept_again(self):
        self.show(0, 'News')
        self.show(0, 'News', 'Feedback')
        self.assertEqual(self.swept(), [(False, ['News']), (True, ['News', 'Feedback'])])

    def test_it_is_where_the_page_was_scrolled_through_before_its_load_went_quiet(self):
        for depth in (0, 600, 1200): self.show(depth, 'News', quiet=False)
        self.show(0, 'News')
        self.show(0, 'News', 'Feedback')
        self.assertEqual(self.swept(), [(False, ['News']), (True, ['News', 'Feedback'])])

    def test_a_late_sweep_still_open_as_the_page_is_scrolled_keeps_the_page_from_before(self):
        self.show(0, 'News')
        self.show(0, 'Menu', 'News', quiet=False)
        self.show(900, 'News')
        self.assertEqual(self.swept()[-1], (True, ['Menu', 'News']))

    def test_a_scroll_and_a_key_lose_nothing_that_loaded_late_before_them(self):
        self.show(0, 'News')
        self.show(0, 'News', 'A', quiet=False)
        self.show(0, 'News', 'A', 'B', quiet=False)
        self.show(900, 'News', quiet=False)
        self.show(900, 'News', why=['keydown'], quiet=False)
        self.assertEqual(self.swept()[-1], (True, ['News', 'A', 'B']))

    def test_at_the_first_key_a_page_whose_late_sweeps_are_used_up_is_swept_as_it_was_before_the_scroll(self):
        for slide in ('One', 'Two', 'Three', 'Four', 'One', 'Two'): self.show(0, slide)
        self.show(900, 'Scrolled')
        self.show(900, 'Scrolled', why=['keydown'], quiet=False)
        self.assertEqual(self.swept()[-1], (True, ['Two']))


if __name__ == '__main__': unittest.main()
