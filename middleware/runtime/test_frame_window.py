"""python3 -m unittest test_frame_window   (from middleware/runtime)

A frame's document that takes the focus is judged by the window as the stop before left it. The browser scrolls to nothing as it gives a frame the focus, and the tree in force can be older than the scroll before."""
import gzip, json, os, unittest

import axtree, page_raw
from predictor import off_screen
from test_focus_geometry import Geometry, VIEWPORT
from test_lost_events import focused, page_tree
from test_node_loss import node

SIZE = {'pageX': 0, 'clientWidth': 1000, 'clientHeight': 800}


def tree(t, top, scrolled=0, off=False, **frame):
    return {'t': t, 'ms': 10, 'viewport': {**SIZE, 'pageY': scrolled}, 'nodes': [
        {'uid': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}, 'childrenIx': [1]},
        {'uid': 1, 'ix': 1, 'role': 'iframe', 'state': {'offscreen': True} if off else {}, 'childrenIx': [2], 'location': {'left': 10, 'top': top, 'width': 300, 'height': 200}, **frame},
        {'uid': 2, 'ix': 2, 'role': 'rootWebArea', 'state': {}, 'childrenIx': []}]}


def reading(t, scrolled, **more): return {'t': t, 'viewport': {**SIZE, 'pageY': scrolled}, **more}


def off(snap, window=None): return off_screen.off_screen_at_stop([snap], {'uid': 2}, {'t': 1000}, window)


class TheWindowAFrameIsJudgedBy(unittest.TestCase):
    def test_a_tree_older_than_the_scroll_to_the_stop_before_does_not_call_it_off(self):
        old = tree(500, top=1200, off=True)
        self.assertTrue(off(old))
        self.assertFalse(off(old, reading(900, 600)))

    def test_a_frame_the_scroll_before_left_behind_is_off(self):
        old = tree(500, top=100)
        self.assertFalse(off(old))
        self.assertTrue(off(old, reading(900, 600)))

    def test_a_reading_older_than_the_tree_says_nothing(self):
        self.assertFalse(off(tree(500, top=1200, scrolled=600), reading(400, 0)))

    def test_a_frame_cut_off_inside_the_trees_window_stays_off(self):
        self.assertTrue(off(tree(500, top=700, off=True), reading(900, 600)))

    def test_a_frame_fixed_to_the_window_is_not_moved_by_the_scroll(self):
        self.assertTrue(off(tree(500, top=500), reading(900, 5000)))
        self.assertFalse(off(tree(500, top=500, pinned=True), reading(900, 5000)))


class AFrameFixedToTheWindow(unittest.TestCase):
    def frames(self, position):
        """The two frames of a recorded page, by name, as the converter gives them; the one named `Other` has the CSS `position` given."""
        with gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'devtools', 'frames.json.gz'), 'rt') as f: raw = json.load(f)
        name = lambda n: (n.get('role', {}).get('value'), n.get('name', {}).get('value'))
        backend = next(n['backendDOMNodeId'] for n in raw['ax'] if name(n) == ('Iframe', 'Other'))
        page = raw['dom']['documents'][0]
        row = page['layout']['nodeIndex'].index(page['nodes']['backendNodeId'].index(backend))
        raw['dom']['strings'] += ['', position]
        styles, at, empty = page['layout']['styles'][row], page_raw.STYLES.index('position'), len(raw['dom']['strings']) - 2
        styles += [empty] * (at + 1 - len(styles))      # the page was recorded when fewer styles were read
        styles[at] = empty + 1
        return {n['name']: n for n in axtree.Converter().convert(raw)['nodes'] if n['role'] == 'iframe'}

    def test_the_tree_marks_it_and_no_other(self):
        frames = self.frames('fixed')
        self.assertIs(frames['Other']['pinned'], True)
        self.assertNotIn('pinned', frames['Tabs example'])

    def test_one_that_scrolls_with_the_page_is_not_marked(self): self.assertNotIn('pinned', self.frames('absolute')['Other'])


class TheReadingThatSaysWhereTheWindowStands(unittest.TestCase):
    def test_one_made_in_a_frame_of_another_site_does_not(self):
        self.assertIsNone(off_screen.window_read({'reading': reading(1, 0, frame='other')}))
        self.assertIsNone(off_screen.window_read({}))
        self.assertIsNone(off_screen.window_read(None))
        mine = reading(1, 0, frame=None)
        self.assertIs(off_screen.window_read({'reading': mine}), mine)


class TheStopBeforeSaysWhereTheWindowStands(Geometry):
    def test_a_frame_is_judged_by_the_reading_of_the_stop_before_it(self):
        snap = page_tree(1)
        link = node(7, 'link', 'Fees', htmlTag='a', backendId=7, location={'left': 10, 'top': 900, 'width': 80, 'height': 20})
        frame = node(8, 'iframe', 'Film', htmlTag='iframe', backendId=8, location={'left': 10, 'top': 1000, 'width': 300, 'height': 200}, childrenIx=[9])
        document = node(9, 'rootWebArea', 'Film', htmlTag='#document', backendId=9, focusable=True)
        link['state'], frame['state'], document['state'] = {'offscreen': True}, {'offscreen': True}, {'focusable': True}
        snap['nodes'] += [link, frame, document]; snap['nodes'][0]['childrenIx'] += [7, 8]
        self.predictor.on_snapshot(dict(snap, viewport=VIEWPORT))
        self.hear(focused(50, 'Fees', 7, stop='d:1'))
        self.hear({'e': 'reading', 't': 160, 'url': 'http://x/', 'stop': 'd:1', 'ended': 'still', 'viewport': dict(VIEWPORT, pageY=700),
                   'elements': [{'tag': 'a', 'attrs': {}, 'style': {'position': 'static'}, 'box': [10, 900, 80, 20], 'up': None, 'children': [], 'main': True}]})
        self.hear(focused(170, 'Film', 9, frame=True))
        self.predictor.finish()
        self.assertEqual([told['diagnostics']['focusGeometry']['staysOffScreen'] for told in self.told], [False, False])


if __name__ == '__main__':
    unittest.main()
