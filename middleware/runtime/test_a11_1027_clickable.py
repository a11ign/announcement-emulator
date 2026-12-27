"""A11-1027: listeners that the load of a page added, not its scroll. 18538 adds its listeners as it loads: the first full tree is read at the top without them, the next already scrolled down and with them. One of them is
inside the window the scroll reached, and was taken for one the scroll brought (A11-998). The others are below the scrolled window, where no scroll had been, so the load added them all. Counts and ports only (ADR 0047): the
trees are the tests' own.

And a listener the load adds to the box that holds most of the page is heard: A11-909 left it unheard for 18710, whose stored captures turned out to be of a buffer NVDA built while the page loaded."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_a11_883_clickable import CLICK, box, clicks, node, text, tree
from test_a11_909_loading_and_frames import loading

WINDOW, SCROLLED = 900, 1800
REACHED, BELOW = 1900, 3200      # in the window the scroll reached, and below it


def nested(made):
    """The boxes under the document of `made`, as `tree` takes them."""
    nodes = made['nodes']
    def kids(node): return {**{key: value for key, value in node.items() if key not in ('ix', 'depth', 'childrenIx')}, 'kids': [kids(nodes[ix]) for ix in node.get('childrenIx', [])]}
    return [kids(nodes[ix]) for ix in nodes[0]['childrenIx']]


def page(reached=None, below=None, scrolled=0, below_at=BELOW):
    """18538's shape: a box (1) the scroll reaches and one (4) below the scrolled window, each a small part of the page, beside the rest of it (6)."""
    part = lambda uid, top, verb: box(text(uid + 1, 'a'), uid=uid, location={'left': 0, 'top': top}, state={'offscreen': True}, **({'verb': verb} if verb else {}))
    made = tree(part(1, REACHED, reached), part(4, below_at, below), box(*[text(uid, 'e') for uid in range(7, 20)], uid=6))
    return {**made, 'viewport': {'pageY': scrolled, 'clientHeight': WINDOW}}


class ListenersThatTheLoadAdds(unittest.TestCase):
    def test_one_the_scroll_reached_is_heard_where_one_below_the_scrolled_window_came_with_it(self):
        self.assertEqual(clicks(loading(page()), page(reached=CLICK, below=CLICK, scrolled=SCROLLED)), {1, 4})

    def test_one_at_the_bottom_edge_of_the_scrolled_window_counts_as_below_it(self):
        edge = SCROLLED + WINDOW
        self.assertEqual(clicks(loading(page(below_at=edge)), page(reached=CLICK, below=CLICK, scrolled=SCROLLED, below_at=edge)), {1, 4})

    def test_it_is_still_heard_in_the_trees_after(self):
        both = dict(reached=CLICK, below=CLICK)
        self.assertEqual(clicks(loading(page()), loading(page(scrolled=SCROLLED, **both)), page(**both)), {1, 4})

    def test_one_the_scroll_brought_is_still_not_heard_where_nothing_below_the_window_gained_one(self):
        self.assertEqual(clicks(loading(page()), page(reached=CLICK, scrolled=SCROLLED)), set())

    def test_a_listener_that_was_below_the_window_already_says_nothing_of_the_load(self):
        self.assertEqual(clicks(loading(page(below=CLICK)), page(reached=CLICK, below=CLICK, scrolled=SCROLLED)), {4})

    def test_one_found_to_be_the_scrolls_stays_so_when_one_is_added_below_later(self):
        self.assertEqual(clicks(loading(page()), loading(page(reached=CLICK, scrolled=SCROLLED)), page(reached=CLICK, below=CLICK, scrolled=SCROLLED)), {4})
    def test_one_found_to_be_the_scrolls_is_not_taken_for_one_the_load_added_below(self):
        high = dict(below_at=BELOW)
        first = loading(page(below=CLICK, scrolled=2600, **high))      # the scroll reached 4, which is found to be its own
        back = loading(page(below=CLICK, **high))      # 4 is below the window again, and says `click` as the browser has it
        self.assertEqual(clicks(loading(page(**high)), first, back, page(reached=CLICK, below=CLICK, scrolled=1100, **high)), set())

    def test_a_listener_low_in_a_frame_says_nothing_of_the_page(self):
        def framed(reached=None, inside=None, scrolled=0):
            made = page(reached=reached, scrolled=scrolled)
            held = box(uid=31, location={'left': 0, 'top': BELOW}, **({'verb': inside} if inside else {}))      # its place is in the frame's document
            frame = node(30, 'iframe', node(32, 'rootWebArea', held), location={'left': 0, 'top': 100})
            return {**tree(box(*[text(uid, 'e') for uid in range(40, 50)], uid=39), frame, *nested(made)), 'viewport': made['viewport']}
        self.assertEqual(clicks(loading(framed()), framed(reached=CLICK, inside=CLICK, scrolled=SCROLLED)), {31})

    def test_one_after_a_frame_is_the_pages_again(self):
        def framed(reached=None, below=None, scrolled=0):
            made = page(reached=reached, below=below, scrolled=scrolled)
            frame = node(30, 'iframe', node(32, 'rootWebArea'))
            return {**tree(frame, box(*nested(made), uid=33)), 'viewport': made['viewport']}      # deeper than the frame element
        self.assertEqual(clicks(loading(framed()), framed(reached=CLICK, below=CLICK, scrolled=SCROLLED)), {1, 4})


class ABoxThatHoldsMostOfThePage(unittest.TestCase):
    def test_a_listener_the_load_adds_to_it_is_heard(self):
        page = lambda **verb: tree(box(text(2, 'a'), text(3, 'b'), box(text(5, 'c'), uid=4), **verb))
        self.assertEqual(clicks(loading(page()), page(verb=CLICK)), {1})


if __name__ == '__main__':
    unittest.main()
