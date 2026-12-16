"""A11-627: Chromium takes an `aria-hidden` mark back once the focus has been among what it hides, and keeps it back. The runtime sweeps the last tree of a page's state, which is often the one a test's Tabs left, so its lists held
what the fleet's NVDA, which lists a page it has just loaded, does not: timeanddate.com's world clock names every cell by a header that held two hidden <select>s.

`fixtures/aria-hidden-discarded/tree.json.gz` is what `axtree.fetch` reads of `aria-hidden-discarded.html`, made up for this, in Chromium 160.0.8195.19 after four Tabs: into a hidden form, to a link in a hidden block and on
out of both. A third hidden block, which the focus did not reach, is in no tree."""
import json, os, subprocess, unittest

import predict
from test_axtree import converted
from test_modal_at_load import read_for_a_sweep
from test_replay import DOWNLOADS, HAVE, PYTHON

FIXTURE = ('aria-hidden-discarded', 'tree.json.gz')


def names(nodes): return [(n['role'], n.get('name')) for n in nodes if n['role'] not in ('inlineTextBox', 'staticText')]


class TheTreeAfterTheFocusHasBeenInAHiddenPart(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tree = converted(*FIXTURE)

    def test_the_parts_the_page_hides_are_marked_at_their_top(self):
        self.assertEqual(names(n for n in self.tree['nodes'] if n.get('ariaHidden')), [('form', None), ('genericContainer', None)])

    def test_a_sweep_leaves_them_out_and_what_is_below_them(self):
        nodes = read_for_a_sweep(dict(self.tree, sel=None, url='http://times.test/'))
        self.assertEqual([x for x in names(nodes) if x[0] != 'rootWebArea'], [('main', None), ('table', None), ('row', None), ('columnHeader', 'Current times Table settings'), ('heading', 'Current times'), ('row', None), ('cell', 'Accra'),
                                                              ('link', 'Accra'), ('cell', '22:03'), ('button', 'After the table')])
        listed = {n['ix'] for n in nodes}
        self.assertEqual([kid for n in nodes for kid in n.get('childrenIx', []) if kid not in listed], [])

    def test_the_part_that_holds_the_focus_stays(self):
        select = next(n for n in self.tree['nodes'] if n['role'] == 'comboBoxSelect')
        nodes = predict.without_aria_hidden(self.tree['nodes'], select['ix'])
        self.assertEqual([n['name'] for n in nodes if n['role'] in ('comboBoxSelect', 'link')], ['Sort By:', 'Accra'])

    def test_the_speech_of_a_focus_move_is_made_from_the_whole_tree(self):
        nodes, _ = predict.SnapshotSession(dict(self.tree, sel=None, url='http://times.test/')).dump()
        self.assertEqual(len(nodes), len(self.tree['nodes']))


SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import axtree, predict, sweeper
tree = axtree.Converter().convert(json.load(gzip.open(sys.argv[1], 'rt')))
print(json.dumps(sweeper.sweep_snapshot(dict(tree, sel=None, url='http://times.test/', t=0), predict.boot_nvda())['lists']))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_a_cell_is_named_by_the_header_as_the_page_showed_it_and_nothing_hidden_is_listed(self):
        here = os.path.dirname(os.path.abspath(__file__))
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(here, 'fixtures', *FIXTURE)], cwd=here, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        lists = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual(lists['links'], ['table, with 2 rows and 2 columns, row 2, Current times, column 1, Accra, link'])
        self.assertEqual(lists['formFields'], ['After the table, button'])


class Marks(unittest.TestCase):
    def test_chromium_takes_no_mark_from_the_body(self):
        import axtree
        self.assertFalse(axtree.is_aria_hidden({'tag': 'body', 'attrs': {'aria-hidden': 'true'}}))
        self.assertTrue(axtree.is_aria_hidden({'tag': 'div', 'attrs': {'aria-hidden': 'TRUE'}}))
        self.assertFalse(axtree.is_aria_hidden({'tag': 'div', 'attrs': {'aria-hidden': 'false'}}))


if __name__ == '__main__': unittest.main()
