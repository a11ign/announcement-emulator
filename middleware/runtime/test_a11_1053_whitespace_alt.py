"""A11-1053: Chromium 160 leaves an <img> whose `alt` is white space only out of its tree, and the fleet's browser keeps it. The middleware launches the browser with that rule of 160 switched off (src/launch.ts).

fixtures/misses/devtools-whitespace-alt-*.json.gz are one read each (page_raw.fetch) of sample-suite/pages/misses/whitespace-alt.html: in Chromium 159.0.8154.6, which keeps such an image; in 160.0.8195.19 as it is, which does not;
and in 160.0.8195.19 launched with `browserArgs` of src/launch.ts less the DevTools port."""
import gzip, json, os, re, subprocess, sys, unittest

import axtree
from test_a11_962_media_notice import measured_browsers
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ('links', 'graphics', 'formFields', 'headings', 'lists', 'landmarks')      # what the element keys stop at

SWEEP = '''import json, sys
sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
print(json.dumps([sweeper.sweep_snapshot(tree, nvda)['lists'] for tree in json.load(sys.stdin)]))'''


def converted(read):
    with gzip.open(os.path.join(HERE, 'fixtures', 'misses', f'devtools-whitespace-alt-{read}.json.gz'), 'rt') as f: return axtree.Converter().convert(json.loads(f.readline()))


class TheTree(unittest.TestCase):
    def test_160_as_launched_gives_the_nodes_159_gives(self):
        self.assertEqual(converted('160-launched')['nodes'], converted('159')['nodes'])

    def test_160_as_it_is_does_not(self):
        images = lambda read: [n['url'].rsplit('?', 1)[1] for n in converted(read)['nodes'] if n['role'] == 'image']
        self.assertEqual(images('160'), ['no-break-space'])
        self.assertEqual(images('160-launched'), ['4120274', '4031566', 'space', 'several', 'tab-and-break', 'no-break-space', 'send', 'heading', 'logo', 'bullet', 'nav', 'sponsor'])

    def test_the_fixture_was_launched_with_the_feature_the_middleware_switches_off(self):
        with open(os.path.join(HERE, '..', 'src', 'launch.ts')) as f: found = re.search(r'"--disable-blink-features=(\w+)"', f.read())
        self.assertEqual(found.group(1), 'AccessibilityWhitespaceOnlyAltIsEmpty')


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class NvdasLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trees = [converted(read) for read in ('159', '160-launched', '160')]
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, HERE], input=json.dumps([{**tree, 't': 0, 'sel': None} for tree in trees]), capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.old, cls.launched, cls.plain = json.loads(out.stdout)

    def test_each_kinds_list_is_159s(self):
        for kind in KINDS:
            with self.subTest(kind):
                self.assertTrue(self.old[kind])
                self.assertEqual(self.launched[kind], self.old[kind])

    def test_160_as_it_is_lists_each_kind_differently(self):
        for kind in KINDS:
            with self.subTest(kind): self.assertNotEqual(self.plain[kind], self.old[kind])


class TheRuleEndsWithTheFleetsEdge(unittest.TestCase):
    def test_the_fleet_is_measured_on_a_browser_older_than_160(self):
        self.assertLess(max(int(v.split('.')[0]) for v in measured_browsers()), 160, 'the fleet records are of Edge 160 or later: check what NVDA says of an image with a white-space `alt` there, and remove the switch from src/launch.ts if it says nothing (A11-1053)')


if __name__ == '__main__': unittest.main()
