"""A11-778: what Foresay says of the fields of sample-suite/pages/misses/empty-edit-placeholder.html that have to do with a placeholder cleared after the focus, replayed from a recording of the page's 21 Tab stops
(fixtures/a11-778/empty-edit-placeholder.jsonl.gz, Chromium 160.0.8195.19 through the DevTools port, 250 ms after each key). The change that would say `blank` for the first (placeholder_settle.py, commits 073f3e0 and d4ad485
of this branch) was dropped by the development loop's keep rule (results/dev-loop/pass-a11-778.md), so this file pins what the runtime says today, and the line that must change if it is tried again. The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_replay import HAVE, replay

RECORDING = 'a11-778/empty-edit-placeholder'


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        cls.stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('empty-edit-placeholder.html')]

    def test_every_stop_is_told(self): self.assertEqual(len(self.stops), 24, self.stops)
    def test_a_field_whose_page_clears_the_placeholder_80_ms_after_the_focus_says_it_first_though_NVDA_says_blank_only(self): self.assertEqual(self.stops[22], 'Victor twenty, edit, focused, Victor twenty, blank')
    def test_a_field_that_clears_it_in_the_focus_handler_says_blank_only(self): self.assertEqual(self.stops[23], 'Whiskey twenty-one, edit, focused, blank')
    def test_a_field_whose_placeholder_never_changes_says_it(self): self.assertEqual(self.stops[4], 'Delta four, edit, focused, Delta four, blank')


if __name__ == '__main__': unittest.main()
