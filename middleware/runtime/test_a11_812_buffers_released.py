"""A11-812: the reader holds one virtual buffer, the live one, however often the tree is read again and whichever document came before. Each read built a new buffer and the old ones stayed: about 235 MB a page.

Run through NVDA's source where it is installed, over the snapshot of `fixtures/a11-770/nav-buttons` (its focus on the last node, a button)."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
import api, driver, treeInterceptorHandler
snap = json.load(open(sys.argv[1])); snap = dict(snap, sel=None, t=0)
target = len(snap['nodes']) - 1
snap['focusIx'] = target

def held(doc):
    return {'buffers': len(driver.L.buffers), 'live': list(driver.L.buffers) == [doc.b._h], 'table': len(treeInterceptorHandler.runningTable),
            'caret': doc.b.makeTextInfo('caret')._startOffset, 'focus': api.getFocusObject().IAccessibleObject.pn.raw.get('uid')}

first = nvda.live.LiveDoc(session=predictor_nvda.SnapshotSession(snap))
first.gain_focus()
driver.set_caret(first.b, driver.L.buffers[first.b._h].root.length - 1)      # on the last line, so that a buffer that lost the caret shows it
before = held(first)
for _ in range(20): first.refresh_in_place()
after = held(first)
second = nvda.live.LiveDoc(session=predictor_nvda.SnapshotSession(snap))
second.gain_focus()
print(json.dumps({'before': before, 'after': after, 'second': held(second), 'target': snap['nodes'][target]['uid']}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ReplacedBuffers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def assert_only_the_live_buffer(self, held):
        self.assertEqual((held['buffers'], held['live'], held['table']), (1, True, 1))

    def test_a_document_read_again_holds_one_buffer(self):
        self.assert_only_the_live_buffer(self.found['after'])

    def test_the_next_document_releases_the_last_buffer_of_the_one_before(self):
        self.assert_only_the_live_buffer(self.found['second'])

    def test_the_caret_and_the_focus_are_kept(self):
        before, after = self.found['before'], self.found['after']
        self.assertGreater(before['caret'], 0)      # a caret left at the start would be kept by a buffer that lost it
        self.assertEqual((after['caret'], after['focus']), (before['caret'], self.found['target']))
        self.assertEqual(self.found['second']['focus'], self.found['target'])


if __name__ == '__main__': unittest.main()
