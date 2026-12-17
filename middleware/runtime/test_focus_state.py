"""A11-660: what NVDA says of the six Tab stops of sample-suite/pages/misses/focus-state.html, replayed from a recording of them (fixtures/misses/devtools-focus-state.jsonl.gz).

Both fixes tried for the three words that NVDA says and the prediction leaves out were dropped by the development loop's keep rule (results/focus-state-a11-660/README.md). The recording keeps what the runtime says of these shapes
today, and where a fix is tried again it is the test that must keep passing. The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_replay import HAVE, replay

RECORDING = 'misses/devtools-focus-state'


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
@unittest.skipUnless(os.path.exists(os.path.join(HERE, 'fixtures', RECORDING + '.jsonl.gz')), 'the recording is of sample-suite/tests/misses/focus-state.spec.ts')
class Replay(unittest.TestCase):
    """The recording is of sample-suite/tests/misses/focus-state.spec.ts. The strings are NVDA's own for these shapes (results/tab-stop-causes/README.md, results/dev-loop/README.md pass 21)."""
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        cls.stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('focus-state.html')]

    def test_every_stop_is_told(self): self.assertEqual(len(self.stops), 6, self.stops)
    def test_a_skip_link_that_shows_itself_on_the_focus_is_not_off_screen(self): self.assertEqual(self.stops[0], 'Skip to main content, link, focused, linked, same page')
    def test_a_filled_field_says_its_selected_text(self): self.assertEqual(self.stops[1], 'Receiving amount, edit, focused, selected 0.93')
    def test_a_search_box_the_focus_opened_is_expanded_and_not_collapsed(self): self.assertEqual(self.stops[2], 'Search tasks and forms, combo box, focused, expanded, has auto complete, editable, blank')
    def test_a_skip_link_at_minus_9999_is_off_screen(self): self.assertEqual(self.stops[3], 'Skip back to content, link, focused, linked, off screen, same page')
    def test_a_link_in_an_off_canvas_drawer_is_off_screen(self): self.assertEqual(self.stops[4], 'Menu link, link, focused, linked, off screen')
    def test_a_link_on_the_screen_is_not(self): self.assertEqual(self.stops[5], 'Last link, link, focused, linked')


if __name__ == '__main__': unittest.main()
