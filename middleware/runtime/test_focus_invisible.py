"""A11-671: the recordings of sample-suite/tests/misses/focus-invisible.spec.ts in each build (Chromium 160.0.8195.19 and 159.0.8154.6): a page whose mega-menu panels are hidden until the focus is in them and close as it leaves.

The rule "NVDA says no `invisible` for the focus" was tried in the stand-in and dropped by the keep rule (results/dev-loop/pass-a11-671-invisible.md): no unit of the development set moved. What stays is the fault the page
found on the way: a state change of the focus chain looked up a node that the new read of the tree no longer held (a closed menu's link), and raised KeyError. The replay needs the emulator's virtualenv and NVDA's source."""
import unittest

from test_replay import HAVE, HERE, replay_file

BUILDS = ('160', '159')


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    def test_the_recording_as_it_was_made_is_replayed_to_its_end_in_either_build(self):
        """The tree after the menu closes no longer holds the links of its panel: a state change of the focus chain must not look for a node the read has dropped (it raised KeyError)."""
        for build in BUILDS:
            with self.subTest(build=build):
                records = replay_file(HERE / 'fixtures' / 'misses' / f'devtools-focus-invisible-{build}.jsonl.gz', '--no-sweeps', '--report-focus')['records']
                stops = [r['repeatFocus'] for r in sorted(records, key=lambda r: r['t']) if r['kind'] == 'speech' and r['cause'] == 'focus']
                self.assertEqual(stops[-1], 'Contact, link, focused, linked')
