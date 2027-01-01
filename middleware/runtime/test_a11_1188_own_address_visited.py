"""A11-1188: a page that writes its own address into its history as it is scrolled makes a link to itself `visited`, once a key has been pressed: the runtime's account, from a real
Chromium's events.

Chromium enters a history call to the address the page is at only with a user gesture (`navigation_request.cc:9758/10033`, middleware/docs/rules.md `link-words`), and marks the link of the open document and of those loaded after
(A11-1223). So the boxes say the word once a key of theirs has led to such a call. The runtime is driven as test_a11_1164_live.py drives it. Skips where node, playwright, a Chromium or NVDA's source is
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
# For each measured document, whether it says `visited`. The one that was open as the key was pressed says it too (A11-1223): on the saved 18710 with a kept profile, a Tab and then a scroll turned the link `:visited`
# in the same document, and Chromium restyles the links of the documents that are open (`visitedlink_reader.cc:140/139`, `page.cc:803/820`, `visited_link_state.cc:170`)
# `no-key` has none before its load; the Tab that measures it is one, and scrolls the page back to its top, which is such a call.
VISITED = {'as-the-walk-reads-it': [True, True], 'no-key': [True]}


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
