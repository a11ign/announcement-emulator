"""A11-1039: a box of one side at the edge of a box that clips it is given the other by Chromium, is then not empty and meets no part of that box (`predictor/off_screen.py` `box_off_screen`; 19090). The page and its
snapshot (fixtures/a11-1039, taken in Chromium 160.0.8195.19, window 1280x720) hold such links beside the ones that stay on screen."""
import gzip, json, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree
from page_dom import Dom, shown_by_children

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-1039', 'cut-off.snap.json.gz')


class BoxesOfOneSide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(SNAPSHOT, 'rt') as f: cls.tree = axtree.Converter().convert(json.load(f))

    def node(self, name):
        found = next(n for n in self.tree['nodes'] if n.get('name') == name and n['state'].get('focusable'))
        box = found['location']
        self.assertEqual([box['width'] > 0, box['height'] > 0].count(True), 1, f'{name} has not one side')
        return found

    def is_off(self, name): return bool(self.node(name)['state'].get('offscreen'))

    def test_one_flush_with_past_or_beside_an_edge_of_its_clipping_box_is_off_the_screen(self):
        for name in ('Flush with the top', 'Past the bottom', 'At the left edge'):
            with self.subTest(name): self.assertEqual(self.is_off(name), True)

    def test_one_of_no_width_at_the_left_edge_of_the_document_is_off_the_screen_as_chromium_says(self):
        self.assertTrue(self.is_off('At the edge of the document'))

    def test_one_in_the_middle_of_it_or_at_the_edge_of_a_box_that_does_not_clip_is_on_the_screen(self):
        for name in ('In the middle', 'Nothing clips it'):
            with self.subTest(name): self.assertEqual(self.is_off(name), False)

    def test_one_in_the_middle_of_a_box_lower_on_the_page_than_it_is_tall_is_off_the_screen_as_chromium_compares_it(self):
        self.assertTrue(self.is_off('In the middle, down the page'))

    def test_a_box_with_both_sides_is_not_cut_at_an_edge(self):
        sized = next(n for n in self.tree['nodes'] if n.get('name') == 'Of a width and a height' and n['state'].get('focusable'))
        self.assertFalse(sized['state'].get('offscreen'))

    def test_one_the_focus_cannot_reach_is_left_as_its_box_stands(self):
        with gzip.open(SNAPSHOT, 'rt') as f: raw = json.load(f)
        dom, backend = Dom.of(raw), self.node('Flush with the top')['backendId']
        self.assertEqual([dom.is_offscreen(backend, raw['viewport'], focusable) for focusable in (True, False)], [True, False])

    def test_one_that_holds_an_image_of_a_size_is_on_the_screen(self):
        self.assertFalse(self.is_off('Holds an image'))


class TheChildrenOfABoxOfOneSide(unittest.TestCase):
    def shown(self, width, height, child):
        def box(w, h): return {'location': {'left': 10, 'top': 10, 'width': w, 'height': h}}
        return shown_by_children(box(width, height), {}, [box(*child)], {'pageX': 0, 'pageY': 0, 'clientWidth': 1280, 'clientHeight': 720})

    def test_they_place_it_where_either_side_is_missing(self):
        self.assertEqual([self.shown(300, 0, (80, 40)), self.shown(0, 30, (80, 40))], [True, True])

    def test_not_where_it_has_both(self):
        self.assertFalse(self.shown(300, 30, (80, 40)))


if __name__ == '__main__': unittest.main()
