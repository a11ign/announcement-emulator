"""A11-1232: a link that a click opens in a new tab becomes visited in the document that stays open. Chromium restyles the open documents' links
for the entry (`visitedlink_reader.cc`), and NVDA says `visited` on the focused link that opened a tab (the boxes, fleet job fj-20270102T050917Z-1a8f97, Edge, NVDA 2026.3.2).

The account is tested from made-up browser events; the words in a real Chromium, over the generated pages of fixtures/a11-1232. Those skip where node, playwright, a Chromium or NVDA's source is missing."""
import json, pathlib, tempfile, unittest

from test_a11_1110_typed import NODE, driven
from test_a11_1164_visited_links import OTHER, PAGE, SITE, X, clicked, committed, loaded, started, visited
from test_a11_1223_visited_gesture import STEPS
from test_cdp import reader
from test_replay import HAVE, PYTHON

TOLD_STATES = STEPS.replace("got[name].focus = records", "got[name].state = records.filter((r) => r.kind === 'speech' && r.cause === 'state').map((r) => r.text);\n    got[name].focus = records")
RUNTIME = pathlib.Path(__file__).resolve().parent
PAGES = RUNTIME / 'fixtures' / 'a11-1232'


def opened_in_a_tab(links, address):
    links.attached('tab', 'c1', opener=PAGE, opener_frame=PAGE)
    committed(links, address, frame='tab', page='tab')


class TheAccount(unittest.TestCase):
    def test_the_open_document_knows_the_address_a_new_tab_took(self):
        links = started(); before = links.known_while_open()
        opened_in_a_tab(links, X)
        self.assertEqual(visited(links, X, SITE + '/never'), [X])
        self.assertGreater(links.known_while_open(), before)

    def test_one_of_another_site_too(self):
        links = started()
        opened_in_a_tab(links, OTHER + '/y')
        self.assertEqual(visited(links, OTHER + '/y'), [OTHER + '/y'])

    def test_and_both_ends_of_what_redirected_there(self):
        links = started(); links.attached('tab', 'c1', opener=PAGE, opener_frame=PAGE)
        links.starting('tab', X, 'L', 'differentDocument'); committed(links, SITE + '/ended', frame='tab', page='tab')
        self.assertEqual(visited(links, X, SITE + '/ended'), [X, SITE + '/ended'])

    def test_a_navigation_of_one_frame_is_not_known_beside_it(self):
        links = started(); committed(links, SITE + '/inner', frame='inner'); before = links.known_while_open()
        clicked(links, X, frame='inner')
        self.assertEqual(visited(links, X), [])
        self.assertEqual(links.known_while_open(), before)


class TheReading(unittest.TestCase):
    def navigated(self, session, frame_id):
        """The runtime's reader, with the opener read as session `s` and a tab it opened as `t`, after `session` tells of a document in `frame_id`."""
        c = reader(); c.target_of = {'s': PAGE, 't': 'tab'}
        c.visited_links.attached(PAGE, 'c1'); loaded(c.visited_links, SITE + '/'); c.visited_links.attached('tab', 'c1', opener=PAGE, opener_frame=PAGE)
        c._handle({'method': 'Page.frameNavigated', 'sessionId': session, 'params': {'frame': {'id': frame_id, 'url': X, 'securityOrigin': SITE}}})
        return c.wanted

    def test_the_opener_is_read_again_when_a_tab_takes_an_address(self):
        self.assertEqual(self.navigated('t', 'tab')['s'], {'visited'})

    def test_no_page_is_read_again_for_a_navigation_of_its_own(self):
        self.assertEqual(self.navigated('s', PAGE), {})


# the focus is told before the next key, as a person's is
TAB, SHIFT_TAB, ENTER, WAIT = ['press', 'Tab'], ['press', 'Shift+Tab'], ['press', 'Enter'], ['wait', 2000]
CASES = {
    'new-tab': [['goto', 'new-tab'], TAB, WAIT, ENTER, WAIT, TAB, WAIT, SHIFT_TAB, WAIT],
}


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(folder.cleanup)
        cls.got = driven(TOLD_STATES, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES), folder.name, json.dumps(CASES))

    def test_the_focused_link_is_said_to_be_visited_and_is_so_when_come_back_to(self):
        for name in CASES:
            with self.subTest(name):
                self.assertEqual(self.got[name]['focus'], ['Yearly report, link', 'Monthly report, link', 'Yearly report, visited, link'])

    def test_and_says_so_as_it_changes(self):
        for name in CASES:
            with self.subTest(name): self.assertIn('visited', self.got[name]['state'])


if __name__ == '__main__': unittest.main()
