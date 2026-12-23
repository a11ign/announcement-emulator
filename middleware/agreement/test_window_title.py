"""A11-914: the browser window's words after a title are not the page's, and come off the fleet's title before it is compared.

Needs NVDA's source only for `compare` (shapes.py reads its vocabularies from it); that test is skipped without it."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'emu'))
from paths import DOWNLOADS
import measure

HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()

# Edge writes a zero-width space inside its own name; a page that says the name writes none
EDGE = 'Microsoft\u200b Edge'
OF_THE_WINDOW = f' - Profile 1 - {EDGE}'


def titles(spoken):
    """The fleet's `title` channel of a capture whose load was spoken as `spoken`."""
    return measure.fleet_channels({'status': 200, 'capture': {'structure': {}, 'diagnostics': [{'event': 'documentReady', 'title': spoken}]}})['title']


class FleetTitle(unittest.TestCase):
    def test_the_profile_and_the_browsers_name_come_off(self):
        self.assertEqual(titles(f'Home{OF_THE_WINDOW}'), ['Home'])

    def test_a_title_without_them_is_kept(self):
        self.assertEqual(titles('Home'), ['Home'])

    def test_another_profile_name_comes_off(self):
        self.assertEqual(titles(f'Home - Profile 2 - {EDGE}'), ['Home'])

    def test_a_window_that_shows_no_profile(self):
        self.assertEqual(titles(f'Home - {EDGE}'), ['Home'])

    def test_the_count_of_other_tabs_is_the_windows_too(self):
        for count in ('1 more page', '2 more pages'):
            self.assertEqual(titles(f'Home and {count}{OF_THE_WINDOW}'), ['Home'], count)

    def test_a_title_that_names_the_browser_keeps_its_words(self):
        self.assertEqual(titles(f'Download Microsoft Edge today{OF_THE_WINDOW}'), ['Download Microsoft Edge today'])

    def test_a_pages_own_ending_is_not_edges(self):
        self.assertEqual(titles('Features - Microsoft Edge'), ['Features - Microsoft Edge'])

    def test_the_words_come_off_once(self):
        self.assertEqual(titles(f'X{OF_THE_WINDOW}{OF_THE_WINDOW}'), [f'X{OF_THE_WINDOW}'])

    def test_only_at_the_end(self):
        self.assertEqual(titles(f'X{OF_THE_WINDOW} guide'), [f'X{OF_THE_WINDOW} guide'])
        self.assertEqual(titles(f'X{OF_THE_WINDOW}\n'), [f'X{OF_THE_WINDOW}\n'])
        self.assertEqual(titles('Edge and 2 more pages - a guide'), ['Edge and 2 more pages - a guide'])

    def test_a_profile_with_a_name_of_its_own_is_left(self):
        self.assertEqual(titles(f'Home - Work - {EDGE}'), ['Home - Work'])

    def test_a_window_title_with_no_page_title_is_no_unit(self):
        self.assertEqual(titles(OF_THE_WINDOW), [])
        self.assertEqual(titles(None), [])


class PredictedTitle(unittest.TestCase):
    def test_nothing_is_taken_off_foresays_title(self):
        said = f'Home{OF_THE_WINDOW}'
        report = {'predictedSpeech': [{'cause': 'load', 'text': said, 'utterances': [f'{said}, document']}], 'sweeps': []}
        channels, _ = measure.passive_channels(report)
        self.assertEqual(channels['title'], [said])


@unittest.skipUnless(HAVE, 'needs NVDA source')
class Compared(unittest.TestCase):
    def test_a_suffixed_fleet_title_agrees(self):
        [row] = measure.compare('title', titles(f'Tabs GOV dot UK{OF_THE_WINDOW}'), ['Tabs GOV.UK'])
        self.assertTrue(row['ok'])


if __name__ == '__main__': unittest.main()
