"""A11-627: the fleet's Edge names the first unlabelled <img> of a page with its offer to describe it, and NVDA says it; the DevTools tree has no name for it. fixtures/image-prompt/page.html is the page."""
import gzip, json, os, subprocess, unittest

import axtree, page_dom
from predictor.predictor import Predictor
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, 'fixtures', 'image-prompt', 'tree.json.gz')


class TheFirstImageWithNoName(unittest.TestCase):
    def setUp(self):
        with gzip.open(FIXTURE, 'rt') as f: self.raw = json.load(f)
        self.converter = axtree.Converter(); self.raw['_dom'] = page_dom.Dom(self.raw['dom'], ())

    def images(self, tree): return [(str(n.get('url', '')).rsplit('/', 1)[-1], n.get('name'), n.get('roleDescription')) for n in tree['nodes'] if n['role'] == 'image']

    def offered(self, tree): return [name for name, _, role in self.images(tree) if role == 'Unlabelled graphic']

    def backend(self, file): return next(n for n in self.converter.convert(self.raw)['nodes'] if str(n.get('url', '')).endswith(file))['backendId']

    def with_attribute(self, backend, name, value):
        """The page's own answers with one attribute more on one element."""
        raw = json.loads(json.dumps({k: v for k, v in self.raw.items() if k != '_dom'})); strings = raw['dom']['strings']
        for document in raw['dom']['documents']:
            for i, b in enumerate(document['nodes']['backendNodeId']):
                if b == backend: document['nodes']['attributes'][i] += [len(strings), len(strings) + 1]; strings += [name, value]
        raw['_dom'] = page_dom.Dom(raw['dom'], ())
        return raw

    def test_it_alone_is_named_and_each_that_would_do_is_an_unlabelled_graphic(self):
        """Not named: images under 16 pixels on either side, an <svg>, an image with a `title`, an `aria-label` or an empty `alt` (kept in the tree because it takes the focus), and one with `alt`. The second image that would do (the first is 16 by 16) has the role and not the name."""
        self.assertEqual(self.images(self.converter.convert(self.raw)), [('spacer.gif', None, None), ('', None, None), ('focusable.gif', None, None), ('narrow.gif', None, None), ('flat.gif', None, None), ('titled.gif', 'A chart', None),
            ('labelled.gif', 'A map', None), ('logo.gif', 'To get missing image descriptions, open the context menu.', 'Unlabelled graphic'), ('second.gif', None, 'Unlabelled graphic'), ('named.gif', 'A red kite', None)])

    def test_an_image_the_page_hides_is_passed_over(self):
        tree = axtree.Converter().convert(self.with_attribute(self.backend('logo.gif'), 'aria-hidden', 'true'))      # in the tree as Chromium leaves it after the focus has been in it
        self.assertEqual(self.offered(tree), ['second.gif'])
        self.assertEqual([n for _, n, role in self.images(tree) if role], ['To get missing image descriptions, open the context menu.'])

    def test_a_record_of_it_does_not_give_the_browser_s_offer_as_the_page_s_name(self):
        """flags.py calls a focused image with no name `focus-without-name`."""
        image = next(n for n in self.converter.convert(self.raw)['nodes'] if n.get('unnamedImage'))
        self.assertIsNone(Predictor.node_info(None, image)['name'])

    def test_an_image_whose_name_changed_is_not_patched(self):
        """A `title` given to the first image passes the offer on to the next, which a patch of the one image does not see."""
        backend = self.backend('logo.gif')
        self.converter.convert(self.raw, retain=True)
        ax = {n['nodeId']: dict(n, name=dict(n.get('name', {}), value='Home')) if n.get('backendDOMNodeId') == backend else n for n in self.raw['ax']}
        changed = {i for i, n in ax.items() if n.get('backendDOMNodeId') == backend}
        with self.assertRaises(axtree.Unpatchable): self.converter.patch(ax, changed, set(), self.raw['_dom'], self.raw['page'], self.raw['viewport'])

    def test_a_patch_of_that_image_keeps_its_name(self):
        first = self.converter.convert(self.raw, retain=True)
        image = next(n for n in first['nodes'] if n.get('roleDescription'))
        ax = {n['nodeId']: n for n in self.raw['ax']}
        changed = {i for i, n in ax.items() if n.get('backendDOMNodeId') == image['backendId']}
        patched = self.converter.patch(ax, changed, set(), self.raw['_dom'], self.raw['page'], self.raw['viewport'])
        self.assertEqual(self.images(patched), self.images(first))


PROMPT = 'To get missing image descriptions, open the context menu.'


def offered(*parts):
    """`parts` under the root of a made-up page, as the node list is once the offer to describe an image is made."""
    nodes = []
    def add(part):
        role, kids, extra = part
        nd = dict({'role': role, 'uid': len(nodes), 'state': {}, '_dom': {'attrs': {}}}, **extra); nodes.append(nd); ix = len(nodes) - 1
        nd['childrenIx'] = [add(kid) for kid in kids]
        return ix
    add(('rootWebArea', parts, {}))
    axtree.Converter().offer_image_description(nodes)
    return nodes


def element(role, *kids, **extra): return (role, kids, extra)
def picture(width=200): return element('image', htmlTag='img', url='http://x/a.gif', location={'width': width, 'height': width})


class ALinkThatHoldsOnlyTheImageWithThePrompt(unittest.TestCase):
    """NVDA's focus says the link's name, which Edge makes of what the link holds: the prompt, and nothing of an image that has none."""
    def links(self, *parts): return [(n.get('name'), n.get('nameFrom')) for n in offered(*parts) if n['role'] == 'link']

    def test_it_has_the_prompt_for_its_name(self):
        self.assertEqual(self.links(element('link', element('genericContainer', picture()))), [(PROMPT, 'contents')])

    def test_the_name_is_the_browser_s_and_not_the_page_s(self):
        link = next(n for n in offered(element('link', picture())) if n['role'] == 'link')
        self.assertIsNone(Predictor.node_info(None, link)['name'])

    def test_a_link_with_a_later_image_has_no_name(self):
        self.assertEqual(self.links(element('link', picture()), element('link', picture())), [(PROMPT, 'contents'), (None, None)])

    def test_a_link_with_a_name_keeps_it(self):
        self.assertEqual(self.links(element('link', picture(), name='Shop', nameFrom='contents')), [('Shop', 'contents')])


SWEEP_OF_THE_IMAGES = """import sys, json, gzip
sys.path.insert(0, '.')
import axtree, page_dom, sweeper
from predictor import nvda
from predictor.predictor import Predictor
tree = axtree.Converter().convert(json.load(gzip.open('fixtures/image-prompt/tree.json.gz', 'rt')))
print(json.dumps(sweeper.sweep_snapshot(dict(tree, sel=None, url='http://times.test/', t=0), nvda.boot_nvda())['lists']['graphics']))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheFirstImageWithNoNameWithNvda(unittest.TestCase):
    def test_it_is_among_the_graphics_in_the_fleet_s_words(self):
        """The focusable image with `alt=""` is not among them (A11-1083: fixtures/a11-1083/nvda.json, `f 1x 2`, which the fleet's graphics leave out)."""
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP_OF_THE_IMAGES], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), ['A red kite, graphic', 'To get missing image descriptions, open the context menu., Unlabelled graphic, same page, link', 'A map, graphic', 'A chart, graphic'])


if __name__ == '__main__': unittest.main()
