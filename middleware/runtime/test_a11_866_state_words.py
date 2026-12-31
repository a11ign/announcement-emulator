"""A11-866: a link whose `href` is written empty is `visited`. Blink counts it as visited without asking the browser's history, so it is so on a fleet box whose history was just cleared, and NVDA says the word.
A link to the same address written any other way is visited only by history, which the converter does not have: the runtime keeps its own account and marks the tree after (visited_links.py, A11-1164).

A button that was off the screen as the focus reached it is told after the page has scrolled to it, and is restricted as it was when the focus moved, not as the later tree has it."""
import types, unittest

from test_a11_845_live_off import convert, element
from predictor import as_at_focus
from predictor.predictor import Predictor


def link(href=None, tag='a', role='link', **properties):
    """The converted node of one element with a role and, unless `href` is None, that `href`."""
    attrs = {} if href is None else {'href': href}
    return convert(element(0, role, tag, attrs, name='Panel', **properties))[1]


class VisitedFromAnEmptyHref(unittest.TestCase):
    def test_a_link_with_an_empty_href_is_visited(self):
        for tag in ('a', 'area'):
            self.assertIs(link('', tag, url='http://x/')['state'].get('visited'), True, tag)

    def test_a_link_to_the_same_address_written_in_another_way_is_not(self):
        for href in ('/', 'http://x/', '#', '#main', '?q=1', ' ', 'other'):
            self.assertNotIn('visited', link(href, url='http://x/')['state'], href)

    def test_an_anchor_with_no_href_is_not(self):
        self.assertNotIn('visited', link()['state'])

    def test_what_is_not_a_link_is_not(self):
        self.assertNotIn('visited', link('', role='button')['state'])
        self.assertNotIn('visited', link('', tag='div')['state'])


def button_tree(t, restriction=None, offscreen=False):
    """A tree read at `t` with one button (uid 1), and that button."""
    node = {'uid': 1, 'ix': 1, 'role': 'button', 'name': 'Forward', 'state': {'offscreen': True} if offscreen else {}, **({'restriction': restriction} if restriction else {})}
    return {'t': t, 'ms': 1, 'focusIx': 0, '_index': {}, 'nodes': [{'uid': 0, 'ix': 0, 'role': 'rootWebArea'}, node]}


FOCUS = {'t': 100, 'backendNodeId': 1}


def told(before, after, event=FOCUS):
    """(the tree and the node) that tell a focus move made between the reads of `before` and `after`."""
    return as_at_focus.not_yet_shut([before, after], after, after['nodes'][1], event)


class ShutAfterTheFocus(unittest.TestCase):
    def test_a_button_shut_after_it_was_scrolled_to_is_told_as_it_was(self):
        after = button_tree(200, 'disabled')
        snap, node = told(button_tree(0, offscreen=True), after)
        self.assertNotIn('restriction', node)
        self.assertIs(snap['nodes'][1], node)
        self.assertEqual(after['nodes'][1]['restriction'], 'disabled')      # the tree the predictor keeps is left as it was read

    def test_a_button_opened_after_the_move_is_told_as_the_answering_tree_has_it(self):
        self.assertNotIn('restriction', told(button_tree(0, 'disabled', offscreen=True), button_tree(200))[1])

    def test_a_button_shut_before_the_move_is_told_shut(self):
        self.assertEqual(told(button_tree(0, 'disabled', offscreen=True), button_tree(200, 'disabled'))[1]['restriction'], 'disabled')

    def test_a_button_on_the_screen_is_told_from_the_tree_that_answers(self):
        self.assertEqual(told(button_tree(0), button_tree(200, 'disabled'))[1]['restriction'], 'disabled')

    def test_a_move_that_names_no_dom_node_waits_for_no_scroll_and_is_left_alone(self):
        self.assertEqual(told(button_tree(0, offscreen=True), button_tree(200, 'disabled'), event={'t': 100})[1]['restriction'], 'disabled')

    def test_with_no_tree_before_the_move_the_answering_tree_stands(self):
        after = button_tree(200, 'disabled')
        self.assertIs(as_at_focus.not_yet_shut([after], after, after['nodes'][1], FOCUS)[1], after['nodes'][1])


def spoken(before, after, judged_at=FOCUS):
    """What `move_focus` hands to NVDA for a Tab target that the browser's focus never reached (`judged_at`): the node it reads, and the earlier tree it says it spoke from."""
    heard = {}
    page = types.SimpleNamespace(trees=[before, after], last=after, window=None)

    def speak(cause, t, page, node, action, **said): heard.update(said, read=heard['trees'][0]['nodes'][1])

    stub = types.SimpleNamespace(stats={}, report_focus=False, moves_heard=[], document_for=lambda *a: None, node_info=dict, speak=speak,
                                 read_from=lambda snap: heard.setdefault('trees', []).append(snap))
    stub.read_the_focus = types.MethodType(Predictor.read_the_focus, stub)
    Predictor.move_focus(stub, page, after, after['nodes'][1], 100, judged_at=judged_at)
    return heard


class ToldThroughAMove(unittest.TestCase):
    def test_nvda_reads_the_button_as_it_was_and_the_record_names_no_earlier_tree(self):
        heard = spoken(button_tree(0, offscreen=True), button_tree(200, 'disabled'))
        self.assertNotIn('restriction', heard['read'])
        self.assertIsNone(heard['tree_at'])      # it was told from the newest tree


if __name__ == '__main__': unittest.main()
