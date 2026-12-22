"""A11-809 (P10): NVDA says a page's symbols in the page's language. The fixture is a heading `example.de` on a German page and on an English one, made for this test, read with Playwright's Chromium.

Needs what test_replay.py needs (NVDA's source and the emulator's virtualenv), with NVDA's German symbol names, which the bundle keeps (bundle/lean.py)."""
import gzip, json, pathlib, tempfile, unittest

import axtree
from test_replay import HAVE, HERE, replay_file


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Symbols(unittest.TestCase):
    def headings(self, lang):
        with gzip.open(HERE / 'fixtures' / 'a11-809' / 'symbols.json.gz', 'rt') as f: tree = axtree.Converter().convert(json.load(f)[lang])
        snap = {'k': 'snap', 'arrived': 0, 'body': {'kind': 'snap', 'seq': 1, 't': 0, 'page': 0, 'why': ['installed'], **tree}}
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / 'symbols.jsonl'
            path.write_text(json.dumps(snap) + '\n')
            [lists] = [r['lists'] for r in replay_file(path)['records'] if r['kind'] == 'sweep']
        return lists['headings']

    def test_a_german_pages_dot_is_punkt_and_an_english_pages_is_dot(self):
        self.assertEqual(self.headings('de'), ['example Punkt de, heading, level 2'])
        self.assertEqual(self.headings('en'), ['example dot de, heading, level 2'])


if __name__ == '__main__': unittest.main()
