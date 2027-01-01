"""A11-1195: NVDA's speech sequence holds an empty string where a chunk of white space stands alone between controls in a line that has other words (speech.py:1780-1796, 1890-1898, 910, 192-214, 1213-1220), and the
fleet's record keeps it as an empty piece, with its comma: Remote Access takes out no string (_remoteClient/session.py:427-447), Guidepup joins them all (NVDAClient.js:98-106) (rules.md `empty-piece`).

Pure tests of `phrase`, then the words of the runtime with real NVDA over the generated page sample-suite/pages/a11-1195, then the words the boxes said of A11-1169's pages, commas included. The browser tests skip where
node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, subprocess, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
sys.path.insert(0, str(RUNTIME.parent.parent / 'q3'))
import sweep
from predictor import nvda
from test_a11_1110_typed import HAVE, NODE, PYTHON, driven
from test_a11_1169_math import BOXES, DOWNLOADS, PAGES
from test_a11_1186_editing_hosts import DRIVE

PAGE = RUNTIME.parent / 'sample-suite' / 'pages' / 'a11-1195' / 'pieces.html'
CASES = ('break', 'wrapped', 'group', 'placeholder', 'followed', 'words', 'only', 'links')
FIELD = 'main landmark | Notes, edit, multi line, '
FOCUSED = 'Notes, edit, focused, multi line, '
BUTTON = 'menu button, collapsed, sub Menu'


class ThePhrase(unittest.TestCase):
    def test_an_empty_piece_keeps_its_comma_wherever_it_stands(self):
        for strings, words in ((['  ', 'one', 'two'], ', one, two'), (['one', '  ', 'two'], 'one, , two'), (['one', 'two', '  '], 'one, two,')):
            self.assertEqual(nvda.phrase(strings), words, strings)

    def test_a_zero_width_mark_alone_is_an_empty_piece(self):
        self.assertEqual(nvda.phrase(['one', '\ufeff', 'two']), 'one, , two')

    def test_a_command_between_strings_is_no_piece(self):
        self.assertEqual(nvda.phrase(['one', object(), 'two']), 'one, two')

    def test_one_empty_string_alone_says_nothing(self):
        self.assertEqual(nvda.phrase(['  ']), '')

    def test_two_empty_strings_alone_are_the_comma_between_them(self):
        self.assertEqual(nvda.phrase(['', '']), ',')

    def test_the_sweeps_and_the_focus_moves_keep_the_same_pieces(self):
        said = ['  ', 'one', '  ', 'two', '  ']
        self.assertEqual(sweep.phrase_of([said]), ', one, , two, ')
        self.assertEqual(nvda.phrase(said), sweep.phrase_of([said]).strip())


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), json.dumps(CASES))

    def heard(self, name):
        self.assertEqual(self.got[name]['errors'], [], name)
        return self.got[name]

    def one_stop(self, name):
        got = self.heard(name)
        self.assertEqual((len(got['moves']), len(got['focus'])), (1, 1), (name, got))
        return got['moves'][0], got['focus'][0]

    def test_a_line_break_after_a_button_is_an_empty_last_piece(self):
        for name in ('break', 'wrapped'):
            move, focus = self.one_stop(name)
            self.assertEqual(move, FIELD + 'Name the, ' + BUTTON + ',', name)
            self.assertEqual(focus, FOCUSED + 'Name the, ' + BUTTON + ',', name)
            self.assertTrue(self.heard(name)['fields'][-1].endswith(BUTTON + ','), name)      # the form fields list ends alike

    def test_a_space_alone_in_a_group_is_an_empty_piece(self):
        self.assertIn('grouping, , out of grouping', self.one_stop('group')[0])

    def test_a_placeholder_of_white_space_is_an_empty_piece(self):
        self.assertEqual(self.one_stop('placeholder'), (FIELD + ', blank', FOCUSED + ', blank'))

    def test_the_space_between_two_links_read_on_load_is_an_empty_piece(self):
        self.assertIn('link, Home, , link, Basket', ' | '.join(self.heard('links')['load']))

    def test_where_words_hold_the_line_break_or_it_is_alone_there_is_no_empty_piece(self):
        for name, words in (('followed', 'Name the, ' + BUTTON + ', of the boat'), ('words', 'Name the boat'), ('only', 'blank')):
            with self.subTest(name): self.assertEqual(self.one_stop(name), (FIELD + words, FOCUSED + words))


# The sequences NVDA makes of A11-1169's pages, each written down by `phrase`: the read-through, and NVDA+Tab on each control that takes the focus.
READ = r"""
import gzip, json, os, sys
os.environ['EMU_FLEET_VOICES'] = '1'
sys.path[:0] = [%(here)r, %(emu)r]
import axtree, sweeper
from predictor.nvda import boot_nvda, phrase
modules = boot_nvda()
spy = modules.driver.SPY
def since(start): return [said for said in map(phrase, spy.sequences[start:]) if said]
out = {}
for name, raw in json.loads(gzip.open(%(pages)r).read()).items():
    snap = axtree.Converter().convert(raw); snap['t'] = 0
    start = len(spy.sequences)
    sweeper.start_from()
    sweeper.read_through_of(snap, modules, 60)
    read = since(start)
    stops = []
    for node in snap['nodes']:
        if not node['state'].get('focusable') or node['role'] == 'rootWebArea': continue
        node['state']['focused'] = True
        sweeper.start_from()
        doc = modules.livepage.LivePage(session=sweeper.SweepSession(snap))
        doc.focus_ix = node['ix']; doc.gain_focus(); modules.driver._flush()
        start = len(spy.sequences)
        modules.driver.press(doc.b, 'nvda+tab')
        stops += since(start)[-1:]
    out[name] = {'read-through': read, 'Tab': stops}
print(json.dumps(out))
"""


def once(lines):
    """A line said again at once, which the walk at the end of a page does, counted once."""
    return [line for i, line in enumerate(lines) if not i or line != lines[i - 1]]


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AsTheBoxesWroteThem(unittest.TestCase):
    def test_the_read_through_and_tab_lines_have_the_boxes_commas(self):
        script = READ % {'here': str(RUNTIME), 'emu': str(RUNTIME.parent.parent / 'emu'), 'pages': str(PAGES)}
        out = subprocess.run([str(PYTHON), '-I', '-c', script], capture_output=True, text=True, env={'EMU_DOWNLOADS': str(DOWNLOADS), 'PATH': '/usr/bin:/bin'}, timeout=300)
        self.assertEqual(out.returncode, 0, out.stderr[-3000:])
        said, boxes = json.loads(out.stdout.splitlines()[-1]), json.loads(BOXES.read_text())
        self.assertEqual(sorted(said), sorted(boxes))
        for name, heard in boxes.items():
            for channel in ('read-through', 'Tab'):
                with self.subTest(page=name, channel=channel):
                    self.assertEqual(once(said[name][channel]), once(heard.get(channel, [])))


if __name__ == '__main__': unittest.main()
