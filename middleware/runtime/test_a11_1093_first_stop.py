"""A11-1093: a stop NVDA reached by its own Tab is told as `setFocus()` leaves the element, not as the browser's later Tab does.

After Control+Home NVDA's Tab focuses the node after its caret itself (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2), and Chromium's focus action is `element->Focus(FocusParams(kUserGesture))`
(ax_node_object.cc `OnNativeFocusAction`, 159.0.8154.6): the selection is restored (`kRestore`), where a Tab resets it and so selects a field's text (html_input_element.cc `UpdateSelectionOnFocus`). The test's
browser is not moved, so the stop can be answered from a tree read after the browser's own next Tab reached the element: that arrival lends the stop nothing.

Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import unittest

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, node, page, run, tab, told


def top_link(): return node(1, 'link', 'Top of the page', focusable=True)


def field(**extra): return node(2, 'textField', 'Crate', focusable=True, value='parser', state={'editable': True}, **extra)


def answered_late(body, arrived):
    """The first stop's words on a page whose first Tab the browser takes to its top link, where no tree answers that move until the browser's second Tab has reached the element: `arrived` is `body` as that tree has it."""
    records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('page', tab(300)), ('page', focusin(2, 301)), ('snap', page(*arrived, focus=2, t=350)))
    return [words for ix, words in told(records) if ix == 2]


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheStopNvdasTabReached(unittest.TestCase):
    def test_a_fields_text_is_not_selected_by_it(self):
        """18151: `parser`, where a Tab of the browser's says `selected parser`."""
        said = answered_late((top_link(), field()), (top_link(), field(textSelStart=0, textSelEnd=6)))
        self.assertEqual(said, ['Crate, edit, parser'])

    def test_a_description_the_browsers_arrival_gave_is_not_said(self):
        """18180."""
        link = node(2, 'link', 'Handbook', focusable=True)
        described = node(2, 'link', 'Handbook', focusable=True, description='opens the handbook', descriptionFrom='ariaDescribedBy')
        self.assertEqual(answered_late((top_link(), link), (top_link(), described)), ['Handbook, link'])


if __name__ == '__main__': unittest.main()
