"""A11-902 step 2: an inline link round blocks is on the screen where what it holds is (18116), and a fixed box moved above the scrolled window is off it (18511). The page and its snapshot (fixtures/a11-902, taken in
Chromium 160.0.8195.19, scrolled to y=1000 in a window 720 high) hold each case beside the one that must stay as it was."""
import gzip, json, os, unittest

import axtree, page_raw, page_dom
from predictor import off_screen

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-902', 'off-screen.snap.json.gz')


def recorded():
    with gzip.open(SNAPSHOT, 'rt') as f: return json.load(f)


def named(tree, name): return next(n for n in tree['nodes'] if n.get('name') == name and n['state'].get('focusable'))


def is_off(tree, name): return bool(named(tree, name)['state'].get('offscreen'))


class OffScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = axtree.Converter().convert(recorded())

    def test_an_inline_link_round_a_block_of_floats_is_on_the_screen_where_they_are(self):
        self.assertFalse(is_off(self.tree, 'Harbour at dawn'))

    def test_such_a_link_below_the_window_is_off_it_and_is_not_a_point(self):
        self.assertTrue(is_off(self.tree, 'Lighthouse'))
        self.assertFalse(off_screen.is_point(named(self.tree, 'Lighthouse')))

    def test_an_empty_button_of_no_size_at_the_left_edge_is_a_point_and_on_screen(self):
        """It stands at x=0: Chromium gives it a side there (`ax_tree.cc:1080-1083`), and a box of one side is not off screen (A11-1048). One inside the window is (`test_a11_1048_off_screen.py`)."""
        self.assertFalse(is_off(self.tree, 'Empty'))
        self.assertTrue(off_screen.is_point(named(self.tree, 'Empty')))

    def test_an_inline_link_whose_box_clips_what_it_holds_is_not_judged_by_what_is_clipped(self):
        """Of the box this rule judges it by: `shown_by_children` (A11-865), which runs after, reads the tree's children and is left as it is."""
        dom = page_dom.Dom(recorded()['dom']); link = named(self.tree, 'Shut away')['backendId']
        self.assertEqual(dom.screen_box(link, True)[2:], [0, 0])

    def test_a_picture_in_a_link_of_no_size_does_not_put_a_moved_header_back_on_the_screen(self):
        self.assertTrue(is_off(self.tree, 'Moved picture'))

    def test_a_fixed_box_moved_above_the_scrolled_window_is_off_the_screen(self):
        self.assertTrue(is_off(self.tree, 'Moved away'))

    def test_a_fixed_box_that_is_shown_is_on_the_screen(self):
        self.assertFalse(is_off(self.tree, 'Shown'))

    def test_a_fixed_box_left_of_the_window_is_off_the_screen_as_before(self):
        self.assertTrue(is_off(self.tree, 'Left of the window'))

    def test_an_ordinary_link_above_the_scrolled_window_is_not_said_off_the_screen(self):
        self.assertFalse(is_off(self.tree, 'Above the scroll'))

    def test_a_fixed_box_that_a_transformed_one_holds_scrolls_with_it_and_is_judged_as_any_box(self):
        self.assertFalse(is_off(self.tree, 'Placed by a transform'))

    def test_a_fixed_box_that_another_style_holds_scrolls_with_it_too(self):
        for name in ('Held by a filter', 'Held by containment', 'Held by will-change', 'Held by a translation'):
            with self.subTest(name): self.assertFalse(is_off(self.tree, name))

    def test_a_link_round_a_float_in_a_shut_drawer_is_clipped_shut(self):
        self.assertEqual((named(self.tree, 'In the drawer').get('clippedShut'), off_screen.out_of_view(named(self.tree, 'In the drawer'))), (True, True))

    def test_an_svg_of_no_size_is_not_judged_by_what_it_clips_away(self):
        self.assertFalse(is_off(self.tree, 'Sprite'))      # at x=0, as the empty button: Chromium's own tree has it `showing` (A11-1048)
        self.assertTrue(off_screen.is_point(named(self.tree, 'Sprite')))

    def test_a_fixed_box_in_a_frame_is_not_judged_by_the_pages_scroll(self):
        self.assertFalse(is_off(self.tree, 'Framed'))


class BroughtUpToDate(unittest.TestCase):
    def test_a_list_patched_after_a_scroll_says_what_the_whole_read_says(self):
        """The incremental read's own rule (`Converter.scroll`): the snapshot is the same, the window has moved."""
        raw = recorded(); dom = page_dom.Dom(raw['dom']); at_the_top = dict(raw['viewport'], pageY=0)
        converter = axtree.Converter()
        before = converter.convert(dict(raw, _dom=dom, viewport=at_the_top), retain=True)
        self.assertEqual([is_off(before, name) for name in ('Lighthouse', 'Harbour at dawn', 'Moved away')], [True, True, True])
        patched = converter.patch({n['nodeId']: n for n in raw['ax']} | page_raw.prefix_frames(raw['frames'])[0], set(), set(), dom, raw['page'], raw['viewport'])
        whole = axtree.Converter().convert(raw)
        self.assertEqual([(n.get('name'), n['state'].get('offscreen')) for n in patched['nodes']], [(n.get('name'), n['state'].get('offscreen')) for n in whole['nodes']])


if __name__ == '__main__': unittest.main()
