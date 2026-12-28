"""A11-765, A11-1083: the image of a `::before` or `::after` in a link that has a name is not in NVDA's buffer (gecko_ia2.cpp:1043-1046, 1263): the fleet's NVDA says the link alone (`fixtures/a11-1083/nvda.json`, `words p 1x 0, link`).

A11-765 had it a graphic of no text, from one page (18409). The two passes of that page's record on NVDA 2026.3.2 disagree with each other, so the source's rule stands. `fixtures/pseudo-element-image/snapshot.json` is the tree of the page
`sample-suite/pages/a11-765/pseudo-element-image.html` goes through the real sweep, with NVDA's source where it is installed."""
import json, os, subprocess, unittest
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))
SWEEP = """import json, sys
sys.path.insert(0, '.')
import sweeper
from predictor import nvda
snap = json.load(open(sys.argv[1]))
found = sweeper.sweep_snapshot(dict(snap, sel=None, t=0), nvda.boot_nvda())
print(json.dumps({'links': found['lists']['links'], 'graphics': found['lists']['graphics']}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class PseudoElementImage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(HERE, 'fixtures', 'pseudo-element-image', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_a_named_link_with_a_pseudo_element_image_is_its_name_alone(self):
        self.assertIn('REQUEST INFO, link', self.found['links'])
        self.assertNotIn('REQUEST INFO, , link', ' | '.join(self.found['links']))

    def test_the_image_is_no_graphic(self):
        self.assertEqual(self.found['graphics'], [])


if __name__ == '__main__': unittest.main()
