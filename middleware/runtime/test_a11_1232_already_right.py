"""A11-1232: two parts of the ticket that Foresay already had right, each held here.

* A radio group that takes the focus and passes it to its checked radio within the press is no stop of the walk (exam 8's 19142, Tab stop 11: the group at 7940 ms and the radio at 7941 ms; A11-1054).
* A `data-mathml` attribute is said by neither. NVDA asks for it (`ia2Web.py:405`), and Chromium never gives it (`BrowserAccessibilityComWin::get_attributesForNames` answers `S_FALSE`): the boxes said `Then, , follows` of the page.
  The second part needs the emulator's virtualenv and NVDA's source (`setup.sh`, or the bundle)."""
import gzip, json, subprocess, tempfile, unittest

from test_a11_1054_one_stop_a_tab import move, tab
from test_a11_909_silent_tab import Telling, tree
from test_a11_1169_math import BOXES, RAWS, READ, phrases
from test_replay import DOWNLOADS, HAVE, HERE, PYTHON, ROOT

PAGE = 'role-data-mathml'
GROUP, RADIO = 3, 4


class ARadioGroupThatPassesItsFocusOn(Telling):
    def test_the_group_is_no_stop_and_the_radio_is(self):
        self.run_page(dict(tree(1), doc='one'), tab(7900), move(7940, uid=GROUP), move(7941, uid=RADIO), dict(tree(10_000), doc='one'))
        self.assertEqual([r['stopAt'] for r in self.records if r['kind'] == 'focus-passed'], [7940])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class DataMathml(unittest.TestCase):
    def test_a_formula_in_the_attribute_alone_is_said_as_the_boxes_said_it(self):
        with tempfile.NamedTemporaryFile(suffix='.json.gz') as pages:
            pages.write(gzip.compress(json.dumps({PAGE: RAWS[PAGE]}).encode())); pages.flush()
            script = READ % {'here': str(HERE), 'emu': str(ROOT / 'emu'), 'pages': pages.name}
            out = subprocess.run([str(PYTHON), '-I', '-c', script], capture_output=True, text=True, env={'EMU_DOWNLOADS': str(DOWNLOADS), 'PATH': '/usr/bin:/bin'}, timeout=300)
        if out.returncode: raise RuntimeError(out.stderr[-3000:])
        said = json.loads(out.stdout.splitlines()[-1])[PAGE]['read-through']
        self.assertIn('data-mathml', json.dumps(RAWS[PAGE]))
        self.assertEqual(phrases(said), phrases(json.loads(BOXES.read_text())[PAGE]['read-through']))


if __name__ == '__main__': unittest.main()
