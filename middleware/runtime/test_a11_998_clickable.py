"""A11-998: a listener that a scroll of the loading page brings with it is not in NVDA's buffer. The corpus walk scrolls a page down while it loads (`scrollThrough`, A11-761), and a page that starts a carousel only as its
section comes into view (18663) gives it a listener then. NVDA on the box built its buffer at the top of the page and Chromium sends nothing for the listener, so it says no `clickable`. Counts and ports only (ADR 0047): the
trees are the tests' own."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_a11_883_clickable import CLICK, box, clicks, text, tree
from test_a11_909_loading_and_frames import loading

WINDOW = 900
BELOW, ABOVE, BESIDE = 1500, 100, -9999      # where the box's top is, and for BESIDE its left


def page(top=BELOW, verb=None, scrolled=0, left=0):
    """18663's shape: a box (1) that holds a small part of the page, beside the rest of it (4), in a window `WINDOW` high scrolled down to `scrolled`."""
    extra = {'verb': verb} if verb else {}
    state = {} if left == 0 and scrolled <= top < scrolled + WINDOW else {'offscreen': True}
    made = tree(box(text(2, 'a'), text(3, 'b'), location={'left': left, 'top': top}, state=state, **extra), box(*[text(uid, 'e') for uid in range(5, 16)], uid=4))
    return {**made, 'viewport': {'pageY': scrolled, 'clientHeight': WINDOW}}


class AListenerThatTheScrollOfALoadingPageBrings(unittest.TestCase):
    def test_a_box_below_the_window_that_the_scroll_reached_is_not_heard(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK, scrolled=900)), set())

    def test_one_the_scroll_has_passed_is_not_heard_either(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK, scrolled=2600)), set())

    def test_it_is_still_not_heard_in_the_trees_after(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK, scrolled=900), page(verb=CLICK)), set())

    def test_it_is_still_not_heard_where_the_next_trees_are_of_a_loading_page(self):
        self.assertEqual(clicks(loading(page()), loading(page(verb=CLICK, scrolled=900)), loading(page(verb=CLICK, scrolled=900)), page(verb=CLICK)), set())

    def test_a_box_the_scroll_did_not_reach_is_heard(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK, scrolled=1)), {1})

    def test_a_box_that_was_in_the_window_or_above_it_is_heard(self):
        self.assertEqual(clicks(loading(page(top=500)), page(top=500, verb=CLICK, scrolled=900)), {1})
        self.assertEqual(clicks(loading(page(top=ABOVE, scrolled=900)), page(top=ABOVE, verb=CLICK, scrolled=1800)), {1})

    def test_a_box_beside_the_page_is_heard(self):
        self.assertEqual(clicks(loading(page(top=ABOVE, left=BESIDE)), page(top=ABOVE, left=BESIDE, verb=CLICK, scrolled=900)), {1})

    def test_a_box_below_the_window_of_a_page_that_was_not_scrolled_is_heard(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK)), {1})


if __name__ == '__main__':
    unittest.main()
