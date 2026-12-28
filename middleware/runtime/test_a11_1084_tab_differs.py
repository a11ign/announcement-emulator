"""A11-1084: where NVDA's Tab lands on another element than the browser's own Tab did (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2), the runtime notes both at that key.

The test's browser is not moved. Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import unittest

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, page, run, skip_then_links, tab
from test_a11_942_boxes_state import cancelled_tabs


def differences(browser_focus_after_tab):
    """The notes of one Tab on a freshly loaded page, whose browser focuses the node `browser_focus_after_tab` while NVDA's caret is on the first link."""
    body = skip_then_links()
    records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(browser_focus_after_tab, 201)), ('snap', page(*body, focus=browser_focus_after_tab, t=250)))
    return notes(records)


def notes(records): return [(r['t'], r['nvda']['name'], r['browser'] and r['browser']['name']) for r in records if r['kind'] == 'tab-differs']


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TabThatDiffers(unittest.TestCase):
    def test_both_elements_are_named_at_the_key(self):      # in a user's run: no `report_focus`
        self.assertEqual(differences(1), [(201, 'Tides', 'Skip to content')])

    def test_no_note_where_both_land_on_one_element(self):
        self.assertEqual(differences(2), [])

    def test_a_cancelled_tab_that_moves_no_focus_is_noted_once(self):
        """Three Tabs the page cancels. NVDA takes over the first alone: its focus is then on its target, and the next are sent to the page."""
        _, feed = cancelled_tabs()
        for report_focus in (False, True):
            with self.subTest(report_focus=report_focus): self.assertEqual(notes(run(*feed, reportFocus=report_focus)), [(200, 'Tides', None)])

    def test_no_note_that_the_focus_stayed_where_a_tree_shows_it_moved(self):
        """No `focusin` answers the Tab, as where a frame nothing listens in takes the focus, but the tree read after it has the focus on a link."""
        body = skip_then_links()
        self.assertEqual(notes(run(('snap', page(*body)), ('page', tab(200)), ('snap', page(*body, focus=3, t=250)))), [])

    def test_no_note_after_the_focus_went_back_to_the_document(self):
        """A banner's button has the focus and a script takes it away. NVDA's caret was last moved by the focus, and a document gaining it moves no caret (`event_gainFocus`, browseMode.py:2243), so NVDA sends the Tab to the
        browser (`_tabOverride`, 2132)."""
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', focusin(3, 150)), ('snap', page(*body, focus=3, t=170)), ('snap', page(*body, t=190)),
                      ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=250)))
        self.assertEqual(notes(records), [])


if __name__ == '__main__': unittest.main()
