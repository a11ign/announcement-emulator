"""A11-1222. Where NVDA's Control+End lands. It goes to the last line of the buffer as it stands, and scrolls after that (cursorManager.py `script_bottomOfDocument`). The graphics' walk presses it with the page at its top, where a
control the page shows only once it is scrolled is not there: the walk starts in the footer, and says the first graphic without the footer's own words (18513, 18634). The trees are the tests' own."""
import sys, types, unittest
from unittest import mock

import node_facts, sweeper
from predictor.predictor import Predictor
from predictor.scrolling import last_that_says_something, shown_after_the_end, shown_only_by_a_scroll, with_what_scrolling_shows
from test_a11_1004_from_the_top import BAR_LINK, DEPTH, FAR, MENU, TITLE, element, page
from test_node_loss import StandInNvda

TO_THE_TOP = element(20, 'button', 700, window=True)      # drawn only while the page is scrolled, after everything
EMPTY_BOX = dict(element(21, 'image', 2100), role='genericContainer', name=' ')      # says nothing


def marked(tree, uid, **keys):
    """`tree` with `keys` on its node `uid`."""
    return dict(tree, nodes=[dict(node, **keys) if node['uid'] == uid else node for node in tree['nodes']])


def after_the_end(top, low):
    top, low = page(0, *top), page(DEPTH, *low)
    walked = with_what_scrolling_shows(top, low)
    return shown_after_the_end(top, walked, shown_only_by_a_scroll(top, low, walked))


class WhatControlEndDoesNotMeet(unittest.TestCase):
    def test_a_button_the_page_shows_only_while_it_is_scrolled(self):
        self.assertEqual(after_the_end((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP)), [20])

    def test_nothing_where_the_scroll_shows_nothing(self):
        self.assertEqual(after_the_end((TITLE, MENU, FAR), (TITLE, MENU, FAR)), [])

    def test_nothing_where_the_first_element_is_fixed_in_the_window(self):
        """Control+Home scrolls nothing then, and the page stays as the walk before had it."""
        banner = element(7, 'paragraph', 100, window=True)
        self.assertEqual(after_the_end((banner, TITLE, FAR), (banner, TITLE, FAR, TO_THE_TOP)), [])

    def test_nothing_where_the_walk_of_the_frames_scrolled_the_page_again(self):
        near, far, unplaced = element(22, 'iframe', 60), element(22, 'iframe', 2050), element(22, 'iframe', None)
        self.assertEqual(after_the_end((TITLE, near, FAR), (TITLE, near, FAR, TO_THE_TOP)), [20])
        self.assertEqual(after_the_end((TITLE, FAR, far), (TITLE, FAR, far, TO_THE_TOP)), [])
        self.assertEqual(after_the_end((TITLE, FAR, unplaced), (TITLE, FAR, unplaced, TO_THE_TOP)), [])


class TheTreeThatIsWalked(StandInNvda):
    def walked(self, top, low, **of_the_button):
        predictor = Predictor(lambda record: None)
        for t, (depth, elements) in enumerate(((0, top), (DEPTH // 2, low), (DEPTH, low), (0, top)), 1): predictor.on_snapshot(dict(marked(page(depth, *elements), 20, **of_the_button), t=t * 1000))
        held = predictor.pages[1]
        return predictor.walked_for(held, held.state['snap'], 'load')

    def test_names_what_control_end_does_not_meet(self):
        self.assertEqual(self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP))['shownAfterTheEnd'], [20])

    def test_has_no_such_key_where_there_is_nothing(self):
        self.assertNotIn('shownAfterTheEnd', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR)))

class TheGraphicsWalk(unittest.TestCase):
    """The walks are stand-ins of NVDA's: Control+End lands on the last thing of the tree they are given, the button where it is there, and the walk back from it hears the graphics before it, the first with the footer's words
    unless the walk starts in the footer. It starts outside it at the button, and on the blank line of a footer's holder that NVDA wrote no text in. The walk that follows hears the button, which the walk back began on."""
    def graphics(self, forward, kind='graphic', **keys):
        def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
            nodes = walker.snap['nodes']
            names = [n['name'] for n in nodes if n['role'] == 'image'][::-1]
            button = any(n['uid'] == 20 for n in nodes)
            if button or any(n.get(node_facts.RENDERED_WITHOUT_TEXT) for n in nodes): names[0] = f'content info landmark, {names[0]}'
            return {sweeper.WALK_LISTS[kind]: names + ['Back to top'] * button}, [{'type': kind, 'forward': forward, 'prevStop': 'exhausted', 'nextStop': 'exhausted'}]
        modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                                        sweep=types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[]), structure_sweep=structure_sweep,
                                                                    anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'end')))
        tree = page(0, TITLE, element(23, 'image', 2000, 'Seal'), element(24, 'image', 2020, 'Crest'), TO_THE_TOP)
        with mock.patch.object(sweeper, 'SweepSession', lambda snap: types.SimpleNamespace(snap=snap, refused=[])):
            return sweeper.sweep_snapshot({**tree, **keys}, modules)['lists'][sweeper.WALK_LISTS[kind]]

    def test_starts_at_the_button_where_control_end_meets_it(self):
        self.assertEqual(self.graphics('tail'), ['content info landmark, Crest', 'Seal', 'Back to top'])

    def test_starts_in_the_footer_where_the_button_is_not_there_yet_whichever_walk_follows(self):
        """18513: the walk that followed started over at the top, and the walk back is made before that is chosen. What the walk that follows alone hears is told last."""
        for forward in ('tail', 'fromTop', 'fromHere'):
            self.assertEqual(self.graphics(forward, shownAfterTheEnd=[20]), ['Crest', 'Seal', 'Back to top'], forward)

    def test_starts_from_the_blank_line_nvda_has_at_the_top_whichever_walk_follows(self):
        for forward in ('tail', 'fromTop', 'fromHere'):
            self.assertEqual(self.graphics(forward, shownAfterTheEnd=[20], renderedWithoutTextAtTop=[1]), ['content info landmark, Crest', 'Seal', 'Back to top'], forward)

    def test_starts_from_the_blank_line_where_nothing_is_left_out(self):
        self.assertEqual(self.graphics('fromTop', renderedWithoutTextAtTop=[1]), ['content info landmark, Crest', 'Seal', 'Back to top'])

    def test_of_another_kind_than_the_graphics_is_left_as_it_was(self):
        self.assertEqual(self.graphics('fromTop', kind='link', shownAfterTheEnd=[20], renderedWithoutTextAtTop=[1]), ['content info landmark, Crest', 'Seal', 'Back to top'])


class AfterEverything(unittest.TestCase):
    def test_an_empty_box_that_takes_a_click_says_something(self):
        """18513, and `click.html`: NVDA gives it a line (gecko_ia2.cpp:1308-1326). A plain one it does not."""
        tree = page(0, TITLE, FAR, EMPTY_BOX)
        box = next(node for node in tree['nodes'] if node['uid'] == 21)
        before, plain = box['ix'] - 1, last_that_says_something(tree['nodes'])
        self.assertLessEqual(plain, before)
        for said in ({'defaultActionVerb': 'click'}, {'state': {'focusable': True}}, {'description': 'Opens the menu'}):
            self.assertEqual(last_that_says_something(marked(tree, 21, **said)['nodes']), box['ix'], said)
        self.assertEqual(last_that_says_something(marked(tree, 21, defaultActionVerb='clickAncestor')['nodes']), plain)

    def test_a_part_before_a_box_that_says_nothing_is_after_everything(self):
        """18129: the page's last box is empty, and its link to the top is drawn before it."""
        merged = with_what_scrolling_shows(page(0, TITLE, FAR, EMPTY_BOX), page(DEPTH, TITLE, FAR, element(8, 'link', 2080), EMPTY_BOX))
        self.assertIn(8, [n['uid'] for n in merged['nodes']])

    def test_a_part_before_something_that_speaks_is_not(self):
        top = page(0, TITLE, FAR, MENU)
        self.assertIs(with_what_scrolling_shows(top, page(DEPTH, TITLE, FAR, element(8, 'link', 2080), MENU)), top)

    def test_a_part_in_a_box_that_says_nothing_is(self):
        """As 18129 has it: the box is there at the top of the page, and the link in it is not."""
        top, low = page(0, TITLE, FAR, EMPTY_BOX), page(DEPTH, TITLE, FAR, EMPTY_BOX, element(8, 'link', 2080))
        low['nodes'][0]['childrenIx'].remove(10); low['nodes'][7]['childrenIx'].append(10)
        self.assertIn(8, [n['uid'] for n in with_what_scrolling_shows(top, low)['nodes']])

    def test_the_last_that_says_something_is_not_a_box_of_blanks(self):
        nodes = page(0, TITLE, FAR, EMPTY_BOX)['nodes']
        self.assertEqual(nodes[last_that_says_something(nodes)]['uid'], 803)      # the link's own line of text
        self.assertEqual(last_that_says_something([dict(node, role='genericContainer', name='') for node in nodes]), 0)


if __name__ == '__main__': unittest.main()
