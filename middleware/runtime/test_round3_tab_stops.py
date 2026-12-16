"""The Tab stops of round three that the prediction said otherwise than NVDA does and that the runtime could say better (A11-622, middleware/results/round-3-causes/a11-622-tab-stops.md):

* `name on focus` (ucas.com 56, noaa.gov 4): Blink names a focusable list item or section from its content only while it has the focus, so a tree read before the move has `''` for it. The page's `focusin` asks the
  browser what it says of the element right after the move (`axName`), and the move is told with that name.
* `off screen on focus` (independent.co.uk 84, healthcare.gov 16, and six pages with 6 to 8): `focused_on` set `offscreen: False` on every focused node, on the ground that the browser scrolls a focused element into view.
  A link it cannot scroll to (left of the page, in a box fixed beyond the window, in a clipped container) stays off the screen, and NVDA says so.

The rules of `predict.py` run with nothing built (the first two classes). The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do: the page is made up
(sample-suite/pages/misses/round3-tab-stops.html) and the strings are NVDA's own for the shapes the fleet's records show (the same shapes as ucas.com's stops 40 and 43)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import predict
from test_focus_trees import Moving
from test_lost_events import focus, focused, page_tree
from test_node_loss import node
from test_replay import HAVE, replay

RECORDING = 'misses/devtools-round3-tab-stops'


def button(ix, name, **extra): return node(ix, 'button', name, htmlTag='button', backendId=ix, **extra)


def tree_of(*nodes, focus_ix=0, t=1, ms=1):
    """A tree of buttons under one document, the focus where the tree says it is."""
    snap = page_tree(t)
    snap['nodes'] = [dict(snap['nodes'][0], childrenIx=[n['ix'] for n in nodes]), *nodes]
    return predict.index_children(dict(snap, focusIx=focus_ix, ms=ms))


class TheNodeThatTakesTheFocus(unittest.TestCase):
    def setUp(self):
        self.snap = tree_of(button(1, 'Save', state={'focused': True}), button(2, '', state={'offscreen': True}), focus_ix=1)

    def test_it_is_on_the_screen_where_nothing_says_that_the_browser_could_not_scroll_to_it(self):
        moved = predict.focused_on(self.snap, self.snap['nodes'][2])
        self.assertFalse(moved['nodes'][2]['state']['offscreen'])

    def test_it_is_off_the_screen_where_the_browser_could_not_scroll_to_it(self):
        moved = predict.focused_on(self.snap, self.snap['nodes'][2], offscreen=True)
        self.assertTrue(moved['nodes'][2]['state']['offscreen'])
        self.assertEqual([bool(n['state'].get('focused')) for n in moved['nodes']], [False, False, True])

    def test_it_has_the_name_the_browser_gave_it_and_no_other_node_has(self):
        moved = predict.focused_on(self.snap, self.snap['nodes'][2], name='Cancel')
        self.assertEqual([n['name'] for n in moved['nodes']], ['Courses', 'Save', 'Cancel'])
        self.assertEqual(self.snap['nodes'][2]['name'], '')      # the snapshot itself is not changed

    def test_it_keeps_the_name_the_tree_gave_it_where_none_is_given(self):
        moved = predict.focused_on(self.snap, self.snap['nodes'][1])
        self.assertEqual(moved['nodes'][1]['name'], 'Save')


class TheNameOfAnElementThatHasTheFocus(unittest.TestCase):
    def test_a_node_the_tree_read_with_no_name_is_named_by_what_the_browser_said_of_the_element(self):
        self.assertEqual(predict.named_on_focus(button(1, ''), {'axName': 'Featured Favourite this event'}), 'Featured Favourite this event')

    def test_a_name_that_is_not_text_is_no_name(self):
        self.assertIsNone(predict.named_on_focus(button(1, ''), {'axName': 7}))

    def test_a_node_the_tree_named_keeps_its_name(self):
        self.assertIsNone(predict.named_on_focus(button(1, 'Save'), {'axName': 'Save as'}))

    def test_a_browser_that_said_no_name_or_nothing_gives_none(self):
        for event in ({'axName': ''}, {'axName': '  '}, {}, {'axIgnored': ['notRendered']}, None):
            self.assertIsNone(predict.named_on_focus(button(1, ''), event), event)


class TheTreesAroundAMove(unittest.TestCase):
    """What `stays_off_screen` reads: the tree in force when the focus moved and the first one read after it. The move is at 10; a tree read at 1 is in force, and the one that follows it is read at 200, after the browser has had the time to scroll."""
    def trees(self, before, after):
        """Two trees of a link and the button beside it; `before` and `after` say (the link is off the screen, the button is)."""
        off = lambda is_off: {'offscreen': True} if is_off else {}
        return [tree_of(button(1, 'Link', state=off(link)), button(2, 'Beside', state=off(beside)), t=t) for t, (link, beside) in ((1, before), (200, after))]

    def test_a_node_off_the_screen_before_and_after_with_nothing_else_moved_is_one_the_browser_could_not_scroll_to(self):
        trees = self.trees((True, True), (True, True))
        self.assertTrue(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_a_node_the_browser_scrolled_to_is_on_the_screen_where_the_tree_read_before_the_move_has_it_off(self):
        trees = self.trees((True, True), (False, True))
        self.assertFalse(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_a_node_off_the_screen_in_both_but_with_another_come_into_view_between_them_is_taken_as_on_it(self):
        """The page was scrolled (the tree does not say where to, only which nodes are in the viewport; A11-208: the tree read after later stops has the page scrolled past the node): nothing says that the browser could not bring this node."""
        self.assertFalse(predict.stays_off_screen(*self.args((True, True), (True, False))))

    def test_a_node_off_the_screen_in_both_but_with_another_gone_from_the_view_between_them_is_taken_as_on_it(self):
        self.assertFalse(predict.stays_off_screen(*self.args((True, False), (True, True))))

    def args(self, before, after):
        trees = self.trees(before, after)
        return trees, trees[0]['nodes'][1], {'t': 10}

    def test_a_node_on_the_screen_is_not_off_it(self):
        trees = self.trees((False, True), (False, True))
        self.assertFalse(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_a_move_with_no_tree_before_it_or_none_after_it_is_taken_as_on_the_screen(self):
        trees = self.trees((True, True), (True, True))
        self.assertFalse(predict.stays_off_screen(trees[1:], trees[1]['nodes'][1], {'t': 10, 'backendNodeId': 1}))      # no tree is in force: the only one was read after the move
        self.assertFalse(predict.stays_off_screen(trees[:1], trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))      # no tree was read after it

    def test_a_node_a_tree_does_not_have_is_taken_as_on_the_screen(self):
        trees = self.trees((True, True), (True, True))
        self.assertFalse(predict.stays_off_screen(trees, dict(trees[0]['nodes'][1], uid=99), {'t': 10, 'backendNodeId': 1}))


class AControlLeftOfThePageOrAboveIt(unittest.TestCase):
    """A11-627: a drawer kept left of the page or above it, which the browser still scrolls towards, and a skip link that the page shows while it has the focus."""
    def trees(self, before, after, scrolled=True):
        """Two trees of a link off the screen, its box 100 by 20 at `before` and `after` (left, top), and a button that comes into view between them where `scrolled`."""
        link = lambda left, top: button(1, 'Link', state={'offscreen': True}, location={'left': left, 'top': top, 'width': 100, 'height': 20})
        return [tree_of(link(*at), button(2, 'Beside', state={'offscreen': True} if off else {}), t=t) for t, at, off in ((1, before, scrolled), (200, after, False))]

    def told_off_screen(self, trees, **said): return predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1, **said})

    def test_one_the_page_saw_beyond_it_is_off_the_screen_though_the_page_was_scrolled(self):
        self.assertTrue(self.told_off_screen(self.trees((-400, 1500), (-400, 1500)), beyond=True))
        self.assertTrue(self.told_off_screen(self.trees((20, -600), (20, -600)), beyond=True))

    def test_one_that_has_moved_since_it_took_the_focus_is_left_to_the_scroll_it_was_seen_with(self):
        self.assertFalse(self.told_off_screen(self.trees((-9999, 4), (-200, 4)), beyond=True))
        self.assertTrue(self.told_off_screen(self.trees((-9999, 4), (-200, 4), scrolled=False), beyond=True))

    def test_one_the_page_showed_as_it_took_the_focus_is_on_the_screen_though_both_trees_have_it_away(self):
        """A skip link: the tree read after the next Tab has it back off the page, and nothing was scrolled."""
        for at in ((-9999, 4), (4, -40)):
            self.assertFalse(self.told_off_screen(self.trees(at, at, scrolled=False), beyond=False), at)

    def test_one_below_the_page_is_not_taken_for_one_the_page_showed(self):
        self.assertTrue(self.told_off_screen(self.trees((20, 3000), (20, 3000), scrolled=False), beyond=False))

    def test_where_the_page_told_nothing_the_scroll_decides(self):
        """An earlier recording, or a page that reads from the right."""
        for said in ({}, {'beyond': None}):
            self.assertTrue(self.told_off_screen(self.trees((-9999, 4), (-9999, 4), scrolled=False), **said), said)
            self.assertFalse(self.told_off_screen(self.trees((-9999, 4), (-9999, 4)), **said), said)


class AControlItsContainersClipAway(unittest.TestCase):
    """A11-627: Chromium calls an object off screen where a box that holds it clips it away, wherever its own box is (a shut drawer's links on motherjones.com, a sub-menu's on voanews.com, bu.edu's menu)."""
    def trees(self, before, after, scrolled=False):
        """Two trees of a link that is in the viewport and a button that comes into it where `scrolled`; `before` and `after` say whether the link is clipped away."""
        clip = lambda clipped: {'clippedBy': 7} if clipped else {}
        return [tree_of(button(1, 'Link', **clip(clipped)), button(2, 'Beside', state={'offscreen': True} if off else {}), t=t) for t, clipped, off in ((1, before, scrolled), (200, after, False))]

    def told_off_screen(self, trees): return predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1})

    def test_it_is_off_the_screen_when_it_takes_the_focus_though_the_page_was_scrolled(self):
        self.assertTrue(self.told_off_screen(self.trees(True, True)))
        self.assertTrue(self.told_off_screen(self.trees(True, True, scrolled=True)))

    def test_one_the_browser_uncovers_or_that_was_in_view_is_on_the_screen(self):
        self.assertFalse(self.told_off_screen(self.trees(True, False)))      # a list that scrolled its item into view, a menu that opens to the focus
        self.assertFalse(self.told_off_screen(self.trees(False, True)))

    def test_one_in_a_list_that_scrolled_between_the_trees_is_not_said_to_be_off_it(self):
        """Three Tabs through a list of one line: the second item is below it in the tree read before and above it in the one read after."""
        trees = [tree_of(button(1, 'Item 2', clippedBy=7, location={'top': top}), t=t) for t, top in ((1, 30), (200, -30))]
        self.assertFalse(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_what_happens_to_another_node_of_the_box_says_nothing_of_it(self):
        """A skip link that the same box shows while it has the focus, and clips once it has not."""
        trees = [tree_of(button(1, 'Link', clippedBy=7, location={'top': 30}), button(2, 'Skip', **extra), t=t) for t, extra in ((1, {}), (200, {'clippedBy': 7}))]
        self.assertTrue(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_one_a_shut_box_holds_is_off_the_screen_though_the_browser_scrolled_it_within_that_box(self):
        """motherjones.com's drawer, 280 by 0: Chromium moves the link that takes the focus to the drawer's top, where it is still not to be seen."""
        trees = [tree_of(button(1, 'Guns', clippedBy=7, clippedShut=True, location={'top': top}), t=t) for t, top in ((1, 376), (200, 37))]
        self.assertTrue(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_one_that_another_box_clips_in_the_second_tree_is_not_said_to_be_off_it(self):
        trees = [tree_of(button(1, 'Link', clippedBy=box), t=t) for t, box in ((1, 7), (200, 8))]
        self.assertFalse(predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_a_move_to_it_waits_for_the_tree_that_shows_whether_it_was_uncovered(self):
        trees = self.trees(True, True)[:1]
        self.assertTrue(predict.waits_for_scroll(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))


class AMoveIsSpokenWithWhatTheFocusStyleDraws(Moving):
    """The step between the listener's answer and the speech: the tree the move is spoken over."""
    def see_the_card(self, t):
        snap = page_tree(t)
        link = dict(node(7, 'link', 'Data \ufaf8', backendId=7, htmlTag='a'), childrenIx=[8], nameFrom='contents')
        snap['nodes'] += [link, dict(node(8, 'staticText', '\ufaf8'), nameFrom='contents')]
        snap['nodes'][0]['childrenIx'].append(7)
        self.predictor.on_snapshot(snap)

    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        if cause == 'focus': self.spoken_over = [n['name'] for n in self.predictor.doc.s.snap['nodes'] if n['uid'] in (7, 8)]
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def test_the_character_shown_on_focus_is_in_the_tree_the_move_is_spoken_over(self):
        self.see_the_card(1)
        self.hear(focused(5, 'Data', 7, drawn='\ufaf7'))
        self.see_the_card(10)
        self.predictor.finish()
        self.assertEqual(self.spoken_over, ['Data \ufaf7', '\ufaf7'])

    def test_a_move_the_listener_could_not_look_into_is_told_as_read_and_counted(self):
        self.see_the_card(1)
        self.hear(focused(5, 'Data', 7, drawn=None))
        self.see_the_card(10)
        self.assertEqual(self.predictor.finish()['drawnUnread'], 1)
        self.assertEqual(self.spoken_over, ['Data \ufaf8', '\ufaf8'])


class ADescriptionGivenOnFocus(Moving):
    """A11-627: a tooltip's script adds `aria-describedby` as its button takes the focus."""
    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        if cause == 'focus':
            held = next(n for n in self.predictor.doc.s.snap['nodes'] if n['uid'] == 7)
            self.held = (held.get('description'), held.get('descriptionFrom'))
            self.assertIsNone(next(n for n in self.predictor.doc.s.snap['nodes'] if n['uid'] == 8).get('description'))
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def told(self, own={}, **event):
        def see(t):
            snap = page_tree(t)
            snap['nodes'].append(dict(node(7, 'button', 'Help', backendId=7, htmlTag='button'), **own))
            snap['nodes'].append(node(8, 'button', 'Beside', backendId=8, htmlTag='button'))
            snap['nodes'][0]['childrenIx'] += [7, 8]
            self.predictor.on_snapshot(snap)
        see(1)
        self.hear(focused(5, 'Help', 7, **event))
        see(10)
        self.predictor.finish()
        return self.held

    def test_it_is_in_the_tree_the_move_is_spoken_over(self):
        self.assertEqual(self.told(axDescription='Online only', axDescriptionFrom='relatedElement'), ('Online only', 'relatedElement'))

    def test_one_the_tree_already_has_stands(self):
        own = {'description': 'As read', 'descriptionFrom': 'title'}
        self.assertEqual(self.told(own, axDescription='Online only', axDescriptionFrom='relatedElement'), ('As read', 'title'))


class WhatAFocusStyleDraws(unittest.TestCase):
    """A11-627: census.gov's cards show one arrow at rest and another on `:focus`, which is the one the fleet reads."""
    def card(self, drawn):
        """The names of a link holding a title and an arrow (U+FAF8), and of the link after it, once it has taken the focus showing `drawn`."""
        nodes = [dict(node(1, 'link', 'Data \ufaf8'), childrenIx=[2, 3]), node(2, 'staticText', 'Data', backendId=2), node(3, 'staticText', '\ufaf8'), dict(node(4, 'link', 'More \ufaf8'), childrenIx=[5]), node(5, 'staticText', '\ufaf8')]
        for n in nodes: n['nameFrom'] = 'contents'
        snap = predict.index_children({'nodes': nodes, 'focusIx': 1})
        return [n['name'] for n in predict.redrawn(snap, snap['nodes'][0], drawn)['nodes']]

    def test_the_character_shown_as_it_took_the_focus_is_the_one_said(self):
        self.assertEqual(self.card('\ufaf7'), ['Data \ufaf7', 'Data', '\ufaf7', 'More \ufaf8', '\ufaf8'])

    def names(self, drawn, *held):
        """The names once a link holding the static texts `held`, each (name, whether an element is behind it), has taken the focus showing `drawn`."""
        texts = [dict(node(i, 'staticText', name, **({'backendId': i} if real else {})), nameFrom='contents') for i, (name, real) in enumerate(held, 2)]
        nodes = [dict(node(1, 'link', ' '.join(name for name, _ in held)), childrenIx=[t['ix'] for t in texts], nameFrom='contents'), *texts]
        return [n['name'] for n in predict.redrawn(predict.index_children({'nodes': nodes, 'focusIx': 1}), nodes[0], drawn)['nodes']][1:]

    def test_a_character_of_the_pages_own_text_is_left_as_it_is(self):
        self.assertEqual(self.names('\ue001', ('\u4e2d', True), ('x', True)), ['\u4e2d', 'x'], 'a hidden icon is not taken for a real character')
        self.assertEqual(self.names('\u2197', ('\u2192', True), ('\u2192', False)), ['\u2192', '\u2192'], 'nor is the text changed with a drawn one like it')

    def test_a_character_the_pages_own_words_have_too_is_left_as_it_is_where_no_name_holds_both(self):
        """A card named by nothing: a sentence with an arrow in it, and an icon drawing the same arrow."""
        nodes = [dict(node(1, 'generic'), childrenIx=[2, 3]), dict(node(2, 'staticText', 'Step 1 \u2192 2', backendId=2), nameFrom='contents'), dict(node(3, 'staticText', '\u2192'), nameFrom='contents')]
        new = predict.redrawn(predict.index_children({'nodes': nodes, 'focusIx': 1}), nodes[0], '\u2197')
        self.assertEqual([n['name'] for n in new['nodes']][1:], ['Step 1 \u2192 2', '\u2192'])

    def test_a_name_the_author_gave_is_not_changed_by_what_is_drawn(self):
        nodes = [dict(node(1, 'link', 'Next \u2192'), childrenIx=[2], nameFrom='attribute'), dict(node(2, 'staticText', '\u2192'), nameFrom='contents')]
        new = predict.redrawn(predict.index_children({'nodes': nodes, 'focusIx': 1}), nodes[0], '\u2197')
        self.assertEqual([n['name'] for n in new['nodes']], ['Next \u2192', '\u2197'])

    def test_one_drawn_character_that_would_become_two_is_left_as_it_is(self):
        self.assertEqual(self.names('\u2192\u2197', ('\u2192', False), ('\u2192', False)), ['\u2192', '\u2192'])

    def test_a_tree_read_with_the_focus_on_the_node_has_what_it_shows(self):
        link = dict(node(1, 'link'), uid=7)
        for focus_ix, drawn in ((1, ''), (0, '\ufaf7')):
            snap = {'nodes': [node(0, 'rootWebArea'), link], 'focusIx': focus_ix}
            self.assertEqual(predict.drawn_on_focus(snap, link, {'drawn': '\ufaf7'}), drawn, focus_ix)

    def test_the_tree_stands_where_it_cannot_be_told_which_is_which(self):
        for drawn in ('', '\ufaf7\ufaf7', '\ufaf8'):
            self.assertEqual(self.card(drawn)[:3], ['Data \ufaf8', 'Data', '\ufaf8'], repr(drawn))


class AMoveTheBrowserToldOf(Moving):
    """The predictor, on the stand-in of test_focus_trees.py: what the document is told of the node that took the focus is what `focused_on` makes of the tree and the event."""
    def setUp(self):
        super().setUp()
        self.focused = []      # (name, offscreen) of the node that has the focus in the tree the buffer is given for each move

    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        if cause == 'focus':
            snap = self.predictor.doc.s.snap
            there = next(n for n in snap['nodes'] if n['ix'] == snap['focusIx'])
            self.focused.append((there['name'], bool(there['state'].get('offscreen'))))
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def read(self, t, *buttons, focus_ix=0):
        snap = tree_of(*buttons, focus_ix=focus_ix, t=t)
        self.predictor.on_snapshot(snap)

    def test_a_list_item_the_tree_read_with_no_name_is_told_with_the_name_the_browser_gave_it(self):
        self.read(1, button(1, ''))
        self.hear(focus(5, tag='li', names=['Featured Favourite this event'], backendNodeId=1, axName='Featured Favourite this event', axRole='listItem'))
        self.read(10, button(1, ''))
        stats = self.predictor.finish()
        self.assertEqual(self.focused, [('Featured Favourite this event', False)])
        self.assertEqual(self.moves, [(5, 'Featured Favourite this event', None)])      # what the record of the move says the node was called
        self.assertEqual(stats['lostEvents'], 0)

    def test_a_node_the_tree_named_is_told_with_its_own_name(self):
        self.read(1, button(1, 'Open'))
        self.hear(focus(5, tag='button', names=['Open'], backendNodeId=1, axName='Open', axRole='button'))
        self.read(10, button(1, 'Open'))
        self.predictor.finish()
        self.assertEqual(self.focused, [('Open', False)])

    def test_a_link_the_browser_could_not_scroll_to_is_told_off_the_screen_and_one_it_scrolled_to_is_not(self):
        off = {'offscreen': True}
        self.read(1, button(1, 'Far', state=off), button(2, 'Near', state=off))
        self.hear(focus(5, tag='button', names=['Far'], backendNodeId=1, axName='Far', axRole='button'))
        self.read(150, button(1, 'Far', state={**off, 'focused': True}), button(2, 'Near', state=off), focus_ix=1)      # the tree after the move: nothing was scrolled, and it is still off screen
        self.hear(focus(200, tag='button', names=['Near'], backendNodeId=2, axName='Near', axRole='button'))
        self.read(400, button(1, 'Far', state=off), button(2, 'Near', state={'focused': True}), focus_ix=2)      # the browser scrolled to it: the node is on the screen in the tree read after
        self.predictor.finish()
        self.assertEqual(self.focused, [('Far', True), ('Near', False)])

    def test_a_link_off_the_screen_in_a_tree_read_before_the_browser_could_scroll_to_it_is_on_the_screen(self):
        """healthcare.gov: a tree read 11 to 17 ms after the focus has the link off the screen, and the next one, 76 ms after, has it on."""
        off = {'offscreen': True}
        self.read(1, button(1, 'Far', state=off), button(2, 'Near', state=off))
        self.hear(focus(5, tag='button', names=['Far'], backendNodeId=1, axName='Far', axRole='button'))
        self.read(16, button(1, 'Far', state={**off, 'focused': True}), button(2, 'Near', state=off), focus_ix=1)      # read too soon to show the scroll
        self.read(81, button(1, 'Far', state={'focused': True}), button(2, 'Near', state=off), focus_ix=1)
        self.predictor.finish()
        self.assertEqual(self.focused, [('Far', False)])

    def test_a_move_after_one_that_waits_for_the_scroll_is_told_after_it(self):
        off = {'offscreen': True}
        self.read(1, button(1, 'Far', state=off), button(2, 'Near'))
        self.hear(focus(5, tag='button', names=['Far'], backendNodeId=1, axName='Far', axRole='button'))
        self.hear(focus(20, tag='button', names=['Near'], backendNodeId=2, axName='Near', axRole='button'))
        self.read(31, button(1, 'Far', state=off), button(2, 'Near', state={'focused': True}), focus_ix=2)
        self.assertEqual(self.focused, [])      # no tree has been read 100 ms after the move to Far: it waits for the scroll, and the move to Near does not go before it
        self.read(300, button(1, 'Far', state=off), button(2, 'Near', state={'focused': True}), focus_ix=2)
        self.predictor.finish()
        self.assertEqual([name for name, _ in self.focused], ['Far', 'Near'])

    def test_a_link_off_the_screen_that_no_tree_follows_is_told_on_the_screen_at_the_end(self):
        off = {'offscreen': True}
        self.read(1, button(1, 'Far', state=off))
        self.hear(focus(5, tag='button', names=['Far'], backendNodeId=1, axName='Far', axRole='button'))
        self.read(16, button(1, 'Far', state={**off, 'focused': True}), focus_ix=1)
        self.predictor.finish()
        self.assertEqual(self.focused, [('Far', False)])


class AMoveThatWaitsForTheScroll(Moving):
    """What waiting for the browser's scroll must not change: every move is told once and counted once, a page's events keep their order, and a page that leaves its address does not take the move with it."""
    OFF = {'offscreen': True}

    def setUp(self):
        super().setUp()
        self.order = []      # (cause, t) of what the document was told, in order

    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        self.order.append((cause, t))
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def read(self, t, *buttons, focus_ix=0, **extra):
        self.predictor.on_snapshot(dict(tree_of(*buttons, focus_ix=focus_ix, t=t), **extra))

    def far(self, t=5): return focus(t, tag='button', names=['Far'], backendNodeId=1, axName='Far', axRole='button')

    def test_a_move_is_counted_once_however_many_trees_it_waits_for(self):
        self.read(1, button(1, 'Far', state=self.OFF))
        self.hear(self.far())
        for t in (10, 20, 30, 40): self.read(t, button(1, 'Far', state={**self.OFF, 'focused': True}), focus_ix=1)
        self.assertEqual(self.predictor.finish()['focusEvents'], 1)

    def test_a_live_region_that_spoke_after_a_move_that_waits_is_told_after_it(self):
        self.read(1, button(1, 'Far', state=self.OFF))
        self.hear(self.far())
        self.hear({'e': 'live', 't': 10, 'text': 'Saved', 'politeness': 'polite', 'url': 'http://x/', 'pageUrl': 'http://x/'})
        self.read(31, button(1, 'Far', state={**self.OFF, 'focused': True}), focus_ix=1)
        self.predictor.finish()
        self.assertEqual([cause for cause, _ in self.order if cause in ('focus', 'live')], ['focus', 'live'])

    def test_a_move_that_waits_when_the_page_goes_to_another_address_is_told_there_and_then(self):
        self.read(1, button(1, 'Far', state=self.OFF))
        self.hear(self.far())
        gone = tree_of(button(1, 'Next'), t=50)
        gone['url'] = 'http://y/'; gone['nodes'][0]['docUrl'] = 'http://y/'; gone['nodes'][0]['uid'] = 77
        self.predictor.on_snapshot(gone)
        self.predictor.finish()
        self.assertEqual(self.moves, [(5, 'Far', None)])
        self.assertEqual(self.lost_events(), [])

    def test_the_name_the_browser_gave_the_focus_stays_where_a_later_tree_reads_it_with_none(self):
        self.read(1, button(1, ''))
        self.hear(focus(5, tag='li', names=['Fav'], backendNodeId=1, axName='Fav', axRole='listItem'))
        self.read(10, button(1, ''), focus_ix=1)      # read while it has the focus, with none: NVDA's focus object is named, and a tree that names it otherwise is a focus that moved
        page = next(iter(self.predictor.pages.values()))
        self.assertEqual([n['name'] for n in page.last['nodes'] if n['ix'] == 1], ['Fav'])
        self.read(20, button(1, ''), focus_ix=0)      # the focus has left it: the tree is as it was read
        self.assertEqual([n['name'] for n in page.last['nodes'] if n['ix'] == 1], [''])
        self.predictor.finish()


class TheNameOfTheFocusInALaterTree(unittest.TestCase):
    def test_a_focused_node_the_tree_read_with_none_is_named_and_no_other_is(self):
        snap = tree_of(button(1, ''), button(2, ''), button(3, 'Own'), focus_ix=1)
        named = predict.named_while_focused(snap, snap['nodes'][1]['uid'], 'Fav')
        self.assertEqual([n['name'] for n in named['nodes'][1:]], ['Fav', '', 'Own'])
        self.assertIs(predict.named_while_focused(snap, snap['nodes'][2]['uid'], 'Fav'), snap)      # the focus is not on it
        self.assertIs(predict.named_while_focused(snap, snap['nodes'][3]['uid'], 'Fav'), snap)      # named by the tree


class TheWaitForTheScroll(unittest.TestCase):
    def trees(self, link_off, *later):
        """A tree in force at the move (1), and the trees read at `later` ms."""
        return [tree_of(button(1, 'Link', state={'offscreen': True} if link_off else {}), t=t) for t in (1, *later)]

    def test_a_move_to_a_node_off_the_screen_waits_for_a_tree_read_a_scroll_after_it(self):
        trees = self.trees(True, 16)
        self.assertTrue(predict.waits_for_scroll(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_it_waits_no_longer_once_there_is_one(self):
        trees = self.trees(True, 16, 111)
        self.assertFalse(predict.waits_for_scroll(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_a_node_on_the_screen_has_nothing_to_wait_for(self):
        trees = self.trees(False, 16)
        self.assertFalse(predict.waits_for_scroll(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))

    def test_a_move_whose_element_the_event_does_not_name_has_nothing_to_wait_for(self):
        trees = self.trees(True, 16)
        self.assertFalse(predict.waits_for_scroll(trees, trees[0]['nodes'][1], {'t': 10}))

    def test_a_move_with_no_tree_in_force_has_nothing_to_wait_for(self):
        trees = self.trees(True, 16)[1:]
        self.assertFalse(predict.waits_for_scroll(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1}))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    """The recording is of sample-suite/tests/misses/round3-tab-stops.spec.ts, one worker. Its list items took the focus and handed it to their buttons 120 ms later, with no tree read in between (see its README)."""
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        cls.stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('round3-tab-stops.html')]      # what measure.passive_channels compares

    def test_a_list_item_is_named_by_its_content_where_the_tree_read_it_with_none(self):
        self.assertEqual(self.stops[1], 'level 1, Favourite this event Harbour College Lisbon, list item, focused, read only, 1 of 3')
        self.assertEqual(self.stops[4], 'Favourite this event Northern Institute Oslo, list item, focused, read only, 2 of 3, level 1')
        self.assertEqual(self.stops[7], 'Favourite this event Valley University Cardiff, list item, focused, read only, 3 of 3, level 1')

    def test_the_stops_a_list_item_hands_the_focus_to_are_as_they_were(self):
        self.assertEqual(self.stops[2:4], ['Favourite this event, button, focused', 'Harbour College, link, focused, linked'])

    def test_a_link_the_browser_scrolled_to_is_not_off_screen(self):
        self.assertEqual(self.stops[11:13], ['Scrolled to link one, link, focused, linked', 'Scrolled to link two, link, focused, linked'])

    def test_a_link_left_of_the_page_and_one_in_a_box_fixed_beyond_the_window_are_off_screen(self):
        self.assertEqual(self.stops[13:15], ['Skip back to the start, link, focused, linked, off screen, same page', 'Menu link, link, focused, linked, off screen'])

    def test_every_stop_of_the_test_is_told_once(self):
        self.assertEqual(len(self.stops), 16)
        self.assertEqual(self.stops[15], 'Last link, link, focused, linked')


if __name__ == '__main__':
    unittest.main()
