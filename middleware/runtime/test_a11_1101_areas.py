"""A11-1101: an `<area>` of an image map is in no buffer, whatever its image's `alt`. The boxes' NVDA reads no area of any map: an image that holds only areas says what an image with nothing in it says.

The pages of `sample-suite/pages/a11-1101/maps/` are every map by its `alt` (empty, none, text) with one and two areas, and the limits of the rule. `fixtures/a11-1101/maps/nvda.json` is what the fleet's NVDA 2026.3.2 said of each
(job fj-20261229T003533Z-3e4e0a, Edge 156.0.4314.42, two boxes, both passes alike), and `<build>/<page>.json.gz` is one DevTools read of the page in the two builds Foresay reads with (`read.py`).

The file's `focusOrder`, what NVDA+Tab said at each Tab stop, is not asked here: on an `<area>` the boxes say words where Foresay says nothing, before this rule as after it, and a Tab to one is A11-1007's rule (`takes_no_focus`)."""
import gzip, json, os, pathlib, subprocess, unittest

import axtree
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
FIXTURES = HERE / 'fixtures' / 'a11-1101' / 'maps'
BUILDS = ('159', '160')
PAGES = ('empty-one', 'empty-two', 'none-one', 'none-two', 'named-one', 'named-two', 'role-img', 'no-href', 'labelled-area', 'hidden-image', 'in-text')
SAID = ('readThrough', 'links', 'graphics')

SAY = """import json, sys, time
sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
said = []
for tree in json.load(sys.stdin):
    lists = sweeper.sweep_snapshot(tree, nvda)['lists']
    sweeper.start_from()
    doc = nvda.livepage.LivePage(session=sweeper.SweepSession(tree)); doc.b._initialScrollObj = None
    walker = nvda.sweep.Walker(doc, nvda.driver)
    nvda.sweep.anchor_to_top(walker)
    first = walker.perform('control+home')      # the top's line with its containers already entered, as the box's reading has it; `read_through` goes on from there
    lines, _ = nvda.sweep.read_through(walker, deadline=time.time() + 60)
    said.append({'readThrough': [first, *lines], 'links': lists['links'], 'graphics': lists['graphics']})
print(json.dumps(said))"""


def tree(build, page):
    with gzip.open(FIXTURES / build / f'{page}.json.gz', 'rt') as f: return dict(axtree.Converter().convert(json.load(f)), t=0, sel=None, page=1)


def say(trees):
    out = subprocess.run([str(PYTHON), '-I', '-c', SAY, str(HERE)], input=json.dumps(trees), cwd=HERE, capture_output=True, text=True, timeout=600, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout.splitlines()[-1])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Areas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = [(build, page) for build in BUILDS for page in PAGES]
        cls.said = dict(zip(keys, say([tree(*key) for key in keys])))
        cls.nvda = json.loads((FIXTURES / 'nvda.json').read_text())

    def test_what_is_read_and_listed_is_nvdas(self):
        for (build, page), said in self.said.items():
            for kind in SAID:
                with self.subTest(build=build, page=page, kind=kind): self.assertEqual(said[kind], self.nvda[page][kind])


if __name__ == '__main__': unittest.main()
