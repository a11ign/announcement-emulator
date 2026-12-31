"""A11-1188: a page that writes its own address into its history as it is scrolled makes a link to itself `visited` in the NEXT document, once a key has been pressed: the runtime's account, from a real
Chromium's events.

Chromium enters a history call to the address the page is at only with a user gesture (`navigation_request.cc:9758/10033`, middleware/docs/rules.md `link-words`), and a document knows what was entered before its load. So the
boxes, which press keys as they read and load such a page again before their Tab walk, say the word there. The runtime is driven as test_a11_1164_live.py drives it. Skips where node, playwright, a Chromium or NVDA's source is
missing."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'agreement'))
import capture_viewport
from test_a11_1110_typed import NODE, driven
from test_a11_1164_live import DRIVE, MEASURE, listed
from test_replay import HAVE, PYTHON

RUNTIME = pathlib.Path(__file__).resolve().parent
PAGES = RUNTIME / 'fixtures' / 'a11-1188'

# what a box records of a page that is no feed and that it loaded again before its Tab walk, and so what the corpus walk is told to do with it
BOX = {'capture': {'diagnostics': [{'event': 'walkStartReload', 'reloaded': True}]}}
AGAIN = [['goto', 'scrolled']] if capture_viewport.walk_start_of([BOX, BOX]).get('loadAgain') else []

CASES = {
    # measuring also waits for the scroll the key makes
    'as-the-walk-reads-it': [['goto', 'scrolled'], ['press', 'End'], MEASURE, *AGAIN, *([MEASURE] if AGAIN else [])],
    'no-key': [['goto', 'scrolls-itself'], ['goto', 'scrolls-itself'], MEASURE],
}
# for each measured document, whether it says `visited`: the one that was open as the key was pressed never does
VISITED = {'as-the-walk-reads-it': [False, True], 'no-key': [False]}


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class ReplacedAsScrolled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.folder.cleanup)
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES), cls.folder.name, json.dumps(CASES))

    def test_the_link_to_the_page_itself_is_visited_in_the_document_loaded_after_a_key(self):
        for name, expected in VISITED.items():
            with self.subTest(name):
                measured = self.got[name]['documents']
                self.assertEqual(len(measured), len(expected))
                for document, visited in zip(measured, expected):
                    where = f'{name}: {document["focus"]} {listed(document["sweeps"])}'
                    self.assertEqual(document['errors'], [], where)
                    self.assertTrue(document['focus'], where)
                    self.assertEqual('visited' in json.dumps(document['focus']), visited, where)


if __name__ == '__main__': unittest.main()
