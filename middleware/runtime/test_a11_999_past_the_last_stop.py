"""A11-999: the Tab past a page's last stop. The fleet's Edge goes from the last control to the first with no stop between; Foresay's headless browser moves the focus to nothing, and the stop was told as the
document (A11-909). Where the element that had the focus is the last focusable node of the tree, the stop is the first
one: told from the next Tab's arrival there, or, with no arrival, from the tree read after the silent Tab.

The scenarios run real NVDA (as test_a11_797_tab_from_the_caret.py does), on small pages of our own (ADR 0021); the choice of the node is asked of `past_the_last_stop` alone."""
import unittest

from predictor.matching import past_the_last_stop
from predictor.off_screen import stays_off_screen
from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, lost, node, page, run, tab, told


def links():
    return (node(1, 'link', 'Skip to content', focusable=True), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Wind', focusable=True))


def from_node(ix, body, *after):
    """The browser's focus on node `ix`, then a Tab that no `focusin` answers and the tree read after it, with the focus on the document; then `after`. What is told after the stop on `ix`."""
    records = run(('snap', page(*body)), ('page', focusin(ix, 200)), ('snap', page(*body, focus=ix, t=300)), ('page', tab(400)), ('snap', page(*body, t=450)), *after, reportFocus=True)
    return told(records)[1:], lost(records)


def arrival(ix, body):
    """The next Tab, whose `focusin` is on node `ix`."""
    return ('page', tab(600)), ('page', focusin(ix, 601)), ('snap', page(*body, focus=ix, t=700))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheTabPastTheLastStop(unittest.TestCase):
    def test_it_is_told_as_the_first_stop(self):
        self.assertEqual(from_node(3, links()), ([(1, 'Skip to content, link')], []))

    def test_the_arrival_says_what_only_the_browsers_move_shows(self):
        """18501: a skip link left of the window is `off screen` once it has the focus, which the tree read after the silent Tab cannot say."""
        body = (node(1, 'link', 'Skip to content', focusable=True, state={'offscreen': True}), *links()[1:])
        records = run(('snap', page(*body)), ('page', focusin(3, 200)), ('snap', page(*body, focus=3, t=300)), ('page', tab(400)), ('snap', page(*body, t=450)),
                      ('page', tab(600)), ('page', focusin(1, 601)), ('snap', page(*body, focus=1, t=750)), reportFocus=True)
        self.assertEqual([r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus'][1:], ['Skip to content, link, focused, linked, off screen'])

    def test_a_key_other_than_tab_keeps_the_stop_on_the_document(self):
        """The document stop, with no utterance; the next Tab's arrival on the first is then a stop of its own, and none is lost."""
        body = links()
        self.assertEqual(from_node(3, body, ('page', tab(500, key='Escape')), *arrival(1, body)), ([(0, ''), (1, 'Skip to content, link')], []))

    def test_a_click_long_after_on_the_first_stop_is_a_move_of_its_own(self):
        body = links()
        stops, _ = from_node(3, body, ('page', tab(600)), ('snap', page(*body, t=650)), ('page', focusin(1, 9000)), ('snap', page(*body, focus=1, t=9100)))
        self.assertEqual([uid for uid, _ in stops], [1, 0, 1])

    def test_an_arrival_inside_a_closed_shadow_root_is_the_stop(self):
        body = links()
        shadowed = dict(focusin(1, 601), backendNodeId=99, focusTree={'nodes': [{'ix': 0, 'backendId': 99, 'role': 'genericContainer', 'childrenIx': [1], 'state': {}},
                                                                          {'ix': 1, 'backendId': 11, 'role': 'link', 'name': 'Skip to content', 'htmlTag': 'a', 'state': {'focused': True}}]})
        self.assertEqual(from_node(3, body, ('page', tab(600)), ('page', shadowed), ('snap', page(*body, focus=1, t=700))), ([(1, 'Skip to content, link')], []))

    def test_a_next_tab_that_brings_no_arrival_leaves_the_stop_told(self):
        body = links()
        self.assertEqual([uid for uid, _ in from_node(3, body, ('page', tab(600)), ('snap', page(*body, t=650)))[0]], [1, 0])

    def test_the_browsers_arrival_there_is_no_second_stop_and_nvdas_tab_does_not_go_on_to_the_next(self):
        body = links()
        self.assertEqual(from_node(3, body, *arrival(1, body)), ([(1, 'Skip to content, link')], []))

    def test_an_arrival_on_another_element_is_a_stop_of_its_own(self):
        """18654: the page takes the focus back into its dialog."""
        body = links()
        self.assertEqual(from_node(3, body, *arrival(2, body))[0], [(1, 'Skip to content, link'), (2, 'Tides, link')])

    def test_a_tab_from_an_element_with_more_after_it_is_a_stop_on_the_document(self):
        self.assertEqual([uid for uid, _ in from_node(2, links())[0]], [0])

    def test_shift_tab_does_not_wrap_forward(self):
        body = links()
        records = run(('snap', page(*body)), ('page', focusin(3, 200)), ('snap', page(*body, focus=3, t=300)), ('page', tab(400, shift=True)), ('snap', page(*body, t=450)), reportFocus=True)
        self.assertEqual([uid for uid, _ in told(records)][1:], [0])

    def test_where_nvda_has_a_focus_of_its_own_that_is_still_the_stop(self):
        """18515's shape (A11-942): a page that cancels Tab, where the node NVDA focused is the last one."""
        body = links()[:2]
        records = run(('snap', page(*body)), ('page', tab(200)), ('snap', page(*body, t=250)), ('page', tab(400)), ('snap', page(*body, t=450)), reportFocus=True)
        self.assertEqual([uid for uid, _ in told(records)], [2, 2])


def focusable(ix, name='Stop', role='link', **state): return {'ix': ix, 'uid': ix, 'role': role, 'name': name, 'state': {'focusable': True, **state}}
def snap(*nodes): return {'nodes': [focusable(0, 'Page', 'rootWebArea'), *nodes]}


class TheFirstStop(unittest.TestCase):
    def first(self, last, *nodes):
        found = past_the_last_stop(snap(*nodes), last)
        return None if found is None else found['uid']

    def test_it_is_the_first_focusable_node(self):
        self.assertEqual(self.first(3, {'ix': 1, 'uid': 1, 'role': 'link', 'name': 'Not focusable', 'state': {}}, focusable(2), focusable(3)), 2)

    def test_none_where_the_focused_element_is_not_the_last(self):
        self.assertIsNone(self.first(1, focusable(1), focusable(2)))

    def test_none_where_the_first_has_no_name(self):
        self.assertIsNone(self.first(2, focusable(1, ' '), focusable(2)))

    def test_none_where_the_first_is_no_control(self):
        """A `tabindex="-1"` skip target, or an article NVDA says nothing on as it takes the focus."""
        for role in ('main', 'article', 'tab'): self.assertIsNone(self.first(2, focusable(1, role=role), focusable(2)))

    def test_none_where_the_page_has_one_stop_or_none(self):
        self.assertIsNone(self.first(1, focusable(1)))
        self.assertIsNone(self.first(0))

    def test_a_frames_document_and_an_invisible_node_are_neither_first_nor_last(self):
        self.assertEqual(self.first(4, focusable(1, role='rootWebArea'), focusable(2, invisible=True), focusable(3), focusable(4), focusable(5, invisible=True), focusable(6, role='rootWebArea')), 3)


def scrolled_back(left, left_after=None):
    """Two trees of a page scrolled back to its top as node 1, a link at `left`, takes the focus; the footer leaves the screen."""
    def tree(t, page_y, x, footer_off):
        link = {'ix': 1, 'uid': 1, 'role': 'link', 'state': {'offscreen': True}, 'location': {'left': x, 'top': 0, 'width': 145, 'height': 18}}
        return {'t': t, 'ms': 5, 'viewport': {'pageX': 0, 'pageY': page_y}, 'nodes': [link, {'ix': 2, 'uid': 2, 'role': 'contentInfo', 'state': {'offscreen': footer_off}}]}
    after = left if left_after is None else left_after
    return [tree(0, 3000, left, False), tree(300, 0, after, True), tree(400, 0, after, True)]      # two after: the scroll has come to rest


class ALinkLeftOfThePage(unittest.TestCase):
    def stays(self, *lefts): return stays_off_screen(scrolled_back(*lefts), {'uid': 1}, {'t': 100})

    def test_it_stays_off_screen_though_the_page_scrolled(self):
        self.assertTrue(self.stays(-15984))

    def test_one_that_moved_as_it_took_the_focus_does_not(self):
        self.assertFalse(self.stays(-15984, -500))

    def test_one_that_reaches_into_the_page_does_not(self):
        self.assertFalse(self.stays(-100))


if __name__ == '__main__': unittest.main()
