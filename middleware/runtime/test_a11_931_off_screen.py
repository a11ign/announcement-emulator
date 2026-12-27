"""A11-931: Chromium does not call a focusable box of no size off screen where a box that clips what it holds gives it a side (`predictor/off_screen.py` `box_off_screen`; 18116's links, 18659's radios). The page and its
snapshot (fixtures/a11-931, taken in Chromium 160.0.8195.19, window 1280x720) hold each such box beside the ones that stay off screen."""
import gzip, json, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-931', 'point-boxes.snap.json.gz')


class PointBoxes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(SNAPSHOT, 'rt') as f: cls.tree = axtree.Converter().convert(json.load(f))

    def node(self, name):
        node = next(n for n in self.tree['nodes'] if n.get('name') == name and n['state'].get('focusable'))
        self.assertEqual((node['location']['width'], node['location']['height']), (0, 0), f'{name} is not a point')
        return node

    def is_off(self, name): return bool(self.node(name)['state'].get('offscreen'))

    def test_a_link_flush_with_the_top_of_a_clipping_box_is_on_the_screen(self):
        for name in ('Block link at the top', 'Inline link at the top'):
            with self.subTest(name): self.assertFalse(self.is_off(name))

    def test_a_radio_past_the_height_of_its_clipping_section_is_on_the_screen(self):
        self.assertFalse(self.is_off('Past the height of its section'))

    def test_a_button_that_nothing_clips_stays_off_the_screen(self):
        self.assertTrue(self.is_off('Nothing clips it'))

    def test_a_button_in_the_middle_of_a_clipping_box_stays_off_the_screen(self):
        self.assertTrue(self.is_off('In the middle of a clipping box'))

    def test_a_button_past_two_edges_of_its_clipping_box_stays_off_the_screen(self):
        self.assertTrue(self.is_off('Past two edges'))

    def test_a_link_at_the_edge_of_the_document_stays_off_the_screen(self):
        self.assertTrue(self.is_off('At the right edge of the document'))


if __name__ == '__main__': unittest.main()
