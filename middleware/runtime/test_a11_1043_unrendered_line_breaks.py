"""A11-1043: a landmark in content the page has not rendered (`content-visibility`) is said alone. Chromium keeps the white space of such content in its tree, NVDA keeps the white space that holds a line feed and
reports a landmark it goes to by its first line, before it moves there and the page renders it. The tree stays without those texts (A11-1010); `hiddenLineBreaks` has them for the walk of the landmarks.
The pages are the tests' own."""
import json, os, subprocess, sys, types, unittest
from unittest import mock

from test_replay import ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import axtree, node_facts
import sweeper
from predictor.predictor import Predictor
from predictor.trees import without_elements
from test_node_loss import StandInNvda
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = {name: number for number, name in node_facts.ROLES.items()}
BOX = [0, 0, 100, 20]
BREAK = '\n    '


def element(role, tag, *kids, name='', box=BOX, **attributes):
    return {'role': role, 'tag': tag, 'kids': kids, 'name': name, 'box': box, 'attributes': attributes, 'ignored': False}


def text(words, box=BOX, ignored=False):
    return {'role': 'staticText', 'tag': '#text', 'kids': (), 'name': words, 'box': box, 'attributes': {}, 'ignored': ignored}


def raw(*body, depth=0):
    """What the DevTools protocol answers for a page of these elements, scrolled `depth` pixels down. An element keeps its number from page to page by its place in the lists it is given in."""
    strings, rows = [], []

    def s(word):
        if word not in strings: strings.append(word)
        return strings.index(word)

    def add(each, parent, key):
        rows.append((each, parent, key)); at = len(rows) - 1
        for place, kid in enumerate(each['kids']): add(kid, at, f'{key}.{place}')

    add(element('rootWebArea', '#document', *body, name='Shop'), -1, '0')
    numbers = [sum(ord(c) * 31 ** i for i, c in enumerate(key)) for _, _, key in rows]      # the same element of another page has the same number
    ax = [{'nodeId': str(i), 'ignored': each['ignored'], 'chromeRole': {'value': ROLES[each['role']]}, 'backendDOMNodeId': numbers[i], 'name': {'value': each['name']},
           'childIds': [str(j) for j, row in enumerate(rows) if row[1] == i], **({'parentId': str(parent)} if i else {}),
           'properties': [{'name': 'url', 'value': {'value': 'http://x/other'}}] if each['role'] == 'link' else []} for i, (each, parent, _) in enumerate(rows)]
    nodes = {'parentIndex': [parent for _, parent, _ in rows], 'nodeName': [s(each['tag']) for each, _, _ in rows], 'nodeType': [{'#document': 9, '#text': 3}.get(each['tag'], 1) for each, _, _ in rows],
             'nodeValue': [s(each['name']) if each['tag'] == '#text' else -1 for each, _, _ in rows], 'backendNodeId': numbers,
             'attributes': [[s(x) for pair in each['attributes'].items() for x in pair] for each, _, _ in rows]}
    boxed = {i: each['box'] for i, (each, _, _) in enumerate(rows) if each['box']}
    layout = {'nodeIndex': list(boxed), 'styles': [[s('block')] for _ in boxed], 'bounds': list(boxed.values()), 'text': [-1 for _ in boxed]}
    return {'ax': ax, 'dom': {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': layout}]}, 'viewport': {'pageX': 0, 'pageY': depth, 'clientWidth': 1000, 'clientHeight': 800},
            'page': {'url': 'http://x/page', 'title': 'Shop', 'readyState': 'complete', 'lang': 'en'}}


def converted(*body, **over): return axtree.Converter().convert(raw(*body, **over))


def unrendered(*kids): return element('contentInfo', 'footer', *kids, box=BOX)


def link(words, box=None): return element('link', 'a', text(words, box=box), name=words, box=box, href='/other')


MAIN = element('main', 'main', element('heading', 'h1', text('Title'), name='Title'))
FOOTER = unrendered(text(BREAK, box=None), link('About'), text(BREAK, box=None), link('Privacy'), text(BREAK, box=None))


def names(tree): return [n.get('name', '') for n in tree['nodes']]


class TheRecord(unittest.TestCase):
    def breaks(self, *body): return converted(*body).get('hiddenLineBreaks', [])

    def placed(self, tree):
        at = {n['uid']: n.get('name') or n['role'] for n in tree['nodes']}
        return [(at[b['parent']], at.get(b['before']), b['node']['name']) for b in tree.get('hiddenLineBreaks', [])]

    def test_each_line_break_is_kept_with_its_place_and_the_tree_has_none(self):
        tree = converted(MAIN, FOOTER)
        self.assertEqual(self.placed(tree), [('contentInfo', 'About', BREAK), ('contentInfo', 'Privacy', BREAK), ('contentInfo', None, BREAK)])
        self.assertNotIn(BREAK, names(tree))

    def test_a_rendered_page_has_no_record(self):
        self.assertNotIn('hiddenLineBreaks', converted(MAIN, unrendered(link('About', box=BOX))))

    def test_white_space_with_no_line_feed_is_not_kept(self):
        """NVDA drops it itself (`IA2TextIsUnneededSpace`)."""
        self.assertEqual(self.breaks(unrendered(text(' \t\f\r', box=None), link('About'))), [])

    def test_a_break_off_the_screen_is_marked_as_what_holds_it(self):
        record = self.breaks(MAIN, element('contentInfo', 'footer', text(BREAK, box=None), box=[0, 5000, 100, 20]))
        self.assertTrue(record[0]['node']['state']['offscreen'])

    def test_the_last_break_of_an_element_goes_before_nothing(self):
        self.assertEqual(self.placed(converted(unrendered(text(BREAK, box=None)), MAIN)), [('contentInfo', None, BREAK)])

    def test_white_space_the_browser_ignores_is_not_kept(self):
        self.assertEqual(self.breaks(unrendered(text(BREAK, box=None, ignored=True), link('About'))), [])

    def test_white_space_inside_a_canvas_is_not_kept(self):
        self.assertEqual(self.breaks(element('genericContainer', 'canvas', element('genericContainer', 'div', text(BREAK, box=None)))), [])

    def test_a_tree_patched_from_a_few_nodes_keeps_it(self):
        page = raw(MAIN, FOOTER)
        converter = axtree.Converter(); whole = converter.convert(page, retain=True)
        patched = converter.patch({n['nodeId']: n for n in page['ax']}, set(), set(), converter.context.dom, page['page'], page['viewport'])
        self.assertEqual(patched['hiddenLineBreaks'], whole['hiddenLineBreaks'])


class TheTreeWithTheBreaks(unittest.TestCase):
    def test_each_is_where_the_page_has_it(self):
        tree = converted(MAIN, FOOTER)
        shown = sweeper.with_hidden_line_breaks(tree)
        footer = next(n for n in shown['nodes'] if n['role'] == 'contentInfo')
        self.assertEqual([shown['nodes'][k].get('name') for k in footer['childrenIx']], [BREAK, 'About', BREAK, 'Privacy', BREAK])
        self.assertNotIn(BREAK, names(tree))

    def test_a_tree_without_the_place_or_with_the_text_rendered_takes_none_there(self):
        record = converted(MAIN, FOOTER)['hiddenLineBreaks']
        tree = converted(MAIN, FOOTER)
        about = next(n['uid'] for n in tree['nodes'] if n['role'] == 'link')
        without_one = dict(without_elements(tree, {about}), hiddenLineBreaks=record)
        self.assertEqual(names(sweeper.with_hidden_line_breaks(without_one)).count(BREAK), 2)      # not the one that went before the link that is gone
        footer = next(n['uid'] for n in tree['nodes'] if n['role'] == 'contentInfo')
        self.assertNotIn(BREAK, names(sweeper.with_hidden_line_breaks(dict(without_elements(tree, {footer}), hiddenLineBreaks=record))))
        already = sweeper.with_hidden_line_breaks(tree)
        self.assertEqual(names(sweeper.with_hidden_line_breaks(dict(already, hiddenLineBreaks=record))).count(BREAK), 3)


class TheTreeThatIsWalked(StandInNvda):
    """The predictor's tree of a `load` that was read scrolled takes the record of the tree read at the top: NVDA reports a landmark before it has scrolled there."""
    def walked(self, at_top, scrolled, *back_at_top):
        converter = axtree.Converter()
        predictor = Predictor(lambda record: None)
        for t, (body, depth) in enumerate(((at_top, 0), (scrolled, 900), *((body, 0) for body in back_at_top)), 1):
            predictor.on_snapshot(dict(converter.convert(raw(*body, depth=depth)), t=t * 1000, page=1, seq=t, why=['mutation']))
        page = predictor.pages[1]
        return predictor.walked_for(page, page.last, 'load')

    def test_the_record_is_the_one_read_at_the_top(self):
        rendered = unrendered(link('About', box=BOX), link('Privacy', box=BOX))
        walked = self.walked((MAIN, FOOTER), (MAIN, rendered))
        self.assertEqual(len(walked['hiddenLineBreaks']), 3)

    def test_a_tree_read_back_at_the_top_keeps_its_own(self):
        rendered = unrendered(link('About', box=BOX))
        self.assertNotIn('hiddenLineBreaks', self.walked((MAIN, FOOTER), (MAIN, rendered), (MAIN, rendered)))

    def test_what_is_unrendered_only_once_scrolled_is_not_the_walk_s(self):
        rendered = element('banner', 'header', link('Home', box=BOX))
        gone = element('banner', 'header', text(BREAK, box=None), link('Home'))
        walked = self.walked((rendered, MAIN), (gone, MAIN))
        self.assertEqual(walked['hiddenLineBreaks'], [])


class TheWords(unittest.TestCase):
    """Which landmarks the walk stops at is the rendered tree's; what one says is what it said before it was rendered."""
    def test_a_landmark_is_said_as_it_was_unrendered_and_what_it_holds_is_no_stop_of_its_own(self):
        walked = ['banner landmark, Home, link', 'content info landmark, navigation landmark, Footer', 'complementary landmark, Back, link']
        unrendered = ['banner landmark, Home, link', 'content info landmark', 'navigation landmark, Footer', 'complementary landmark, Back, link']
        self.assertEqual(sweeper.as_first_reported(walked, unrendered), ['banner landmark, Home, link', 'content info landmark', 'complementary landmark, Back, link'])

    def test_one_that_is_said_in_other_words_keeps_its_own(self):
        self.assertEqual(sweeper.as_first_reported(['main landmark, Title', 'search landmark, Find'], ['region', 'search landmark, Find']), ['main landmark, Title', 'search landmark, Find'])

    def test_a_word_that_only_begins_as_the_other_does_is_not_it(self):
        self.assertEqual(sweeper.as_first_reported(['region, Newsletter'], ['region, News']), ['region, Newsletter'])

    def test_one_said_the_same_in_both_is_taken_and_not_the_next_one_that_begins_as_it_does(self):
        walked = ['navigation landmark', 'navigation landmark, Home, link']
        self.assertEqual(sweeper.as_first_reported(walked, walked), walked)

    def test_each_is_taken_once_in_the_order_of_the_walk(self):
        self.assertEqual(sweeper.as_first_reported(['navigation landmark, A', 'navigation landmark, B'], ['navigation landmark', 'navigation landmark, B']), ['navigation landmark', 'navigation landmark, B'])


class TheReading(unittest.TestCase):
    def test_the_tree_with_the_breaks_is_not_read_through(self):
        read, walked = [], []
        walker = lambda doc, driver: types.SimpleNamespace(perform=walked.append, actions=0, errors=[])
        def read_through(walker, deadline): read.append(True); return [], 'repeatBottom'
        sweep = types.SimpleNamespace(Walker=walker, anchor_to_top=lambda walker: None, read_through=read_through,
                                      structure_sweep=lambda walker, deadline, leaf_walks=False, plan=None: ({'landmarks': []}, [{'type': 'landmark', 'forward': 'fromHere', 'prevStop': 'end', 'nextStop': 'end'}]))
        modules = types.SimpleNamespace(driver=None, sweep=sweep, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)))
        with mock.patch.object(sweeper, 'SweepSession', lambda snap: types.SimpleNamespace(snap=snap, refused=[])):
            sweeper.sweep_snapshot(dict(converted(MAIN, FOOTER), t=0), modules)
        self.assertEqual((len(read), walked), (1, ['control+end']))


SWEEP = """import json, sys, time
sys.path.insert(0, '.')
import sweeper
from predictor import nvda
modules = nvda.boot_nvda()
tree = json.load(sys.stdin)
made = sweeper.sweep_snapshot(tree, modules)
print(json.dumps([made['lists'], made['readThrough']['stop']]))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def swept(self, *body):
        tree = dict(converted(*body), t=0)
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP], input=json.dumps(tree), cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout.splitlines()[-1])[0]

    def footer_said(self, lists): return next(said for said in lists['landmarks'] if 'content info' in said)

    def test_a_landmark_that_begins_with_a_line_break_is_said_alone(self):
        lists = self.swept(MAIN, FOOTER)
        self.assertEqual(self.footer_said(lists), 'content info landmark')
        self.assertEqual(lists['links'], ['About, link', 'Privacy, link'])      # the other walks do not get the breaks

    def test_one_that_begins_with_its_first_link_goes_on_with_it(self):
        self.assertIn('About', self.footer_said(self.swept(MAIN, unrendered(link('About'), text(BREAK, box=None)))))

    def test_a_landmark_inside_one_that_is_unrendered_is_no_stop_where_both_begin_together_once_rendered(self):
        navigation = element('navigation', 'nav', link('About'), name='Footer', box=None)
        lists = self.swept(MAIN, unrendered(text(BREAK, box=None), navigation))
        self.assertEqual([said for said in lists['landmarks'] if 'main' not in said], ['content info landmark'])

    def test_a_rendered_one_goes_on_with_its_first_link(self):
        self.assertIn('About', self.footer_said(self.swept(MAIN, unrendered(link('About', box=BOX)))))


if __name__ == '__main__': unittest.main()
