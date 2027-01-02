"""A11-1265: NVDA says the containers of what it last spoke are not entered again, and before the first item of a list that is the line of its Control+End. As NVDA renders a node again, a child it reuses has no text in it yet, so a node
that wrote nothing of its own is given a space after its last child where it is interactive or has a name or a description (gecko_ia2.cpp:1315-1324; rules.md `blank-after-reused`): a line of its own, and the last of the
page where that node is the document.

The pages of `sample-suite/pages/a11-1265/` change once NVDA has its buffer. `fixtures/a11-1265/nvda.json` is what the fleet's NVDA said of them, `<page>.json.gz` their trees in Chromium 160 (`read.py` beside the pages). The words
need NVDA, and skip without it."""
import copy, gzip, json, os, pathlib, subprocess, tempfile, unittest
from unittest import mock

from node_facts import RENDERED_WITHOUT_TEXT
from predictor import read_again
from predictor.trees import with_parts
from test_a11_1083_graphics import SAY
from test_a11_1158_rendered_alone import last_tree
from test_a11_883_clickable import node, tree
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = pathlib.Path(__file__).resolve().parent / 'fixtures' / 'a11-1265'
PAGES = ('boxes', 'clicked', 'left', 'nav', 'still', 'after', 'before', 'wrapped')

HOLDER = 1
# `SAY`, and the lists of the walk made under the page's step plan where it has one
PLANNED = SAY.replace("found = sweeper.sweep_snapshot(tree, nvda)['lists']", "swept = sweeper.sweep_snapshot(tree, nvda); found = swept['lists']\n    if 'planned' in swept: found['planned'] = swept['planned']['lists']")


# the length of the buffer built of each tree
LINES = """import json, sys
sys.path.insert(0, sys.argv[1])
from predictor import nvda as predictor_nvda
modules = predictor_nvda.boot_nvda()
import standin
from sweeper import SweepSession
lengths = []
for tree in json.load(sys.stdin):
    doc = modules.livepage.LivePage(session=SweepSession(tree))
    import textInfos
    lengths.append(len(doc.b.makeTextInfo(textInfos.POSITION_ALL).text))
print(json.dumps(lengths))"""


def said(trees):
    out = subprocess.run([str(PYTHON), '-I', '-c', PLANNED, HERE], input=json.dumps(trees), cwd=HERE, capture_output=True, text=True, timeout=900, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout.splitlines()[-1])


def text(uid, name): return node(uid, 'staticText', name=name)
def words(uid): return node(uid, 'genericContainer', text(uid + 1, 'words'))
def bare(uid, **more): return node(uid, 'genericContainer', **more)
def holder(*kids, **more): return tree(node(HOLDER, 'genericContainer', *kids, **more))


def read_in_turn(*trees):
    kept = [copy.deepcopy(made) for made in trees]
    for before, after in zip(kept, kept[1:]): read_again.keep_read_words(before, after)
    return kept[-1]


def marked(*trees):
    """Whether the holder of the last of `trees`, read one after another, was rendered with no text."""
    return any(n.get(RENDERED_WITHOUT_TEXT) for n in read_in_turn(*trees)['nodes'] if n['uid'] == HOLDER)


class RenderedWithoutText(unittest.TestCase):
    def test_where_a_part_with_no_text_comes_or_goes_and_all_with_text_is_reused(self):
        self.assertTrue(marked(holder(words(10)), holder(words(10), bare(20))))
        self.assertTrue(marked(holder(words(10), bare(20)), holder(words(10))))

    def test_not_where_the_document_only_stops_being_busy_which_nvda_is_not_told_of(self):
        def holding(role, **more): return tree(node(HOLDER, role, words(10), **more))
        self.assertTrue(marked(holding('genericContainer', liveBusy=True), holding('genericContainer')))
        self.assertFalse(marked(holding('rootWebArea', liveBusy=True), holding('rootWebArea')))

    def test_not_where_a_part_with_text_comes(self):
        self.assertFalse(marked(holder(words(10)), holder(words(10), words(20))))

    def test_not_where_it_holds_text_itself_white_space_too(self):
        for own in ('own', ' '):
            self.assertFalse(marked(holder(words(10), text(30, own)), holder(words(10), text(30, own), bare(20))), repr(own))

    def test_not_where_it_holds_what_is_never_reused(self):
        link = node(30, 'link', text(31, 'go'), name='go')
        self.assertFalse(marked(holder(words(10), link), holder(words(10), link, bare(20))))

    def test_not_where_the_part_that_comes_has_something_written_for_it_with_no_text_in_it(self):
        for more in ({'name': 'Part'}, {'description': 'about'}, {'value': '5'}, {'defaultActionVerb': 'click'}, {'state': {'focusable': True}}, {'state': {'linked': True}}, {'state': {'editable': True}}):
            self.assertFalse(marked(holder(words(10)), holder(words(10), bare(20, **more))), more)
        for role in ('splitter', 'cell'):
            self.assertFalse(marked(holder(words(10)), holder(words(10), node(20, role))), role)

    def test_not_where_it_holds_a_line_break_or_the_part_that_comes_is_disabled(self):
        broken = node(30, 'lineBreak', name='\n')
        self.assertFalse(marked(holder(words(10), broken), holder(words(10), broken, bare(20))))
        self.assertFalse(marked(holder(words(10)), holder(words(10), bare(20, restriction='disabled'))))

    def test_what_the_page_hides_from_a_screen_reader_is_not_in_the_buffer(self):
        hidden = node(30, 'staticText', name='x', ariaHidden=True)
        self.assertTrue(marked(holder(words(10)), holder(words(10), hidden)))

    def test_not_where_nothing_rendered_it_again_or_it_is_new_or_holds_nothing(self):
        self.assertFalse(marked(holder(words(10)), holder(words(10))))
        self.assertFalse(marked(tree(node(50, 'genericContainer', words(10))), tree(node(50, 'genericContainer', words(10), node(HOLDER, 'genericContainer', words(20))))))
        self.assertFalse(marked(holder(words(10)), holder()))
        self.assertFalse(marked(tree(node(50, 'genericContainer', words(10))), tree(node(50, 'genericContainer', words(10), node(HOLDER, 'genericContainer', bare(20))))))

    def test_it_stays_until_it_is_rendered_again_with_text(self):
        first, emptied = holder(words(10)), holder(words(10), bare(20))
        self.assertTrue(marked(first, emptied, emptied))
        self.assertFalse(marked(first, emptied, holder(words(10), bare(20), words(40))))

    def test_a_tree_read_while_the_page_loads_is_no_buffer(self):
        loading = holder(words(10)); loading['nodes'][0]['docLoaded'] = False
        self.assertFalse(marked(loading, holder(words(10), bare(20))))

    def test_nor_is_one_whose_document_loads_again(self):
        going = holder(words(10), bare(20)); going['nodes'][0]['docLoaded'] = False
        self.assertFalse(marked(holder(words(10)), going))


class APartPutIn(unittest.TestCase):
    """A tree put together from two (`with_parts`): NVDA renders a node again with the part it is given, and writes it."""
    def given(self, part):
        emptied = read_in_turn(holder(words(10)), holder(words(10), bare(20)))
        at = next(n['ix'] for n in emptied['nodes'] if n['uid'] == HOLDER)
        put = with_parts(emptied, {at: [(None, {0: part}, 0)]})
        return next(n for n in put['nodes'] if n['uid'] == HOLDER).get(RENDERED_WITHOUT_TEXT, False)

    def test_a_part_with_words_takes_the_mark(self):
        self.assertFalse(self.given({'ix': 0, 'uid': 90, 'role': 'link', 'name': 'Back to top'}))

    def test_nor_does_an_empty_box_that_takes_the_focus_as_nvda_writes_a_space_for_it(self):
        self.assertFalse(self.given({'ix': 0, 'uid': 90, 'role': 'genericContainer', 'state': {'focusable': True}}))

    def test_one_with_none_does_not(self):
        self.assertTrue(self.given({'ix': 0, 'uid': 90, 'role': 'genericContainer'}))


@unittest.skipUnless(HAVE, 'needs NVDA')
class WhereTheSpaceIsWritten(unittest.TestCase):
    """The mark says what is held was reused; whether a space follows is asked of the node itself, as `gecko_ia2.cpp:1315-1324` asks."""
    def lines(self, **held):
        trees = []
        for marked_ in (False, True):
            with gzip.open(FIXTURES / 'still.json.gz', 'rt') as f: made = last_tree(json.load(f))
            footer = next(n for n in made['nodes'] if n.get('htmlTag') == 'footer')
            footer.update(held, **({RENDERED_WITHOUT_TEXT: True} if marked_ else {}))
            trees.append(made)
        out = subprocess.run([str(PYTHON), '-I', '-c', LINES, HERE], input=json.dumps(trees), cwd=HERE, capture_output=True, text=True, timeout=900, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        return json.loads(out.stdout.splitlines()[-1])

    def test_a_named_node_gets_one_space_after_what_it_holds(self):
        without, with_ = self.lines(name='Held', description='about')
        self.assertEqual(with_, without + 1)

    def test_one_with_no_name_or_description_and_not_interactive_gets_none(self):
        without, with_ = self.lines()
        self.assertEqual(with_, without)

    def test_one_that_has_a_text_of_its_own_gets_none(self):
        without, with_ = self.lines(role='comboBoxSelect', name='Held', value='7')      # a combo box writes its value in place of what it holds
        self.assertEqual(with_, without)


@unittest.skipUnless(HAVE, 'needs NVDA')
class TheMadePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trees = {}
        for name in PAGES:
            with gzip.open(FIXTURES / f'{name}.json.gz', 'rt') as f: trees[name] = last_tree(json.load(f))
        nvda = json.loads((FIXTURES / 'nvda.json').read_text())
        cls.nvda = nvda['pages']
        with tempfile.TemporaryDirectory() as folder:      # the page with a step plan is swept under it too: its walk of the links starts over at the top, as the box's did
            plans = pathlib.Path(folder) / 'plans.json'
            plans.write_text(json.dumps({trees[name]['url']: plan for name, plan in nvda['plans'].items()}))
            with mock.patch.dict(os.environ, {'AE_SWEEP_PLANS': str(plans)}): cls.said = dict(zip(trees, said(list(trees.values()))))

    def test_each_list_of_each_page_is_read_as_the_boxes_read_it(self):
        for name in PAGES:
            for kind, items in self.nvda[name].items():
                with self.subTest(page=name, kind=kind): self.assertEqual(self.said[name].get('planned', self.said[name])[kind], items)


if __name__ == '__main__': unittest.main()
