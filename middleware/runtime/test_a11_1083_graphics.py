"""A11-1083: a graphic with no name inside a link that has an address is interactive, so NVDA keeps it, unless the link has a name (gecko_ia2.cpp:753, 1043-1046, 1256-1272).

The pages of `sample-suite/pages/a11-1083/` hold every kind of such graphic (`<img>`, `<svg>`, `::before` and `::after`, `<canvas>`, `role="img"`) in every place it can sit. `fixtures/a11-1083/nvda.json` is what the fleet's NVDA 2026.3.2 said of them
(jobs fj-20261228T032702Z-0fcaa7, fj-20261228T034708Z-1002a9 and fj-20261228T040803Z-25556b, two boxes, both passes alike: the lists, and `focusOrder`, the Tab stops), and `<page>.json.gz` is one DevTools read of each page in Chromium 160 (`read.py`)."""
import gzip, json, os, subprocess, unittest

import axtree
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, 'fixtures', 'a11-1083')
PAGES = ('img', 'svg', 'pseudo', 'canvas', 'role', 'focus')
LISTS = ('links', 'graphics', 'headings', 'formFields')

SAY = """import json, sys
sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
from predictor.predictor import Predictor
nvda = predictor_nvda.boot_nvda()
said = []
for tree in json.load(sys.stdin):
    found = sweeper.sweep_snapshot(tree, nvda)['lists']
    records = []
    predictor = Predictor(records.append, sweeps=False, report_focus=True)
    predictor.on_snapshot(dict(tree, focusIx=0))
    t = tree['t']
    for node in tree['nodes'][1:]:      # one Tab after another: the focus on each node that takes it, in the order of the tree
        if not node['state'].get('focusable'): continue
        t += 2000
        predictor.on_page_event({'e': 'focusin', 't': t, 'page': 1, 'url': tree['url'], 'pageUrl': tree['url'], 'backendNodeId': node['backendId'], 'tag': node.get('htmlTag'), 'names': [], 'axName': ''})      # no name from the browser: a focused section is named from the tree
        predictor.on_snapshot(dict(tree, focusIx=node['ix'], t=t + 100))
    predictor.finish()
    found['focusOrder'] = [r['repeatFocus'] for r in records if r.get('cause') == 'focus' and r.get('kind') == 'speech']
    said.append(found)
print(json.dumps(said))"""


def tree(name):
    with gzip.open(os.path.join(FIXTURES, f'{name}.json.gz'), 'rt') as f: return dict(axtree.Converter().convert(json.load(f)), t=0, sel=None, page=1)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class GraphicsWithNoName(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SAY, HERE], input=json.dumps([tree(name) for name in PAGES]), cwd=HERE, capture_output=True, text=True, timeout=600,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.said = dict(zip(PAGES, json.loads(out.stdout.splitlines()[-1])))
        with open(os.path.join(FIXTURES, 'nvda.json')) as f: cls.nvda = json.load(f)

    def test_each_list_is_nvdas(self):
        for page in PAGES:
            for kind in LISTS:
                with self.subTest(page=page, kind=kind): self.assertEqual(self.said[page][kind], self.nvda[page][kind])

    def test_each_tab_stop_is_nvdas(self):
        """`off screen` is set aside: each stop here is told over the tree as first read, which a browser would have scrolled."""
        for page in PAGES:
            with self.subTest(page): self.assertEqual([words.replace(', off screen', '') for words in self.said[page]['focusOrder']], self.nvda[page]['focusOrder'])


if __name__ == '__main__': unittest.main()
