"""A11-765: the form-field probe (Enter on a control announced `collapsed`, NVDA+Tab, Escape) leaves the caret where it was.

18439's backward walk stopped after 6 of its 33 form fields: the probe's Enter was refused (a sweep is made from a tree, with no browser), NVDA's fall-through took the caret to the tree's own focus, a button near the top of the
page, and the next `shift+f` said "no previous form field". The fleet's browser focuses the control and leaves the caret on it, so its walk went on backwards. Stand-ins for the buffer: nothing of NVDA runs."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / 'q3'))
import sweep
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

LINES = [(0, 10, 'Skip, button\n'), (10, 40, 'Select country, combo box, collapsed\n'), (40, 60, 'Refund policy, button\n')]


class Doc:
    def __init__(self, caret): self.sel = [caret, caret]; self.b = self
    def caret(self): return tuple(self.sel)
    def place_caret(self, text):
        for start, end, line in LINES:
            if text in line: self.sel = [start, start]; return
        raise RuntimeError('marker not found')


class Driver:
    def __init__(self): self.set_to = []
    @staticmethod
    def line_at(b, offset): return next(line for line in LINES if line[0] <= offset < line[1])
    def set_caret(self, b, offset): self.set_to.append(offset); b.sel = [offset, offset]


class Walker:
    """A walker whose Enter, with no browser to take it, puts the caret on the tree's own focus (offset 0)."""
    def __init__(self, caret, moved_by=('enter',)):
        self.d = Doc(caret); self.driver = Driver(); self.keys = []; self.moved_by = moved_by
    def perform(self, key):
        self.keys.append(key)
        if key in self.moved_by: self.d.sel = [0, 0]
        return ''


class Probe(unittest.TestCase):
    def test_the_caret_is_where_it_was_after_the_probe(self):
        w = Walker(caret=10)
        self.assertTrue(sweep.disclosure_probe(w, 'Select country, combo box, collapsed, US'))
        self.assertEqual(w.keys, ['enter', 'nvda+tab', 'escape'])
        self.assertEqual(w.d.caret(), (10, 10))

    def test_a_caret_the_probe_did_not_move_is_not_set_again(self):
        w = Walker(caret=10, moved_by=())
        sweep.disclosure_probe(w, 'Select country, combo box, collapsed, US')
        self.assertEqual((w.d.caret(), w.driver.set_to), ((10, 10), []))

    def test_a_control_that_is_not_collapsed_is_not_probed_and_the_caret_stays(self):
        w = Walker(caret=40)
        self.assertIsNone(sweep.disclosure_probe(w, 'Refund policy, button'))
        self.assertEqual((w.keys, w.d.caret()), ([], (40, 40)))

    def test_a_caret_with_no_line_text_is_left_alone(self):
        w = Walker(caret=10); w.d.sel = [10, 10]
        sweep.put_caret_back(w, (10, ''))
        self.assertEqual((w.d.caret(), w.driver.set_to), ((10, 10), []))

    def test_the_same_offset_on_another_line_is_looked_for_by_its_text(self):
        w = Walker(caret=10, moved_by=())
        sweep.put_caret_back(w, (10, 'Refund policy, button\n'))
        self.assertEqual(w.d.caret(), (40, 40))


SWEEP = """import json, sys
sys.path.insert(0, '.')
import sweeper
from predictor import nvda
snap = json.load(open(sys.argv[1]))
found = sweeper.sweep_snapshot(dict(snap, sel=None, t=0), nvda.boot_nvda())
modules = nvda.boot_nvda()
walker = sweeper.read_through_of(dict(snap, sel=None, t=0), modules, 30)[2]
driver, b = walker.driver, walker.d.b
lines = list(driver.lines(b))
print(json.dumps({'formFields': found['lists']['formFields'], 'walk': found['walks']['formField'], 'lines': lines, 'line_at': [driver.line_at(b, start) for start, end, text in lines] + [driver.line_at(b, end - 1) for start, end, text in lines]}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    """`fixtures/collapsed-form-fields/snapshot.json` is the tree of the page `sample-suite/pages/a11-765/collapsed-form-fields.html`: a button the tree has the focus on, three text fields, a collapsed select, and three more text fields. It goes through the real sweep and the real
    driver (`line_at` included), the stand-in's tree with no browser to take the probe's Enter."""
    @classmethod
    def setUpClass(cls):
        here = os.path.dirname(os.path.abspath(__file__))
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(here, 'fixtures', 'collapsed-form-fields', 'snapshot.json')], cwd=here, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_the_backward_walk_goes_on_past_the_collapsed_select_to_the_top_of_the_page(self):
        names = [phrase.split(',')[0] for phrase in self.found['formFields']]
        self.assertEqual(names[:7], ['City', 'Street', 'Select country', 'Email address', 'Last name', 'First name', 'Menu'])

    def test_the_walk_ends_at_the_top_and_not_at_the_select(self):
        self.assertEqual((self.found['walk']['prevStop'], self.found['walk']['prevStopPhrase']), ('exhausted', 'Menu, button'))

    def test_line_at_is_the_line_that_lines_has_at_each_offset(self):
        lines = [tuple(line) for line in self.found['lines']]
        self.assertGreater(len(lines), 5)
        self.assertEqual([tuple(line) for line in self.found['line_at']], lines + lines)


if __name__ == '__main__': unittest.main()
