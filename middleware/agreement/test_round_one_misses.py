"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'

A11-583: round one's committed misses held against a walk with the cookie banner open and one with it dismissed."""
import contextlib, io, json, os, tempfile, types, unittest
from unittest import mock

import round_one_misses as rom

PAGE = 'https://sheffield.ac.uk/postgraduate/taught/courses/2027'
REGION = {'address': PAGE, 'channel': 'landmarks', 'i': 0, 'expected': 'Cookie preferences, region', 'cause': 'emulator'}


def miss(expected, channel='stops'): return {'address': PAGE, 'channel': channel, 'i': 0, 'expected': expected, 'cause': 'emulator'}


def channels(**said): return {'stops': [], 'landmarks': [], 'links': [], **said}


class FleetState(unittest.TestCase):
    def test_only_a_string_that_says_so_gives_a_state(self):
        self.assertEqual(rom.fleet_state([miss('Home, link'), REGION]), 'dismissed')
        self.assertEqual(rom.fleet_state([REGION, miss('Accept cookies, button')]), 'open')
        self.assertIsNone(rom.fleet_state([miss('Home, link')]))      # the agreed units are not committed: a choice may be among them


class HeldAgainst(unittest.TestCase):
    WALKS = {'open': channels(stops=['Both, link', 'Only open, link']), 'dismissed': channels(stops=['Both, link', 'Skip to main content, link'], landmarks=['Cookie preferences, region'])}

    def causes(self, *misses): return [(m['listedBy'], m['cause']) for m in rom.held_against(list(misses), self.WALKS)['misses']]

    def test_a_unit_only_the_walk_in_the_fleets_state_lists_is_page_state(self):
        got = self.causes(miss('Skip to main content, link'), miss('Both, link'), miss('Only open, link'), miss('Nowhere, link'), REGION)
        self.assertEqual(got, [(['dismissed'], 'page state'), (['open', 'dismissed'], 'emulator'), (['open'], 'emulator'), ([], 'emulator'), (['dismissed'], 'page state')])

    def test_a_string_listed_in_another_channel_is_not_listed(self):
        self.assertEqual(self.causes(miss('Skip to main content, link', 'links'), REGION)[0], ([], 'emulator'))

    def test_nothing_is_page_state_when_the_fleets_state_is_not_shown(self):
        self.assertEqual(self.causes(miss('Skip to main content, link')), [(['dismissed'], 'emulator')])


class Command(unittest.TestCase):
    def run_main(self, *order):
        """(what the command says, what it writes) for a corpus and a banner report of the one page, given in `order`."""
        walked = {'open.json': {PAGE: channels()}, 'banner.json': {PAGE: {**channels(stops=['Skip to main content, link']), 'bannerDismissed': 'Close Cookie Control'}}}
        measure = types.SimpleNamespace(passive_predictions=lambda report: walked[report['name']], passive_channels=lambda prediction: (prediction, None))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(rom, 'measure_module', lambda: measure):
            def write(name, data):
                with open(os.path.join(d, name), 'w') as f: json.dump(data, f)
                return os.path.join(d, name)
            reports = [write(name, {'name': name}) for name in order]
            said = io.StringIO()
            with contextlib.redirect_stdout(said): rom.main([write('misses.json', {'misses': [miss('Skip to main content, link'), REGION]}), *reports, '--out', os.path.join(d, 'out.json')])
            with open(os.path.join(d, 'out.json')) as f: return said.getvalue(), json.load(f)[PAGE]

    def test_each_page_in_both_reports_is_written_with_its_counts(self):
        said, page = self.run_main('open.json', 'banner.json')
        self.assertEqual((page['fleetBannerState'], [m['cause'] for m in page['misses']]), ('dismissed', ['page state', 'emulator']))
        self.assertIn('fleet banner dismissed; 2 misses; both 0, dismissed only 1, open only 0, neither 1', said)

    def test_reports_given_the_wrong_way_round_are_refused(self):
        with self.assertRaisesRegex(SystemExit, 'give the corpus report first'): self.run_main('banner.json', 'open.json')


if __name__ == '__main__': unittest.main()
