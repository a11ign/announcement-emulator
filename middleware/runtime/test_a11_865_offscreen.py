"""A11-865: a link of 0x0 around an image stands where the image is, as Blink places it, and is not off screen. Every box here is made for the test."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree
from test_a11_845_live_off import convert, element

VIEW = {'pageX': 0, 'pageY': 2900, 'clientWidth': 1904, 'clientHeight': 1041}


def box(left, top, width, height): return {'location': {'left': left, 'top': top, 'width': width, 'height': height}}


POINT = box(1337, 3407, 0, 0)


class APointThatHoldsSomething(unittest.TestCase):
    def test_a_child_with_a_box_in_the_viewport_puts_it_on_the_screen(self):
        self.assertTrue(axtree.shown_by_children(POINT, [box(1337, 3407, 177, 102)], VIEW))

    def test_a_child_away_from_the_viewport_does_not(self):
        self.assertFalse(axtree.shown_by_children(POINT, [box(1337, 5000, 177, 102)], VIEW))

    def test_no_child_with_a_box_of_its_own_leaves_it_as_it_was(self):
        for children in ([], [{}], [box(1337, 3407, 0, 0)], [box(1337, 3407, 10, 0)]):
            self.assertFalse(axtree.shown_by_children(POINT, children, VIEW), children)

    def test_a_box_with_a_size_of_its_own_is_not_placed_by_its_children(self):
        self.assertFalse(axtree.shown_by_children(box(1337, 5000, 5, 5), [box(1337, 3407, 177, 102)], VIEW))


class TheConvertedTree(unittest.TestCase):
    def link(self, image_top):
        nodes = convert(element(0, 'link', 'a', focusable=True), element(1, 'image', 'img', name='Panel'), boxes={1: [1337, 3407, 0, 0], 2: [1337, image_top, 177, 102]}, viewport=VIEW)
        return nodes[1]['state']

    def test_a_link_of_no_size_around_an_image_in_the_viewport_is_not_off_screen(self):
        self.assertNotIn('offscreen', self.link(3407))

    def test_one_around_an_image_below_the_viewport_is(self):
        self.assertIn('offscreen', self.link(5000))


if __name__ == '__main__': unittest.main()
