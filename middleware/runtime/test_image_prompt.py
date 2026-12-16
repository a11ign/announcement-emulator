"""A11-627: the fleet's Edge names the first unlabelled <img> of a page with its offer to describe it, and NVDA says it; the DevTools tree has no name for it. fixtures/image-prompt/page.html is the page."""
import gzip, json, os, subprocess, unittest

import axtree
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, 'fixtures', 'image-prompt', 'tree.json.gz')


class TheFirstImageWithNoName(unittest.TestCase):
    def setUp(self):
        with gzip.open(FIXTURE, 'rt') as f: self.raw = json.load(f)
        self.converter = axtree.Converter(); self.raw['_dom'] = axtree.Dom(self.raw['dom'], ())

    def images(self, tree): return [(str(n.get('url', '')).rsplit('/', 1)[-1], n.get('name'), n.get('roleDescription')) for n in tree['nodes'] if n['role'] == 'image']

    def test_it_alone_of_the_page_s_images_is_named_and_is_an_unlabelled_graphic(self):
        """Not named: a spacer under 16 pixels, an <svg>, the image after the first, and one with `alt`."""
        self.assertEqual(self.images(self.converter.convert(self.raw)), [('spacer.gif', None, None), ('', None, None),
            ('logo.gif', 'To get missing image descriptions, open the context menu.', 'Unlabelled graphic'), ('second.gif', None, None), ('named.gif', 'A red kite', None)])

    def test_a_patch_of_that_image_keeps_its_name(self):
        first = self.converter.convert(self.raw, retain=True)
        image = next(n for n in first['nodes'] if n.get('roleDescription'))
        ax = {n['nodeId']: n for n in self.raw['ax']}
        changed = {i for i, n in ax.items() if n.get('backendDOMNodeId') == image['backendId']}
        patched = self.converter.patch(ax, changed, set(), self.raw['_dom'], self.raw['page'], self.raw['viewport'])
        self.assertEqual(self.images(patched), self.images(first))


SWEEP_OF_THE_IMAGES = """import sys, json, gzip
sys.path.insert(0, '.')
import axtree, predict, sweeper
tree = axtree.Converter().convert(json.load(gzip.open('fixtures/image-prompt/tree.json.gz', 'rt')))
print(json.dumps(sweeper.sweep_snapshot(dict(tree, sel=None, url='http://times.test/', t=0), predict.boot_nvda())['lists']['graphics']))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheFirstImageWithNoNameWithNvda(unittest.TestCase):
    def test_it_is_among_the_graphics_in_the_fleet_s_words(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP_OF_THE_IMAGES], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), ['To get missing image descriptions, open the context menu., Unlabelled graphic, same page, link', 'A red kite, graphic'])


if __name__ == '__main__': unittest.main()
