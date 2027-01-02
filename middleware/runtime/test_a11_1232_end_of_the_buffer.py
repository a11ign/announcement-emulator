"""A11-1232: where the last line of a page's buffer is blank, on generated pages (sample-suite/pages/a11-1232/end.html, one shape a case) and in NVDA's own words for them.

`fixtures/a11-1232/end-nvda.json` is the list of links the fleet's NVDA gave of each case, the same in both passes (fleet jobs fj-20270102T050917Z-1a8f97 and fj-20270102T052900Z-07d2c4, Edge, NVDA 2026.3.2). The first link of the
list says the footer's landmark again only where NVDA's last line is outside it. Some of the cases give a blank last line on both sides; 18120, 18124 and 18166 end in none of those shapes (results/dev-loop/a11-1232/causes.md).

`late-empty-block` is left out: Foresay ends it in a blank line and NVDA does not. Skips where node, playwright, a Chromium or NVDA's source is missing."""
import json, pathlib, tempfile, unittest

from test_a11_1110_typed import NODE, driven
from test_a11_1164_live import DRIVE
from test_replay import HAVE, PYTHON

RUNTIME = pathlib.Path(__file__).resolve().parent
PAGES = RUNTIME.parent / 'sample-suite' / 'pages' / 'a11-1232'
BOXES = {name: links for name, links in json.loads((RUNTIME / 'fixtures' / 'a11-1232' / 'end-nvda.json').read_text()).items() if name != 'late-empty-block'}


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class TheEndOfTheBuffer(unittest.TestCase):
    def test_the_list_of_links_is_said_as_nvda_said_it(self):
        with tempfile.TemporaryDirectory() as folder:
            got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES), folder, json.dumps({name: [['goto', 'end?case=' + name], ['measure']] for name in BOXES}))
        for name, links in BOXES.items():
            with self.subTest(name): self.assertEqual(got[name]['documents'][-1]['sweeps'][-1]['lists']['links'], links)


if __name__ == '__main__': unittest.main()
