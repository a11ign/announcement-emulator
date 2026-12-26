"""A11-765, 18409: the image of a link's `::after { content: url(...) }` is a graphic of no text in the fleet's NVDA.

`a.btn:after { content: url("data:image/svg+xml...") }` puts an unnamed image, in a `::after` box, under the link. The tree does not mark it linked, so the stand-in took it for uninteresting and left out the box: the links said
"REQUEST INFO, link" and the graphics list had no "graphic, link". The fleet says "REQUEST INFO, , link" (an empty piece) and "graphic, link, REQUEST INFO". `fixtures/pseudo-element-image/snapshot.json` is the tree of the page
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

    def test_a_link_with_a_pseudo_element_image_has_an_empty_piece(self):
        self.assertIn('REQUEST INFO, , link', ' | '.join(self.found['links']))

    def test_the_image_is_a_graphic_of_the_link(self):
        self.assertEqual(self.found['graphics'], ['graphic, link'])

    def test_an_image_in_another_pseudo_element_of_a_link_is_not_one(self):
        self.assertIn('MARKER LINK, link', self.found['links'])
        self.assertNotIn('MARKER LINK, , link', ' | '.join(self.found['links']))

    def test_a_link_without_one_is_as_it_was(self):
        self.assertIn('APPLY NOW, link', self.found['links'])
        self.assertNotIn('APPLY NOW, , link', ' | '.join(self.found['links']))


if __name__ == '__main__': unittest.main()
