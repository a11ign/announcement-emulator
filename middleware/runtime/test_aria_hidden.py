"""A11-627: Chromium takes an `aria-hidden` mark back once the focus has been among what it hides, and keeps it back. The runtime sweeps the last tree of a page's state, which is often the one a test's Tabs left, so its lists held
what the fleet's NVDA, which lists a page it has just loaded, does not: timeanddate.com's world clock names every cell by a header that held two hidden <select>s.

`fixtures/aria-hidden-discarded/tree.json.gz` is what `page_raw.fetch` reads of `aria-hidden-discarded.html`, made up for this, in Chromium 160.0.8195.19 after six Tabs: into a hidden form, to a link in a hidden block, to two
buttons in a hidden box that is not itself in the tree, and on out of them all. A fourth hidden block, which the focus did not reach, is in no tree."""
import json, os, subprocess, types, unittest

import page_dom
from predictor import modals, nvda, trees
from predictor.predictor import Predictor
from test_axtree import converted
from test_modal_at_load import read_for_a_sweep
from test_pure import node, snap
from test_replay import DOWNLOADS, HAVE, PYTHON

FIXTURE = ('aria-hidden-discarded', 'tree.json.gz')


def names(nodes): return [(n['role'], n.get('name')) for n in nodes if n['role'] not in ('inlineTextBox', 'staticText')]


class TheTreeAfterTheFocusHasBeenInAHiddenPart(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tree = converted(*FIXTURE)

    def test_each_node_of_a_hidden_part_is_marked_with_the_element_that_hides_it(self):
        marked = [n for n in self.tree['nodes'] if n.get('ariaHidden') and n['role'] not in ('inlineTextBox', 'staticText')]
        self.assertEqual(names(marked), [('form', None), ('labelText', None), ('comboBoxSelect', 'Sort By:'), ('menuListOption', 'City'), ('genericContainer', None), ('link', 'Table settings'),
                                         ('button', 'One'), ('button', 'Two')])
        marks = [n['ariaHidden'] for n in marked]
        self.assertEqual(marks, [marks[0]] * 4 + [marks[4]] * 2 + [marks[6]] * 2)
        self.assertEqual(len(set(marks)), 3)

    def test_a_sweep_leaves_them_out_and_what_is_below_them(self):
        nodes = read_for_a_sweep(dict(self.tree, sel=None, url='http://times.test/'))
        self.assertEqual([x for x in names(nodes) if x[0] != 'rootWebArea'], [('main', None), ('table', None), ('row', None), ('columnHeader', 'Current times Table settings'), ('heading', 'Current times'), ('row', None), ('cell', 'Accra'),
                                                              ('link', 'Accra'), ('cell', '22:03'), ('button', 'After the table')])
        listed = {n['ix'] for n in nodes}
        self.assertEqual([kid for n in nodes for kid in n.get('childrenIx', []) if kid not in listed], [])

    def test_the_part_that_holds_the_focus_stays(self):
        select = next(n for n in self.tree['nodes'] if n['role'] == 'comboBoxSelect')
        nodes = trees.without_aria_hidden(self.tree['nodes'], select['ix'])
        self.assertEqual([n['name'] for n in nodes if n['role'] in ('comboBoxSelect', 'link')], ['Sort By:', 'Accra'])

    def test_what_one_mark_hid_stays_together_when_the_focus_is_in_it(self):
        one = next(n for n in self.tree['nodes'] if n.get('name') == 'One' and n['role'] == 'button')
        nodes = trees.without_aria_hidden(self.tree['nodes'], one['ix'])
        self.assertEqual([n['name'] for n in nodes if n['role'] == 'button'], ['One', 'Two', 'After the table'])

    def test_the_speech_of_a_focus_move_is_made_from_the_whole_tree(self):
        nodes, _ = nvda.SnapshotSession(dict(self.tree, sel=None, url='http://times.test/')).dump()
        self.assertEqual(len(nodes), len(self.tree['nodes']))


def page(*kids, nodes):
    return snap([node(0, 'rootWebArea', kids=kids), *nodes])


class BesideADialog(unittest.TestCase):
    def test_a_dialog_whose_only_company_is_hidden_is_swept_as_the_dialog_alone(self):
        tree = page(1, 3, nodes=[node(1, 'genericContainer', kids=[2], ariaHidden=7), node(2, 'button', 'Open'), node(3, 'dialog', 'Cookies', kids=[4]), node(4, 'button', 'Accept')])
        tree['nodes'] = [dict(n, depth=depth) for n, depth in zip(tree['nodes'], (0, 1, 2, 1, 2))]
        self.assertEqual(names(read_for_a_sweep(tree)), [('dialog', 'Cookies'), ('button', 'Accept')])


class StatesOfAPageThatHides(unittest.TestCase):
    """Which trees are one state to a sweep goes by what a sweep reads of them."""
    def slides(self, hidden):
        return page(1, 3, nodes=[node(1, 'genericContainer', kids=[2], **({'ariaHidden': 7} if hidden == 1 else {})), node(2, 'link', 'one'),
                                 node(3, 'genericContainer', kids=[4], **({'ariaHidden': 8} if hidden == 3 else {})), node(4, 'link', 'two')])

    def test_two_that_hide_different_parts_differ(self):
        for signature in (trees.tree_signature, trees.listed_signature):
            self.assertNotEqual(signature(self.slides(1)), signature(self.slides(3)))

    def test_one_with_a_hidden_part_put_back_is_the_one_without_it(self):
        loaded = page(3, nodes=[node(3, 'genericContainer', kids=[4]), node(4, 'link', 'two')])
        for read in (trees.tree_signature, trees.listed_signature, trees.content_nodes):
            self.assertEqual(read(self.slides(1)), read(loaded))


    def test_a_hidden_part_that_holds_the_focus_makes_another_state(self):
        loaded = page(1, nodes=[node(1, 'link', 'one')])
        opened = dict(page(1, 2, nodes=[node(1, 'link', 'one'), node(2, 'genericContainer', kids=[3], ariaHidden=7), node(3, 'link', 'two')]), focusIx=3)
        for signature in (trees.tree_signature, trees.listed_signature):
            self.assertNotEqual(signature(opened), signature(loaded))

    def test_a_dialog_beside_a_page_that_is_hidden_hides_it_as_one_alone_does(self):
        loaded = page(1, nodes=[node(1, 'main', kids=[2, 3]), node(2, 'link', 'one'), node(3, 'link', 'two')])
        asked = dict(page(1, 4, nodes=[node(1, 'main', kids=[2, 3], ariaHidden=7), node(2, 'link', 'one'), node(3, 'link', 'two'), node(4, 'dialog', 'Cookies', kids=[5]), node(5, 'button', 'Accept')]), focusIx=5)
        self.assertTrue(modals.hides_the_page(asked, loaded, asked['t'] - modals.NOTICE_BEFORE_THE_READ_MS - 1))      # past the fleet's read (A11-686)

    def test_the_fullest_tree_of_a_state_is_the_one_with_most_to_sweep(self):
        shown = page(1, 2, nodes=[node(1, 'link', 'one'), node(2, 'link', 'two')])
        padded = page(1, 2, nodes=[node(1, 'link', 'one'), node(2, 'genericContainer', kids=[3, 4], ariaHidden=7), node(3, 'link', 'two'), node(4, 'link', 'three')])
        state = {'snap': shown, 'fullest': shown, 'last': shown, 'trees': 0, 'seen': 0, 't': 0, 'trigger': 'load'}
        Predictor.keep_in_state(types.SimpleNamespace(dialog_read_from=lambda page, snap: None, seen_now=lambda: 0), types.SimpleNamespace(state=state), padded)
        self.assertIs(state['fullest'], shown)


SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import axtree, sweeper
from predictor import modals, nvda, trees
from predictor.predictor import Predictor
tree = axtree.Converter().convert(json.load(gzip.open(sys.argv[1], 'rt')))
print(json.dumps(sweeper.sweep_snapshot(dict(tree, sel=None, url='http://times.test/', t=0), nvda.boot_nvda())['lists']))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_a_cell_is_named_by_the_header_as_the_page_showed_it_and_nothing_hidden_is_listed(self):
        here = os.path.dirname(os.path.abspath(__file__))
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(here, 'fixtures', *FIXTURE)], cwd=here, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        lists = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual(lists['links'], ['table, with 2 rows and 2 columns, row 2, Current times, column 1, Accra, link'])
        self.assertEqual(lists['formFields'], [])      # the only button is the last element of the page, where Control+End leaves the caret: the fleet's walks (A11-738) go back from it and then on from the top, and neither reaches an element that starts where the caret is


class Marks(unittest.TestCase):
    def test_chromium_takes_no_mark_from_the_body(self):
        self.assertFalse(page_dom.is_aria_hidden({'tag': 'body', 'attrs': {'aria-hidden': 'true'}}))
        self.assertTrue(page_dom.is_aria_hidden({'tag': 'div', 'attrs': {'aria-hidden': 'TRUE'}}))
        self.assertFalse(page_dom.is_aria_hidden({'tag': 'div', 'attrs': {'aria-hidden': 'false'}}))

    def test_an_attribute_with_no_value_hides_nothing(self):
        self.assertFalse(page_dom.is_aria_hidden({'tag': 'div', 'attrs': {'aria-hidden': None}}))      # as `page_dom.Dom` gives `<div aria-hidden>`


if __name__ == '__main__': unittest.main()
