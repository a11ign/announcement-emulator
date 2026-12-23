"""A11-809 step 3: what Foresay says of the page it read. Every page here is made for the test."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict
from test_focus_trees import Moving
from test_lost_events import focus, key, page_tree
from test_node_loss import node as page_node


def node(ix, role, name=None, kids=(), name_from='none', display=None, **state):
    return {'ix': ix, 'uid': 100 + ix, 'role': role, 'name': name, 'nameFrom': name_from, 'childrenIx': list(kids), 'state': state, **({} if display is None else {'display': display})}


def tree(*nodes): return predict.index_children({'nodes': list(nodes), 'focusIx': 0})


# the browser asked after the focus had moved on: the element was found, and it had no name by then
LATE = {'e': 'focusin', 'axName': '', 'axRole': 'listItem'}


class NamedFromContentsAfterTheFocusMovedOn(unittest.TestCase):
    """Blink names a focusable list item from what it holds only while it has the focus. Where the browser was asked too late, the name is made of the tree."""

    def test_a_list_item_is_named_by_the_name_its_part_was_given(self):
        snap = tree(node(0, 'listItem', kids=[1], focusable=True), node(1, 'genericContainer', 'Second shelf, 2 of 7', [2], 'attribute', 'block'), node(2, 'staticText', 'Second shelf', name_from='contents'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Second shelf, 2 of 7')

    def test_the_text_of_blocks_is_set_apart_and_that_of_a_line_is_not(self):
        snap = tree(node(0, 'listItem', kids=[1, 4], focusable=True), node(1, 'genericContainer', kids=[2, 3], display='block'), node(2, 'staticText', 'Read '), node(3, 'staticText', 'more'),
                    node(4, 'genericContainer', kids=[5], display='block'), node(5, 'staticText', 'Each week.'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Read more Each week.')

    def test_what_the_item_hides_and_its_line_boxes_are_no_part_of_the_name(self):
        hidden = node(2, 'staticText', 'secret', invisible=True)
        snap = tree(node(0, 'listItem', kids=[1, 2], focusable=True), node(1, 'staticText', 'Shown', [3]), hidden, node(3, 'inlineTextBox', 'Shown'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Shown')

    def test_the_browsers_prompt_for_an_image_the_page_did_not_name_is_no_part_of_it(self):
        image = dict(node(2, 'image', 'To get missing image descriptions, open the context menu.', name_from='attribute'), unnamedImage=True)
        snap = tree(node(0, 'listItem', kids=[1, 2], focusable=True), node(1, 'staticText', 'Shown'), image)
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Shown')

    def test_a_control_is_said_by_its_value_a_break_is_a_space_and_a_marker_is_left_out(self):
        field = dict(node(3, 'textField', 'Quantity', name_from='attribute'), value='2')
        snap = tree(node(0, 'listItem', kids=[1, 2, 4, 3], focusable=True), node(1, 'listMarker', '\u2022 '), node(2, 'staticText', 'Line one'), node(4, 'lineBreak', '\n'), field)
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Line one 2')

    def test_a_title_names_a_part_only_where_it_holds_no_text(self):
        snap = tree(node(0, 'listItem', kids=[1, 3], focusable=True), node(1, 'genericContainer', 'More info', [2], 'title'), node(2, 'staticText', 'Price '), node(3, 'genericContainer', 'Tip', name_from='title'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Price Tip')

    def test_what_an_article_or_a_landmark_holds_is_left_out(self):
        for role in ('article', 'navigation', 'group'):
            snap = tree(node(0, 'listItem', kids=[1, 2], focusable=True), node(1, 'staticText', 'Lead'), node(2, role, kids=[3]), node(3, 'staticText', 'Inner'))
            self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Lead', role)

    def test_an_item_that_holds_only_an_article_has_no_name(self):
        snap = tree(node(0, 'listItem', kids=[1], focusable=True), node(1, 'article', kids=[2], display='block'), node(2, 'staticText', 'Words'))
        self.assertIsNone(predict.named_on_focus(snap, snap['nodes'][0], LATE))

    def test_no_name_is_made_where_the_browser_would_give_none(self):
        item = node(0, 'listItem', kids=[1], focusable=True); text = node(1, 'staticText', 'Words')
        self.assertIsNone(predict.named_on_focus(tree(item, text), item, {'e': 'focusin'}))      # the browser was not asked
        for role, focusable in (('listItem', False), ('button', True), ('genericContainer', False)):
            other = node(0, role, kids=[1], focusable=focusable)
            self.assertIsNone(predict.named_on_focus(tree(other, text), other, LATE), (role, focusable))
        empty = node(0, 'listItem', focusable=True)
        self.assertIsNone(predict.named_on_focus(tree(empty), empty, LATE))


class ANumberFieldTabbedPastBeforeItWasRead(Moving):
    """P07: Tab selects a number field's value (NVDA: "selected 1"). The test presses the next Tab before the tree is read, so no tree has the field focused and none holds its selection."""
    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        if cause == 'focus':
            snap = self.predictor.doc.s.snap
            field = next(n for n in snap['nodes'] if n['ix'] == snap['focusIx'])
            self.told = (field.get('textSelStart'), field.get('textSelEnd'))
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def see(self, t, value, input_type):
        snap = page_tree(t)
        snap['nodes'].append(dict(page_node(7, 'spinButton', 'Quantity', backendId=7, htmlTag='input'), inputType=input_type, value=value, textSelStart=0, textSelEnd=0))
        snap['nodes'][0]['childrenIx'].append(7)
        self.predictor.on_snapshot(snap)

    def number_focus(self, t): return focus(t, tag='input', names=['Quantity'], backendNodeId=7, axName='Quantity', axRole='spinButton')

    def told_after(self, *events, value='12', input_type='number'):
        """The selection the field is told with, where the page sends `events` between the tree before them and one read at 1400."""
        self.see(1, value, input_type)
        self.hear(*events)
        self.see(1400, value, input_type)
        self.predictor.finish()
        return self.told

    def tabbed(self, **field): return self.told_after(key(4, name='Tab'), self.number_focus(5), **field)

    def test_the_value_is_selected(self):
        self.assertEqual(self.tabbed(), (0, 2))

    def test_shift_tab_selects_it_too(self):
        self.assertEqual(self.told_after(key(4, name='Tab', shift=True), self.number_focus(5)), (0, 2))

    def test_a_focus_that_no_tab_made_selects_nothing(self):
        self.assertEqual(self.told_after(self.number_focus(5)), (0, 0))

    def test_a_focus_long_after_the_tab_is_not_the_tabs(self):
        self.assertEqual(self.told_after(key(4, name='Tab'), self.number_focus(900)), (0, 0))

    def test_a_value_said_in_words_is_left_alone(self):
        self.assertEqual(self.tabbed(value='two guests'), (0, 0))

    def test_an_empty_field_has_nothing_to_select(self):
        self.assertEqual(self.tabbed(value=''), (0, 0))

    def test_a_spin_button_that_is_no_number_field_is_left_alone(self):
        self.assertEqual(self.tabbed(input_type=''), (0, 0))

    def test_a_key_after_the_tab_moved_the_focus_and_not_the_tab(self):
        self.assertEqual(self.told_after(key(4, name='Tab'), key(60, name='Enter'), self.number_focus(100)), (0, 0))

    def test_a_second_focus_after_the_tab_is_not_the_tabs(self):
        """A click, or a handler on the Tab's own stop that sends the focus on."""
        self.assertEqual(self.told_after(key(4, name='Tab'), focus(5, tag='button'), self.number_focus(100)), (0, 0))

    def test_an_arrow_that_changed_the_value_before_the_tree_was_read_leaves_it_alone(self):
        self.assertEqual(self.told_after(key(4, name='Tab'), self.number_focus(5), key(50, name='ArrowUp')), (0, 0))

    def test_a_tab_with_control_or_alt_moves_no_focus(self):
        for modifier in ('ctrl', 'alt', 'meta'):
            with self.subTest(modifier):
                self.setUp()
                self.assertEqual(self.told_after(key(4, name='Tab', **{modifier: True}), self.number_focus(5)), (0, 0))


if __name__ == '__main__': unittest.main()
