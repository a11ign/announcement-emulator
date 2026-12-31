"""A11-1157: as NVDA renders a section again, a child it reuses has no text in it yet, so a named section of which all that has text is reused gets its name before its content (gecko_ia2.cpp:1291; rules.md `named-while-empty`),
until it is rendered again with something new in it that has text.

`sample-suite/pages/a11-1157/named-while-empty.html` changes its panels once NVDA has scrolled. `fixtures/a11-1157/nvda.json` is what the fleet's NVDA said of it, `named-while-empty.json.gz` its trees in Chromium 160 (`read.py`
beside the page). The words need NVDA, and skip without it."""
import copy, gzip, json, pathlib, unittest

from node_facts import NAMED_WHILE_EMPTY
from predictor import read_again
from test_a11_1158_rendered_alone import last_tree, said
from test_a11_883_clickable import node, tree
from test_replay import HAVE

FIXTURES = pathlib.Path(__file__).resolve().parent / 'fixtures' / 'a11-1157'

PANEL = 1


def text(uid, name): return node(uid, 'staticText', name=name)
def words(uid): return node(uid, 'genericContainer', text(uid + 1, 'words'))
def bare(uid): return node(uid, 'genericContainer')
def panel(*kids, name='Panel', **more): return tree(node(PANEL, 'genericContainer', *kids, name=name, **more))


def marked(*trees):
    """The uids named while empty in the last of `trees`, read one after another."""
    kept = [copy.deepcopy(made) for made in trees]
    for before, after in zip(kept, kept[1:]): read_again.keep_read_words(before, after)
    return {n['uid'] for n in kept[-1]['nodes'] if n.get(NAMED_WHILE_EMPTY)}


class NamedWhileEmpty(unittest.TestCase):
    def test_a_named_section_is_named_where_a_part_with_no_text_comes_or_goes(self):
        self.assertEqual(marked(panel(words(10)), panel(words(10), bare(20))), {PANEL})
        self.assertEqual(marked(panel(words(10), bare(20)), panel(words(10))), {PANEL})

    def test_and_where_a_part_with_text_goes(self):
        self.assertEqual(marked(panel(words(10), words(20)), panel(words(10))), {PANEL})

    def test_not_where_a_part_with_text_comes(self):
        self.assertEqual(marked(panel(words(10)), panel(words(10), words(20))), set())

    def test_not_where_it_holds_text_itself_or_what_is_never_reused(self):
        for own in (text(30, 'own'), node(30, 'link', text(31, 'go'), name='go'), node(30, 'heading', text(31, 'title'), name='title')):
            self.assertEqual(marked(panel(words(10), own), panel(words(10), own, bare(20))), set(), own['role'])

    def test_text_of_space_alone_is_none(self):
        self.assertEqual(marked(panel(words(10), text(30, ' ')), panel(words(10), text(30, ' '), bare(20))), {PANEL})

    def test_not_where_nothing_rendered_it_again_or_it_has_no_name(self):
        self.assertEqual(marked(panel(words(10)), panel(words(10))), set())
        self.assertEqual(marked(panel(words(10), name=None), panel(words(10), bare(20), name=None)), set())

    def test_not_one_that_is_new(self):
        empty = tree(node(PANEL, 'genericContainer', name='Panel'))
        self.assertEqual(marked(tree(node(50, 'genericContainer', words(10))), tree(node(50, 'genericContainer', words(10), node(PANEL, 'genericContainer', words(20), name='Panel')))), set())
        self.assertEqual(marked(empty, panel(words(10))), set())

    def test_it_stays_until_it_is_rendered_again_with_text(self):
        first, named = panel(words(10)), panel(words(10), bare(20))
        self.assertEqual(marked(first, named, named), {PANEL})
        self.assertEqual(marked(first, named, panel(words(10), bare(20), words(40))), set())

    def test_a_tree_read_while_the_page_loads_is_no_buffer(self):
        loading = panel(words(10)); loading['nodes'][0]['docLoaded'] = False
        self.assertEqual(marked(loading, panel(words(10), bare(20))), set())

    def test_nor_is_one_whose_document_loads_again(self):
        going = panel(words(10), bare(20)); going['nodes'][0]['docLoaded'] = False
        self.assertEqual(marked(panel(words(10)), going), set())


@unittest.skipUnless(HAVE, 'needs NVDA')
class TheBoxesPage(unittest.TestCase):
    def test_each_panel_is_read_as_the_boxes_read_it(self):
        with gzip.open(FIXTURES / 'named-while-empty.json.gz', 'rt') as f: reads = json.load(f)
        self.assertEqual(said([last_tree(reads)])[0]['landmarks'], json.loads((FIXTURES / 'nvda.json').read_text())['landmarks'])


if __name__ == '__main__': unittest.main()
