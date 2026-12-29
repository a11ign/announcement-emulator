"""A11-1129: a `position: fixed` box inside a box that holds fixed ones is measured from that box, not from the window (`page_dom.py` `_offset_container`)."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_dom


def container_of_a_fixed_link(holder):
    """What a fixed link is measured from, inside a box of the style `holder`."""
    dom = page_dom.Dom.__new__(page_dom.Dom)
    boxed = {'bounds': [0, 0, 100, 100], 'unsaid': True, 'attrs': {}}      # `unsaid`: not one the tree ignores
    dom.by_backend = {1: {**boxed, 'tag': 'body', 'style': {}}, 2: {**boxed, 'tag': 'div', 'up': 1, 'style': {'display': 'block', **holder}},
                      3: {**boxed, 'tag': 'a', 'up': 2, 'style': {'position': 'fixed'}}}
    return dom.offset_container(3)


class AFixedBoxIsMeasuredFromTheBoxThatHoldsIt(unittest.TestCase):
    def test_a_transformed_box_holds_it(self):
        self.assertEqual(container_of_a_fixed_link({'transform': 'matrix(1, 0, 0, 1, 0, 0)'}), 2)

    def test_a_positioned_box_that_clips_does_not(self):
        self.assertIsNone(container_of_a_fixed_link({'position': 'relative', 'overflow-x': 'hidden', 'overflow-y': 'hidden'}))


if __name__ == '__main__': unittest.main()
