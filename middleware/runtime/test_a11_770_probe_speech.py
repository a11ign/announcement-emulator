"""A11-770: the form-field probe leaves what NVDA has announced of the caret's containers as it was.

The fleet's browser takes the probe's Enter on a control announced `collapsed`, so the next move to a sibling in the same landmark and list is spoken without them again. Here a sweep is made from a tree alone: the Enter is refused, NVDA's
fall-through speaks the tree's own focus (a control in other containers) and the next move said the landmark and the list again, on every control after a collapsed one (18103's navigation: the fleet's list has them on its first button
alone). Stand-ins for the document in the first tests; `fixtures/a11-770/nav-buttons/snapshot.json` (the tree of `sample-suite/pages/a11-770/nav-buttons.html`: a banner holding a list with a link the tree has the focus on, and a
navigation of four collapsed buttons) goes through the real sweep and NVDA's source where it is installed."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / 'q3'))
import sweep
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS
from test_probe_caret import Walker

HERE = os.path.dirname(os.path.abspath(__file__))


class Announced:
    """NVDA's `speakTextInfoState` of the document, as far as the probe is concerned: whichever object it is, it is the one the document had."""


class SpokenContext(unittest.TestCase):
    def walker(self, announced=None):
        w = Walker(caret=10); w.d.b._speakTextInfoState = announced if announced is not None else Announced()
        return w

    def test_the_announced_containers_are_those_before_the_probe_when_the_probe_spoke_others(self):
        w, before = self.walker(), None
        before = w.d.b._speakTextInfoState
        perform = w.perform
        def speaking(key):      # the refused Enter: NVDA speaks the tree's own focus and keeps what it announced of it
            if key == 'enter': w.d.b._speakTextInfoState = Announced()
            return perform(key)
        w.perform = speaking
        sweep.disclosure_probe(w, 'Select country, combo box, collapsed, US')
        self.assertIs(w.d.b._speakTextInfoState, before)

    def test_a_document_that_announced_nothing_is_not_given_a_state(self):
        w = Walker(caret=10)
        sweep.disclosure_probe(w, 'Select country, combo box, collapsed, US')
        self.assertFalse(hasattr(w.d.b, '_speakTextInfoState'))

    def test_a_control_that_is_not_probed_keeps_the_state(self):
        w = self.walker(); before = w.d.b._speakTextInfoState
        self.assertIsNone(sweep.disclosure_probe(w, 'Refund policy, button'))
        self.assertIs(w.d.b._speakTextInfoState, before)


SWEEP = """import json, sys
sys.path.insert(0, '.')
import sweeper
from predictor import nvda
snap = json.load(open(sys.argv[1]))
found = sweeper.sweep_snapshot(dict(snap, sel=None, t=0), nvda.boot_nvda())
print(json.dumps({'formFields': found['lists']['formFields'], 'walk': found['walks']['formField']}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_the_first_button_of_the_navigation_has_its_containers_and_the_next_ones_do_not(self):
        fields = self.found['formFields']
        self.assertEqual(fields[0], 'banner landmark, Primary navigation, navigation landmark, list, with 4 items, Store, button, collapsed')
        self.assertEqual(fields[1:4], ['Company, button, collapsed', 'Support, button, collapsed', 'Products, button, collapsed'])
        self.assertEqual(len(fields), 5)

    def test_the_walk_ends_at_the_top(self):
        self.assertEqual(self.found['walk']['prevStop'], 'exhausted')


if __name__ == '__main__': unittest.main()
