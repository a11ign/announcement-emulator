"""A11-1189: no part of NVDA's `Control+Home` reaches the page, so a page's listener that any key uses up is still there for the Tab it was for.

The walk's test keeps the whole key combination from the page (sample-suite/tests/corpus/start.ts `nvdasControlHome`). Here: the words of the runtime with real NVDA over the generated page of
sample-suite/pages/a11-1189. What the page hears is tested in sample-suite/tests/field/a11-1113-as-the-boxes.spec.ts. Skipped where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is
missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven
from test_a11_1113_as_the_boxes import DRIVE, NODE, SUITE

CASES = {'once-on-any-key': {'folder': 'a11-1189', 'start': True, 'tabs': 2}}


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class NvdasControlHomeIsNoKeyOfThePage(unittest.TestCase):
    def test_the_listener_is_there_for_the_tab_it_was_for(self):
        got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(SUITE), json.dumps(CASES))['once-on-any-key']
        self.assertEqual(got['errors'], [])
        self.assertEqual([move['repeat'] for move in got['focus']], ['About, link, focused, linked, same page', 'Consent, dialog, focused'])      # About: NVDA's caret after `Control+Home` is inside Home


if __name__ == '__main__': unittest.main()
