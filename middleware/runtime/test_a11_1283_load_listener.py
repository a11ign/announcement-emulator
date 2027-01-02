"""A11-1283: NVDA builds its buffer after the page's `load` and `pageshow` handlers have run, so a click listener they start is in it though the runtime had read the loaded page before (18104). The trees are made from
fixtures/a11-770/nav-buttons and given to the predictor with NVDA; the banner is what the page listens on. The made pages of sample-suite/pages/a11-1283 are read in a real Chromium by test_a11_1283_made_pages.py."""
import json, os, subprocess, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))

# [listening, why the tree was read, the document (1, 2), had it loaded]
BEFORE = [False, ['installed', 'loadComplete'], 1, True]
CASES = {
    'with load and pageshow': [BEFORE, [True, ['load', 'pageshow'], 1, True]],
    'with pageshow alone': [BEFORE, [True, ['pageshow'], 1, True]],
    'with load alone': [BEFORE, [True, ['load'], 1, True]],
    'added where no tree came with the note': [BEFORE, [True, ['mutation'], 1, True]],
    'there from the first tree': [[True, ['loadComplete'], 1, True], [True, ['load', 'pageshow'], 1, True]],
    'added after the load': [BEFORE, [False, ['load', 'pageshow'], 1, True], [True, ['mutation'], 1, True]],
    'added by the time a frame loads': [BEFORE, [False, ['pageshow'], 1, True], [True, ['load'], 1, True]],
    'after a frame loaded while the page had not': [[False, ['installed'], 1, False], [False, ['load', 'pageshow'], 1, False], BEFORE, [True, ['load', 'pageshow'], 1, True]],
    'in the next document': [[False, ['load', 'pageshow'], 1, True], [False, ['loadComplete'], 2, True], [True, ['load', 'pageshow'], 2, True]],
}

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor.predictor import Predictor

def read(listening, why, document, loaded, t):
    snap = json.load(open(sys.argv[1]))
    nodes = snap['nodes']
    for n in nodes: n['defaultActionVerb'] = 'clickAncestor'
    if listening: next(n for n in nodes if n['role'] == 'banner')['defaultActionVerb'] = 'click'
    nodes[0]['uid'] += 10000 * (document - 1)
    nodes[0]['docLoaded'] = loaded
    next(n for n in nodes if n['role'] == 'link')['name'] = f'page {document}'      # a page that lists as the one before it is not swept again
    return dict(snap, sel=None, t=t, page=1, why=why)

def listed(reads):
    records = []
    predictor = Predictor(records.append, sweeps=True)
    for n, made in enumerate(reads): predictor.on_snapshot(read(*made, 1000 + 100 * n))
    predictor.finish()
    last = [r for r in records if r['kind'] == 'sweep'][-1]
    return 'clickable' in json.dumps(last['lists'])

print(json.dumps({name: listed(reads) for name, reads in json.loads(sys.argv[2]).items()}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AListenerTheLoadStarts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json'), json.dumps(CASES)], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.listed = json.loads(out.stdout.splitlines()[-1])

    def test_is_in_the_buffer_when_it_comes_with_the_load(self):
        self.assertTrue(self.listed['with load and pageshow'])

    def test_is_in_the_buffer_when_it_comes_with_either_alone(self):
        self.assertTrue(self.listed['with pageshow alone'])
        self.assertTrue(self.listed['with load alone'])

    def test_is_there_where_the_first_tree_had_it(self):
        self.assertTrue(self.listed['there from the first tree'])

    def test_is_not_when_the_page_adds_it_after_the_load(self):
        self.assertFalse(self.listed['added after the load'])
        self.assertFalse(self.listed['added by the time a frame loads'])
        self.assertFalse(self.listed['added where no tree came with the note'])

    def test_is_in_the_buffer_though_a_frame_had_loaded_before_the_page(self):
        self.assertTrue(self.listed['after a frame loaded while the page had not'])

    def test_is_in_the_buffer_of_the_next_document(self):
        self.assertTrue(self.listed['in the next document'])


if __name__ == '__main__':
    unittest.main()
