"""A11-1084: after NVDA's Control+Home the next Tab is taken from the top of the document, whatever has the focus (`_tabOverride`, browseMode.py:2121 of release-2026.3.2), and where the test follows NVDA's focus
(`followNvdaFocus`) the predictor says which element the held Tab goes to.

Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import unittest

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, node, page, run, skip_then_links, stops, tab
from test_a11_1084_tab_differs import notes


def control_home(t, **keys): return {'e': 'keydown', 't': t, 'page': 1, 'url': 'http://pages.test/p', 'pageUrl': 'http://pages.test/p', 'key': 'Home', 'ctrl': True, 'at': {'editable': False}, **keys}


def held(t, shift=False): return {**tab(t, shift), 'held': True, 'hold': 1}


def banner_focused_then(*keys):
    """A banner's button, after the links, takes the focus at load; the page keeps the browser's Tab on it."""
    body = skip_then_links()
    return [('snap', page(*body)), ('page', focusin(3, 150)), ('snap', page(*body, focus=3, t=170)), *keys]


def followed(records): return [(r['t'], r['node']['name']) for r in records if r['kind'] == 'focus-followed']


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AfterControlHome(unittest.TestCase):
    def test_the_next_tab_is_taken_from_the_top_though_the_focus_stays(self):
        records = run(*banner_focused_then(('page', control_home(180)), ('page', tab(200)), ('page', focusin(3, 201))))
        self.assertEqual(notes(records), [(201, 'Tides', 'Wind')])

    def test_without_it_the_tab_is_the_browsers(self):
        self.assertEqual(notes(run(*banner_focused_then(('page', tab(200)), ('page', focusin(3, 201))))), [])

    def test_a_focus_move_after_it_brings_the_caret_back_to_the_focus(self):
        records = run(*banner_focused_then(('page', control_home(180)), ('page', focusin(2, 190)), ('page', tab(200)), ('page', focusin(3, 201))))
        self.assertEqual(notes(records), [])

    def test_in_a_field_the_key_is_the_fields(self):
        body = (*skip_then_links(), node(4, 'textField', 'User name', focusable=True, state={'editable': True}))
        records = run(('snap', page(*body)), ('page', focusin(4, 150)), ('snap', page(*body, focus=4, t=170)), ('page', control_home(180, at={'editable': True})),
                      ('page', tab(200)), ('page', focusin(1, 201)))
        self.assertEqual(notes(records), [])

    def test_with_shift_it_is_another_key(self):
        records = run(*banner_focused_then(('page', control_home(180, shift=True)), ('page', tab(200)), ('page', focusin(3, 201))))
        self.assertEqual(notes(records), [])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AHeldTab(unittest.TestCase):
    def test_the_move_is_recorded_where_nvda_takes_the_tab(self):
        records = run(*banner_focused_then(('page', control_home(180)), ('page', held(200)), ('page', focusin(1, 201))))
        self.assertEqual(followed(records), [(200, 'Tides')])
        self.assertEqual(notes(records), [(201, 'Tides', 'Skip to content')])      # the move was not made here: the browser went elsewhere all the same

    def test_no_note_where_the_focus_went_to_nvdas_element(self):
        records = run(*banner_focused_then(('page', control_home(180)), ('page', held(200)), ('page', focusin(2, 201))))
        self.assertEqual(notes(records), [])

    def test_nothing_is_moved_where_nvda_sends_the_tab_on(self):
        self.assertEqual(followed(run(*banner_focused_then(('page', held(200))))), [])

    def test_the_tab_after_one_that_kept_the_focus_is_not_taken_from_the_top_again(self):
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', focusin(2, 150)), ('snap', page(*body, focus=2, t=170)), ('page', control_home(180)), ('page', held(200)),
                      ('snap', page(*body, focus=2, t=220)), ('page', held(300)), ('page', focusin(3, 301)))
        self.assertEqual(followed(records), [(200, 'Tides')])

    def test_a_held_tab_is_let_go_at_once_while_the_page_loads(self):
        loading = page(*skip_then_links())
        loading['nodes'][0]['docLoaded'] = False
        records = run(('page', held(90)), ('snap', loading), released=True)
        before_the_end = records[:records.index({'kind': 'finishing'})]
        self.assertEqual([r['hold'] for r in before_the_end if r['kind'] == 'released'], [1])

    def test_the_element_that_has_the_focus_already_is_where_nvda_stays(self):
        """NVDA takes the Tab and asks for no focus, as the next node from the top is the focused one: the browser is not to go on to the one after it."""
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', focusin(2, 150)), ('snap', page(*body, focus=2, t=170)), ('page', control_home(180)), ('page', held(200)))
        self.assertEqual(followed(records), [(200, 'Tides')])
        self.assertEqual(stops(records)[-1], 'Tides, link')      # NVDA reads it, and no focus move of the browser's will


if __name__ == '__main__': unittest.main()
