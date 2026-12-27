"""A11-909, causes from exam 7's pages: NVDA reads a node's actions from a document that has loaded, and a stop with no reading in a frame's document is off the screen where one tree has it so. The trees are the tests' own."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from predictor import off_screen as predictor_off_screen
from test_a11_883_clickable import CLICK, box, clicks, text, tree


def loading(made):
    made['nodes'][0]['docLoaded'] = False
    return made


class AListenerAddedWhileTheDocumentLoads(unittest.TestCase):
    def test_it_is_heard(self):
        self.assertEqual(clicks(loading(tree(box(text(2, 'a')))), tree(box(text(2, 'a'), verb=CLICK))), {1})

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
    return predictor_off_screen.off_screen_at_stop(trees, trees[0]['nodes'][uid], {'t': FOCUSED_AT})


class AFocusedElementInAFrame(unittest.TestCase):
    def test_one_left_of_the_frames_document_stays_off_screen(self):
        self.assertTrue(off_screen((-9999, 40)))

    def test_one_in_a_frame_that_is_off_screen_stays_off_screen(self):
        self.assertTrue(off_screen((40, 1100), frame_off=True))

    def test_one_of_no_size_stays_off_screen(self):
        self.assertTrue(off_screen((40, 1100), size=(0, 0)))

if __name__ == '__main__':
    unittest.main()
