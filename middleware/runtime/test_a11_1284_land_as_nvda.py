"""A11-1284: the walk lands on its field as the box does, and what NVDA's code then says.

Where a box is left is tested in sample-suite/tests/field/a11-1284-land-as-nvda.spec.ts. Here: the words of the runtime with real NVDA over two generated pages of sample-suite/pages/a11-1284, in the box's window, driven as
test_a11_1123_reach_as_nvda.py drives its own. A field the page moved as it was scrolled to is said on the screen, and one that no scroll brings into the window is still said off it."""
import json, sys, unittest

from test_a11_1123_reach_as_nvda import DRIVE, HAVE, NODE, PYTHON, RUNTIME, SUITE, driven

PAGES = ('grows', 'fixed-above')


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class AsNvdaLandsOnIt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(SUITE), json.dumps(PAGES), 'a11-1284', '1912', '948')
        print(json.dumps({name: got['focus'] for name, got in cls.got.items()}, indent=1), file=sys.stderr)      # the words, for the pull request

    def told(self, name):
        self.assertEqual(self.got[name]['errors'], [], name)
        return ' / '.join(self.got[name]['focus'])

    def test_a_field_the_page_moved_is_said_on_the_screen(self):
        self.assertIn('Email', self.told('grows'))
        self.assertNotIn('off screen', self.told('grows'))

    def test_a_field_no_scroll_brings_in_is_said_off_the_screen(self):
        self.assertIn('Email', self.told('fixed-above'))
        self.assertIn('off screen', self.told('fixed-above'))


if __name__ == '__main__':
    unittest.main()
