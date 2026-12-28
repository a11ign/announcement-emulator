"""A11-1084: where NVDA's Tab lands on another element than the browser's own Tab did (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2), the runtime notes both at that key.

The test's browser is not moved. Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import unittest

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, page, run, skip_then_links, tab


def differences(browser_focus_after_tab):
    """The notes of one Tab on a freshly loaded page, whose browser focuses the node `browser_focus_after_tab` while NVDA's caret is on the first link."""
    body = skip_then_links()
    records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(browser_focus_after_tab, 201)), ('snap', page(*body, focus=browser_focus_after_tab, t=250)))
    return [(r['t'], r['nvda']['name'], r['browser']['name']) for r in records if r['kind'] == 'tab-differs']


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TabThatDiffers(unittest.TestCase):
    def test_both_elements_are_named_at_the_key(self):      # in a user's run: no `report_focus`
        self.assertEqual(differences(1), [(201, 'Tides', 'Skip to content')])

    def test_no_note_where_both_land_on_one_element(self):
        self.assertEqual(differences(2), [])


if __name__ == '__main__': unittest.main()
