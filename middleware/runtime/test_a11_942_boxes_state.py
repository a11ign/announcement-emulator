"""A11-942: what the boxes did on 18515 that a test's own keys do not: a page that cancels Tab never hears a Tab that NVDA overrides (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2).

A dialog's overlay cancels every key pressed behind it. NVDA's first Tab, from the document, focuses the node after its caret itself; every later one goes to the page and is cancelled, so that node is each stop. Real NVDA runs
here, on trees of the test's own (ADR 0021)."""
import unittest

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, lost, node, page, run, skip_then_links, stops, tab


def cancelled_tabs():
    """Three Tabs that no `focusin` answers, each followed by the tree read after it, with the browser's focus on the document."""
    body = skip_then_links()
    feed = [('snap', page(*body))]
    for t in (200, 400, 600): feed += [('page', tab(t)), ('snap', page(*body, t=t + 50))]
    return body, feed


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class APageThatCancelsTab(unittest.TestCase):
    def test_the_node_after_the_caret_is_each_stop(self):
        _, feed = cancelled_tabs()
        records = run(*feed, reportFocus=True)
        self.assertEqual([r['repeatFocus'].split(',')[0] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus'], ['Tides'] * 3)
        self.assertEqual(lost(records), [])

    def test_a_later_focus_move_of_the_browser_ends_it(self):
        body, feed = cancelled_tabs()
        feed += [('page', tab(800)), ('page', focusin(3, 801)), ('snap', page(*body, focus=3, t=850))]
        self.assertEqual(stops(run(*feed, reportFocus=True))[-1], 'Wind, link')

    def test_a_tab_cancelled_on_a_control_leaves_the_stop_on_that_control(self):
        """NVDA's focus is moved only where the browser's was on the document: a field that keeps Tab is each stop, as before."""
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(3, 201)), ('snap', page(*body, focus=3, t=250)),
                      ('page', tab(400)), ('snap', page(*body, focus=3, t=450)), reportFocus=True)
        self.assertEqual([r['repeatFocus'].split(',')[0] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus'][-1], 'Wind')

    def test_a_target_that_the_page_removes_is_let_go_and_the_next_tab_is_overridden_again(self):
        body, feed = cancelled_tabs()
        changed = (body[0], body[2], node(4, 'link', 'Waves', focusable=True))
        feed += [('snap', page(*changed, t=700)), ('page', tab(800)), ('snap', page(*changed, t=850))]
        self.assertNotIn(stops(run(*feed, reportFocus=True))[-1], ('Test page, document', 'Tides, link'))

    def test_a_focus_the_page_moves_to_the_target_later_is_not_a_lost_stop(self):
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', tab(200)), ('snap', page(*body, t=250)), ('page', focusin(2, 3000)), ('snap', page(*body, focus=2, t=3100)), reportFocus=True)
        self.assertEqual(lost(records), [])


if __name__ == '__main__': unittest.main()
