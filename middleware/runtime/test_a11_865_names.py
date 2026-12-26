"""A11-865: a focused section is named from what it holds, as Blink names it only while it has the focus, where the browser was asked for the name after the focus had moved on. Every page here is made for the test."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor import names
from test_a11_809_predicted import LATE, node, tree


def named(role, html_tag=None, holds=('button', 'Play'), **state):
    """The name made for a `role` node that holds one part, `(role, name)`."""
    section = dict(node(0, role, kids=[1], **state), **({'htmlTag': html_tag} if html_tag else {}))
    part = node(1, holds[0], holds[1], name_from='contents')
    return names.named_on_focus(tree(section, part), section, LATE)


class ASectionNamedAfterTheFocusMovedOn(unittest.TestCase):
    def test_a_focusable_section_is_named_from_what_it_holds(self):
        for role in ('genericContainer', 'section'):
            self.assertEqual(named(role, focusable=True), 'Play', role)

    def test_a_section_that_cannot_take_the_focus_has_no_name(self):
        self.assertIsNone(named('genericContainer'))

    def test_a_section_that_is_typed_into_has_no_name(self):
        self.assertIsNone(named('genericContainer', focusable=True, editable=True))

    def test_the_body_and_the_root_of_a_page_have_no_name(self):
        for tag in ('body', 'html'):
            self.assertIsNone(named('genericContainer', tag, focusable=True), tag)

    def test_a_section_that_holds_nothing_to_say_has_no_name(self):
        self.assertIsNone(named('genericContainer', holds=('genericContainer', None), focusable=True))

    def test_a_role_blink_does_not_name_so_has_no_name(self):
        for role in ('button', 'group', 'article'):
            self.assertIsNone(named(role, focusable=True), role)


if __name__ == '__main__': unittest.main()
