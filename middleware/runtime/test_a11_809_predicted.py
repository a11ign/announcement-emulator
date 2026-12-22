"""A11-809 step 3: what Foresay says of the page it read. Every page here is made for the test."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict


def node(ix, role, name=None, kids=(), name_from='none', display=None, **state):
    return {'ix': ix, 'uid': 100 + ix, 'role': role, 'name': name, 'nameFrom': name_from, 'childrenIx': list(kids), 'state': state, **({} if display is None else {'display': display})}


def tree(*nodes): return predict.index_children({'nodes': list(nodes), 'focusIx': 0})


# the browser asked after the focus had moved on: the element was found, and it had no name by then
LATE = {'e': 'focusin', 'axName': '', 'axRole': 'listItem'}


class NamedFromContentsAfterTheFocusMovedOn(unittest.TestCase):
    """Blink names a focusable list item or section from what it holds only while it has the focus. Where the browser was asked too late, the name is made of the tree."""

    def test_a_list_item_is_named_by_the_name_its_part_was_given(self):
        snap = tree(node(0, 'listItem', kids=[1], focusable=True), node(1, 'genericContainer', 'Our Kits, 4 of 7', [2], 'attribute', 'block'), node(2, 'staticText', 'Our Kits', name_from='contents'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Our Kits, 4 of 7')

    def test_the_text_of_blocks_is_set_apart_and_that_of_a_line_is_not(self):
        snap = tree(node(0, 'listItem', kids=[1, 4], focusable=True), node(1, 'genericContainer', kids=[2, 3], display='block'), node(2, 'staticText', 'Read '), node(3, 'staticText', 'more'),
                    node(4, 'genericContainer', kids=[5], display='block'), node(5, 'staticText', 'Each week.'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Read more Each week.')

    def test_what_the_item_hides_and_its_line_boxes_are_no_part_of_the_name(self):
        hidden = node(2, 'staticText', 'secret', invisible=True)
        snap = tree(node(0, 'genericContainer', kids=[1, 2], focusable=True), node(1, 'staticText', 'Shown', [3]), hidden, node(3, 'inlineTextBox', 'Shown'))
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Shown')

    def test_the_browsers_prompt_for_an_image_the_page_did_not_name_is_no_part_of_it(self):
        image = dict(node(2, 'image', 'To get missing image descriptions, open the context menu.', name_from='attribute'), unnamedImage=True)
        snap = tree(node(0, 'listItem', kids=[1, 2], focusable=True), node(1, 'staticText', 'Shown'), image)
        self.assertEqual(predict.named_on_focus(snap, snap['nodes'][0], LATE), 'Shown')

    def test_no_name_is_made_where_the_browser_would_give_none(self):
        item = node(0, 'listItem', kids=[1], focusable=True); text = node(1, 'staticText', 'Words')
        self.assertIsNone(predict.named_on_focus(tree(item, text), item, {'e': 'focusin'}))      # the browser was not asked
        for role, focusable in (('listItem', False), ('button', True)):
            other = node(0, role, kids=[1], focusable=focusable)
            self.assertIsNone(predict.named_on_focus(tree(other, text), other, LATE), (role, focusable))
        empty = node(0, 'listItem', focusable=True)
        self.assertIsNone(predict.named_on_focus(tree(empty), empty, LATE))


if __name__ == '__main__': unittest.main()
