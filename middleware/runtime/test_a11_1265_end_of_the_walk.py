"""A11-1265, step 2: NVDA's graphics walk presses Control+End with the page at its top, before it chooses the walk that follows. So Foresay's walk back is of the page as it is there, whichever walk follows: without what only a
scroll shows after everything, and with the blank last line NVDA has there (rules.md `sweep-scroll`, `blank-after-reused`). What the walks are given is test_a11_1222_end_of_the_page.py's.

The made pages are `sample-suite/pages/a11-1265/`: `fixtures/a11-1265/nvda.json` `walked` is what the fleet's NVDA listed of their graphics, `<page>.json.gz` their trees in Chromium 160, loaded, halfway down, at the bottom and back at
the top (`read.py` beside the pages). The words need NVDA, and skip without it."""
import copy, gzip, json, os, pathlib, subprocess, tempfile, unittest
from unittest import mock

from node_facts import RENDERED_WITHOUT_TEXT
from predictor.predictor import Predictor
from predictor.trees import rendered_without_text
from test_a11_1004_from_the_top import DEPTH, FAR, MENU, TITLE, element, page
from test_node_loss import StandInNvda
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = pathlib.Path(__file__).resolve().parent / 'fixtures' / 'a11-1265'

TO_THE_TOP = element(20, 'button', 700, window=True)      # drawn only while the page is scrolled, after everything

# each page's visit as the runtime takes it: the trees in turn, then the sweep of the tree it walks for the load
WALK = """import gzip, json, sys
sys.path.insert(0, sys.argv[1])
import axtree, sweeper
from predictor import nvda as predictor_nvda
from predictor.predictor import Predictor
nvda = predictor_nvda.boot_nvda()
said = {}
for name in sys.argv[3:]:
    with gzip.open(f'{sys.argv[2]}/{name}.json.gz', 'rt') as f: raws = json.load(f)
    converter, predictor = axtree.Converter(), Predictor(lambda record: None, sweeps=False)
    for t, raw in enumerate(raws, 1): predictor.on_snapshot(dict(converter.convert(raw), t=t * 1000, sel=None, page=1))
    held = predictor.pages[1]
    swept = sweeper.sweep_snapshot(predictor.walked_for(held, held.state['snap'], 'load'), nvda)
    said[name] = swept.get('planned', swept)['lists']['graphics']
print(json.dumps(said))"""


class WhatTheWalkBackIsToldOfTheTop(StandInNvda):
    def walked(self, top, low, mark=None):
        predictor = Predictor(lambda record: None)
        for t, (depth, elements) in enumerate(((0, top), (DEPTH // 2, low), (DEPTH, low), (0, top)), 1): predictor.on_snapshot(dict(page(depth, *elements), t=t * 1000))
        held = predictor.pages[1]
        at_the_top = held.state['snap']
        if mark: at_the_top = rendered_without_text(at_the_top, [mark])      # as `keep_rendered_without_text` marks it (test_a11_1265_blank_last_line.py)
        return predictor.walked_for(held, at_the_top, 'load')

    def test_the_nodes_nvda_wrote_no_text_in_there_where_a_scroll_shows_something_to_put_in(self):
        walked = self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP), mark=1)
        self.assertEqual(walked['renderedWithoutTextAtTop'], [1])
    def test_nothing_where_the_scroll_shows_nothing_or_no_node_is_marked(self):
        self.assertNotIn('renderedWithoutTextAtTop', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR), mark=1))
        self.assertNotIn('renderedWithoutTextAtTop', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP)))


class TheMarkPutBack(unittest.TestCase):
    def test_marks_the_named_nodes_alone_and_leaves_the_tree_it_is_made_from(self):
        tree = page(0, TITLE, FAR)
        before = copy.deepcopy(tree)
        self.assertEqual([node['uid'] for node in rendered_without_text(tree, [1])['nodes'] if node.get(RENDERED_WITHOUT_TEXT)], [1])
        self.assertEqual(tree, before)


@unittest.skipUnless(HAVE, 'needs NVDA')
class TheMadePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nvda = json.loads((FIXTURES / 'nvda.json').read_text())
        cls.nvda = nvda['walked']
        with tempfile.TemporaryDirectory() as folder:      # `many` is swept under the step plan the box made for it, which ends its walk back before the first picture
            plans = pathlib.Path(folder) / 'plans.json'
            with gzip.open(FIXTURES / 'many.json.gz', 'rt') as f: url = json.load(f)[0]['page']['url']
            plans.write_text(json.dumps({url: nvda['walkedPlans']['many']}))
            with mock.patch.dict(os.environ, {'AE_SWEEP_PLANS': str(plans)}):
                out = subprocess.run([str(PYTHON), '-I', '-c', WALK, HERE, str(FIXTURES), *cls.nvda], cwd=HERE, capture_output=True, text=True, timeout=900, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.said = json.loads(out.stdout.splitlines()[-1])

    def test_the_graphics_of_each_page_are_listed_as_the_boxes_listed_them(self):
        for name, graphics in self.nvda.items():
            with self.subTest(page=name): self.assertEqual(self.said[name], graphics)


if __name__ == '__main__': unittest.main()
