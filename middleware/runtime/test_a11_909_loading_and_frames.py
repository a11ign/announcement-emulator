"""A11-909, causes from exam 7's pages: NVDA reads a node's actions from a document that has loaded, and the browser scrolls a frame's document to the element in it that takes the focus. The trees are the tests' own."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from predictor import off_screen as predictor_off_screen
from test_a11_883_clickable import CLICK, box, clicks, text, tree


def loading(made):
    made['nodes'][0]['docLoaded'] = False
    return made


def page(verb=None, footer=None):
    """A page drawn in one box (1) that holds most of it, with a footer (4) in the box."""
    extra = lambda v: {'verb': v} if v else {}
    return tree(box(text(2, 'a'), text(3, 'b'), box(text(5, 'c'), uid=4, **extra(footer)), **extra(verb)))


class AListenerAddedWhileTheDocumentLoads(unittest.TestCase):
    def test_it_is_heard(self):
        self.assertEqual(clicks(loading(tree(box(text(2, 'a')))), tree(box(text(2, 'a'), verb=CLICK))), {1})

    def test_one_on_the_box_that_holds_most_of_the_page_is_not_heard(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK)), set())

    def test_one_taken_from_that_box_during_the_load_is_not_said(self):
        self.assertEqual(clicks(loading(page(verb=CLICK)), page()), set())

    def test_one_on_a_part_of_that_box_is_heard(self):
        self.assertEqual(clicks(loading(page()), page(verb=CLICK, footer=CLICK)), {4})

    def test_one_added_after_the_load_is_still_not_heard(self):
        self.assertEqual(clicks(loading(tree(box(text(2, 'a')))), tree(box(text(2, 'a'))), tree(box(text(2, 'a'), verb=CLICK))), set())


FOCUSED_AT = 2000


def read(t, link, frame_off=False):
    """A tree read at `t` of a page with a frame 500 high: a link in the frame's document at `link` (left, top), off the page's screen as far as the tree says."""
    def made(uid, role, *kids, **extra): return {'uid': uid, 'ix': uid, 'role': role, 'state': {}, 'childrenIx': list(kids), **extra}
    nodes = [made(0, 'rootWebArea', 1), made(1, 'iframe', 2, state={'offscreen': True} if frame_off else {}), made(2, 'rootWebArea', 3, state={'offscreen': True}),
             made(3, 'link', state={'offscreen': True}, location={'left': link[0], 'top': link[1], 'width': 140, 'height': 20})]
    return {'nodes': nodes, 't': t, 'ms': 10, 'viewport': {'pageX': 0, 'pageY': 0, 'clientWidth': 1900, 'clientHeight': 1000}}


def off_screen(link, uid=3, size=(140, 20), **frame):
    trees = [read(FOCUSED_AT - 100, link, **frame), read(FOCUSED_AT + predictor_off_screen.SCROLL_SETTLED_MS + 100, link, **frame)]
    for made in trees: made['nodes'][3]['location'].update(width=size[0], height=size[1])
    return predictor_off_screen.stays_off_screen(trees, trees[0]['nodes'][uid], {'t': FOCUSED_AT})


def reached_in_nested_frames(link, outer_off=False):
    """A link (uid 5) in a frame inside a frame: the inner frame is far down the outer frame's document."""
    def made(uid, role, *kids, top=0, off=True): return {'uid': uid, 'ix': uid, 'role': role, 'state': {'offscreen': True} if off else {}, 'childrenIx': list(kids), 'location': {'left': 10, 'top': top, 'width': 300, 'height': 200}}
    nodes = [made(0, 'rootWebArea', 1, off=False), made(1, 'iframe', 2, off=outer_off), made(2, 'rootWebArea', 3), made(3, 'iframe', 4, top=3000), made(4, 'rootWebArea', 5), made(5, 'link', top=link)]
    return predictor_off_screen.scrolls_into_view_in_its_frame({'nodes': nodes}, 5)


class AFocusedElementInAFrame(unittest.TestCase):
    def test_one_further_down_the_frames_document_is_scrolled_into_view(self):
        self.assertFalse(off_screen((40, 1100)))

    def test_one_left_of_the_frames_document_stays_off_screen(self):
        self.assertTrue(off_screen((-9999, 40)))

    def test_one_in_a_frame_that_is_off_screen_stays_off_screen(self):
        self.assertTrue(off_screen((40, 1100), frame_off=True))

    def test_one_of_no_size_stays_off_screen(self):
        self.assertTrue(off_screen((40, 1100), size=(0, 0)))

    def test_an_inner_frame_far_down_the_outer_one_is_scrolled_to(self):
        self.assertTrue(reached_in_nested_frames(40))

    def test_an_inner_frame_in_an_outer_frame_that_is_off_screen_is_not(self):
        self.assertFalse(reached_in_nested_frames(40, outer_off=True))

    def test_the_frames_own_document_is_judged_as_before(self):
        self.assertTrue(off_screen((40, 1100), uid=2))


if __name__ == '__main__':
    unittest.main()
