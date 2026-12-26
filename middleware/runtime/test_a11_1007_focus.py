"""A11-1007: two ways NVDA's focus was not Foresay's. A menu link that arrives WITH the focus, and was not shown as it took it, is told once the browser has scrolled (18511). An `<area>` of an image that is a leaf in
image map takes no focus: NVDA's stays where it was, and the Tab is a stop NVDA says nothing on (18125).

No NVDA but in `WithNvda`: the trees are made by hand, and the stand-ins of `test_node_loss.py` say the name of the node NVDA is given the focus of."""
import json, os, subprocess, sys, unittest

from predictor import page
from predictor.off_screen import waits_for_scroll
from predictor.tabs import takes_no_focus
from test_a11_909_silent_tab import Telling, tab
from test_lost_events import focus, page_tree
from test_node_loss import node
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))


def snap(t, *extra, focused=None, off=()):
    """The page's tree with the nodes `extra` under its root, the focus on node `focused` (None: the document) and the nodes `off` off the screen."""
    tree = page_tree(t)
    for made in extra:
        made = dict(made, state=dict(made['state']), childrenIx=list(made['childrenIx']))
        tree['nodes'].append(made)
    under = {child for n in tree['nodes'] for child in n['childrenIx']}
    tree['nodes'][0]['childrenIx'] = tree['nodes'][0]['childrenIx'] + [n['ix'] for n in tree['nodes'][3:] if n['ix'] not in under]
    for n in tree['nodes']:
        if n['ix'] in off: n['state']['offscreen'] = True
        if n['ix'] == focused: n['state']['focused'] = True
    tree['focusIx'] = focused or 0
    return tree


MENU = node(3, 'link', 'Menu', htmlTag='a', backendId=3)


def menu_focus(t, **extra): return focus(t, tag='a', names=['Menu'], backendNodeId=3, **extra)


class AnElementThatArrivesWithTheFocus(unittest.TestCase):
    def waits(self, trees, **event):
        return waits_for_scroll(trees, MENU, {'t': 1000, 'backendNodeId': 3, **event})

    def test_one_that_was_not_shown_waits_for_the_tree_after_the_move(self):
        self.assertTrue(self.waits([snap(1)], shown=False))

    def test_one_that_was_shown_or_is_not_known_to_be_hidden_waits_for_nothing(self):
        self.assertEqual([self.waits([snap(1)], shown=True), self.waits([snap(1)], shown=None), self.waits([snap(1)])], [False, False, False])

    def test_an_event_that_names_no_node_waits_for_nothing(self):
        self.assertFalse(self.waits([snap(1)], shown=False, backendNodeId=None))

    def test_with_no_tree_before_the_move_nothing_is_waited_for(self):
        self.assertFalse(self.waits([], shown=False))

    def test_a_tree_after_the_move_ends_the_wait(self):
        self.assertFalse(self.waits([snap(1), snap(1200, MENU)], shown=False))

    def test_one_the_earlier_tree_has_on_the_screen_waits_for_nothing_however_it_was_shown(self):
        self.assertFalse(self.waits([snap(1, MENU)], shown=False))


class Voiced(Telling):
    """`Telling`, where NVDA given the focus says the node's name, and `off screen` where the tree it is read from has it so."""
    def setUp(self):
        super().setUp()
        self.spoken = sys.modules['driver'].SPY.sequences
        self.doc = sys.modules['live'].LiveDoc.return_value
        self.doc.gain_focus.side_effect = lambda: self.spoken.append([self.focus_said()])
        self.predictor.repeat_focus = lambda *_: self.focus_said()

    def focus_said(self):
        tree = self.doc.s.snap
        on = next(n for n in tree['nodes'] if n['ix'] == tree['focusIx'])
        return ', '.join([on['name'] or ''] + [word for state, word in (('focused', 'focused'), ('offscreen', 'off screen')) if on['state'].get(state)])

    def said(self): return [(r['t'], r['utterances'], r['repeatFocus']) for r in self.records if r['kind'] == 'speech' and r['cause'] == 'focus']


class TheStopOfAnElementThatArrives(Voiced):
    def test_it_is_held_and_told_off_screen_by_the_tree_after(self):
        self.predictor.on_snapshot(snap(1))
        self.hear(tab(1000), menu_focus(1001, shown=False))
        self.predictor.on_snapshot(snap(1050, MENU, focused=3, off={3}))      # read before the browser has scrolled
        self.assertEqual(self.said(), [])
        self.predictor.on_snapshot(snap(1200, MENU, focused=3, off={3}))
        self.predictor.finish()
        self.assertEqual([repeated for *_, repeated in self.said()], ['Menu, focused, off screen'])

    def test_at_the_end_with_no_later_tree_it_is_told_all_the_same(self):
        self.predictor.on_snapshot(snap(1))
        self.hear(tab(1000), menu_focus(1001, shown=False))
        self.predictor.on_snapshot(snap(1050, MENU, focused=3))
        self.predictor.finish()
        self.assertEqual([t for t, *_ in self.said()], [1001])


BUTTON = node(3, 'button', 'Visit', htmlTag='button', backendId=3)
NEXT = node(4, 'link', 'Next', htmlTag='a', backendId=4)


def area(ix, name): return node(ix, 'link', name, htmlTag='area', backendId=ix)


def image(name, **extra): return node(5, 'image', name, htmlTag='img', childrenIx=[6, 7], nameFrom='attribute' if name else 'none', **extra)


def mapped(t, focused=None, name='Map of states'): return snap(t, BUTTON, NEXT, image(name), area(6, 'North'), area(7, 'South'), focused=focused)


def to(t, ix, name, tag): return focus(t, tag=tag, names=[name], backendNodeId=ix)


class AnAreaOfAPictureThatIsALeaf(Voiced):
    def test_each_tab_to_one_is_a_silent_stop_that_says_the_element_before(self):
        self.run_page(mapped(1), tab(10), to(11, 3, 'Visit', 'button'), mapped(20, focused=3),
                      tab(1000), to(1001, 6, 'North', 'area'), mapped(1200, focused=6),
                      tab(2000), to(2001, 7, 'South', 'area'), mapped(2200, focused=7),
                      tab(3000), to(3001, 4, 'Next', 'a'), mapped(3200, focused=4))
        self.assertEqual(self.said(), [(11, ['Visit, focused'], 'Visit, focused'), (1001, [], 'Visit'), (2001, [], 'Visit'), (3001, ['Next, focused'], 'Next, focused')])
        self.assertEqual(self.lost(), [])

    def test_a_move_to_one_that_no_tab_made_is_no_stop(self):
        self.run_page(mapped(1), to(11, 3, 'Visit', 'button'), mapped(20, focused=3), to(1001, 6, 'North', 'area'), mapped(1200, focused=6))
        self.assertEqual([t for t, *_ in self.said()], [11])

    def test_one_reached_after_the_element_that_had_the_focus_has_gone_is_counted(self):
        def without_the_button(t, focused=None): return snap(t, NEXT, image('Map of states'), area(6, 'North'), area(7, 'South'), focused=focused)
        stats = self.run_page(mapped(1), to(11, 3, 'Visit', 'button'), mapped(20, focused=3), without_the_button(900),
                              tab(1000), to(1001, 6, 'North', 'area'), without_the_button(1200, focused=6))
        self.assertEqual(([t for t, *_ in self.said()], stats.get('untoldTabs', 0)), ([11], 1))

    def test_one_of_an_unnamed_picture_takes_none_either(self):
        self.run_page(mapped(1, name=''), tab(1000), to(1001, 6, 'North', 'area'), mapped(1200, focused=6, name=''))
        self.assertEqual([utterances for _, utterances, _ in self.said()], [[]])

    def test_one_with_no_picture_above_it_in_the_tree_takes_none(self):      # `alt=""`: Chromium leaves the image out, and the area is under its box
        loose = snap(1, BUTTON, area(6, 'North'))
        self.run_page(loose, tab(1000), to(1001, 6, 'North', 'area'), snap(1200, BUTTON, area(6, 'North'), focused=6))
        self.assertEqual([utterances for _, utterances, _ in self.said()], [[]])

    def test_one_reached_long_after_the_tab_is_no_stop(self):
        late = 1000 + page.LATE_FOCUS_MS + 1
        self.run_page(mapped(1), tab(1000), to(late, 6, 'North', 'area'), mapped(late + 200, focused=6))
        self.assertEqual(self.said(), [])

    def test_the_element_before_loses_focused_though_the_tree_it_is_read_from_still_has_it_there(self):
        self.run_page(mapped(1), to(11, 3, 'Visit', 'button'), mapped(20, focused=3), tab(1000), to(1001, 6, 'North', 'area'))      # no tree after the Tab: told at the end
        self.assertEqual(self.said()[-1], (1001, [], 'Visit'))

    def test_the_element_before_keeps_the_name_it_had_while_focused(self):
        unnamed = dict(BUTTON, name='')
        def tree(t, focused=None): return snap(t, unnamed, image('Map of states'), area(6, 'North'), area(7, 'South'), focused=focused)
        self.run_page(tree(1), dict(to(11, 3, 'Visit', 'button'), axName='Visit'), tree(20, focused=3), tab(1000), to(1001, 6, 'North', 'area'), tree(1200, focused=6))
        self.assertEqual(self.said()[-1], (1001, [], 'Visit'))

    def test_the_trees_own_focus_on_one_is_the_stop_of_the_tab_once(self):
        self.run_page(mapped(1), tab(1000), mapped(1100, focused=6), mapped(1200, focused=6))
        self.assertEqual(self.said(), [(1000, [], 'Courses')])

    def test_a_first_focus_still_held_back_is_told_before_the_trees_focus_moves_to_one(self):
        self.run_page(mapped(1), mapped(100, focused=3), mapped(150, focused=6))
        self.assertEqual(self.said(), [(100, ['Visit, focused'], 'Visit, focused')])

    def test_a_focusin_after_the_trees_own_focus_told_the_stop_makes_no_second_one(self):
        self.run_page(mapped(1), tab(1000), mapped(1100, focused=6), to(1001, 6, 'North', 'area'), mapped(1200, focused=6))
        self.assertEqual(self.said(), [(1000, [], 'Courses')])

    def test_where_nvdas_own_tab_went_to_another_element_that_one_is_the_stop(self):
        self.predictor.tab_from_the_caret = lambda shown, key: setattr(shown, 'tab_target', {'uid': 4, 't': key['t']})
        self.run_page(mapped(1), tab(1000), to(1001, 6, 'North', 'area'), mapped(1200, focused=6))
        self.assertEqual([utterances for _, utterances, _ in self.said()], [['Next, focused']])

    def test_the_trees_own_focus_on_one_with_no_tab_says_nothing(self):
        self.run_page(mapped(1), mapped(1100, focused=6))
        self.assertEqual(self.said(), [])


class WhatIsAnAreaNvdaDoesNotFocus(unittest.TestCase):
    def test_an_area_and_no_other_link(self):
        self.assertEqual([takes_no_focus(n) for n in (area(6, 'North'), NEXT, BUTTON, None)], [True, False, False, False])


FOCUS_ON_AN_AREA = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda
from predictor.predictor import Predictor
top = json.load(open('fixtures/pseudo-element-image/snapshot.json'))
nodes = top['nodes']
def add(like, depth, above, **changed):
    made = dict(next(n for n in nodes if n['role'] == like), ix=len(nodes), uid=9000 + len(nodes), backendId=9000 + len(nodes), depth=depth, childrenIx=[], **changed)
    nodes.append(made); above['childrenIx'] = above.get('childrenIx', []) + [made['ix']]
    return made
button = add('link', 2, nodes[1], htmlTag='button', name='Visit', nameFrom='contents', url='', state={'focusable': True})
button['role'] = 'button'
image = add('image', 2, nodes[1], htmlTag='img', name='Map of states', nameFrom='attribute', url='http://fixture.invalid/map.png')
area = add('link', 3, image, htmlTag='area', name='North', nameFrom='attribute', url='http://fixture.invalid/north', state={'focusable': True, 'linked': True})
def tree(t, seq, on):
    return dict(top, t=t, seq=top['seq'] + seq, focusIx=on['ix'], nodes=[dict(n, state=dict(n['state'], focused=True)) if n['ix'] == on['ix'] else n for n in nodes])
records = []
nvda.boot_nvda()
predictor = Predictor(records.append, sweeps=False, report_focus=True)
at = top['t']
where = dict(url=top['url'], pageUrl=top['url'], page=top['page'])
predictor.on_snapshot(dict(top, focusIx=0))
for n, (on, tag) in enumerate(((button, 'button'), (area, 'area'))):
    t = at + 1000 * (n + 1)
    predictor.on_page_event(dict(where, e='keydown', key='Tab', t=t))
    predictor.on_page_event(dict(where, e='focusin', t=t + 1, tag=tag, names=[on['name']], backendNodeId=on['backendId']))
    predictor.on_snapshot(tree(t + 200, n + 1, on))
predictor.finish()
print(json.dumps([(r['utterances'], r['repeatFocus']) for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_nvda_plus_tab_says_the_button_without_focused(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', FOCUS_ON_AN_AREA], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        (said_button, _), (said_area, repeated) = json.loads(out.stdout.splitlines()[-1])[-2:]      # before them, what NVDA's own Tab from the top of the page focused
        self.assertTrue(said_button[0].startswith('Visit, button'), said_button)
        self.assertEqual((said_area, repeated), ([], 'Visit, button'))


if __name__ == '__main__': unittest.main()
