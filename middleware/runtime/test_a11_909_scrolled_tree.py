"""A11-909: the fleet's NVDA scrolls the page as it reads, and lists the page as the reading left it: a button a page shows only once it is scrolled, or a box it draws after its footer, is in its lists. The tree a
`load` is swept from is the page at its top. It now has, besides, what the tree read furthest down before the test's first key shows and it lacks.

The trees are made by hand, and the predictor runs on the stand-ins of `test_node_loss.py`; what a sweep would walk is what the predictor holds for it. `WithNvda` alone sweeps with NVDA, and is skipped without it."""
import copy, json, os, subprocess, sys, types, unittest
from unittest import mock

import sweeper
from predictor import scrolling
from test_lost_events import Predicting, key
from test_replay import DOWNLOADS, HAVE, PYTHON


def page(t, *parts, y=0, why=('mutation',)):
    """A loaded tree of one page read at `y`. A part is `(name, role, [parts])`; its name is also the element it is (`uid`, `backendId`)."""
    nodes = [{'ix': 0, 'uid': 0, 'backendId': 1000, 'depth': 0, 'role': 'rootWebArea', 'name': 'Page', 'state': {}, 'docLoaded': True, 'docUrl': 'http://x/'}]
    def add(part, above):
        name, role, kids = part
        uid = sum(map(ord, name)) * 100 + len(name)
        node = {'ix': len(nodes), 'uid': uid, 'backendId': uid, 'depth': above['depth'] + 1, 'role': role, 'name': name, 'state': {'offscreen': True} if name.startswith('below') else {}}
        nodes.append(node); above.setdefault('childrenIx', []).append(node['ix'])
        place = y + 700 if name in FIXED else y - 50 if name in SLID_AWAY else uid % 500
        node['location'] = {'top': place, 'height': 40}
        for kid in kids: add(kid, node)
    for part in parts: add(part, nodes[0])
    return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': 'http://x/', 't': t, 'page': 1, 'why': list(why), 'viewport': {'pageY': y, 'clientHeight': 800}}


FIXED = ('back to top', 'arrow', 'bar', 'menu bar')      # fixed in the window, where the scroll shows them
SLID_AWAY = ('slid',)      # fixed above the window


def outline(snap): return [(n['depth'], n['name']) for n in snap['nodes'][1:]]


def link(name): return (name, 'link', [])
HEADER, MENU, BODY, FOOTER = ('head', 'banner', [link('home')]), ('menu', 'navigation', [link('shop')]), link('body'), ('foot', 'contentInfo', [link('terms')])
TOP_BUTTON, BOX = ('back to top', 'button', [('arrow', 'image', [])]), ('box', 'genericContainer', [])


class TheTreeReadFurtherDown(unittest.TestCase):
    def merged(self, top, low, other=None):
        if other is None:      # a tree of the same parts read at another depth
            other = copy.deepcopy(low); other['viewport']['pageY'] = low['viewport']['pageY'] - 300
            for n in other['nodes'][1:]:
                if n['name'] in FIXED or n['name'] in SLID_AWAY: n['location']['top'] -= 300
        before = copy.deepcopy((top, low, other))
        out = scrolling.with_what_scrolling_shows(top, low, other)
        self.assertEqual((top, low, other), before)      # none is changed
        self.assertEqual([n['ix'] for n in out['nodes']], list(range(len(out['nodes']))))
        for n in out['nodes']:
            for place, kid in enumerate(n.get('childrenIx', [])):
                self.assertEqual((out['nodes'][kid]['depth'], out['nodes'][kid]['indexInParent']), (n['depth'] + 1, place))
        return out

    def test_a_button_shown_only_while_scrolled_is_at_its_place_with_what_it_holds(self):
        out = self.merged(page(1, HEADER, BODY), page(2, TOP_BUTTON, HEADER, BODY, y=900))
        self.assertEqual(outline(out), [(1, 'back to top'), (2, 'arrow'), (1, 'head'), (2, 'home'), (1, 'body')])

    def test_a_box_drawn_after_the_footer_is_after_it(self):
        out = self.merged(page(1, BODY, FOOTER), page(2, BODY, FOOTER, BOX, y=900))
        self.assertEqual(outline(out), [(1, 'body'), (1, 'foot'), (2, 'terms'), (1, 'box')])

    def test_a_menu_the_page_hides_on_the_way_down_is_still_listed(self):
        out = self.merged(page(1, MENU, BODY), page(2, BODY, BOX, y=900))
        self.assertEqual(outline(out), [(1, 'menu'), (2, 'shop'), (1, 'body'), (1, 'box')])

    def test_what_flows_with_the_page_before_its_end_is_not_added(self):
        top = page(1, HEADER, BODY)
        self.assertIs(scrolling.with_what_scrolling_shows(top, page(2, HEADER, link('carousel item'), BODY, y=900), page(3, HEADER, link('carousel item'), BODY, y=400)), top)

    def test_a_fixed_header_slid_above_the_window_is_not_added(self):
        top = page(1, BODY)
        self.assertIs(scrolling.with_what_scrolling_shows(top, page(2, link('slid'), BODY, y=900), page(3, link('slid'), BODY, y=400)), top)

    def test_a_fixed_copy_of_the_pages_menu_is_not_added_and_one_with_a_link_of_its_own_is(self):
        top = page(1, MENU, BODY)
        def bar(*links): return ('menu bar', 'navigation', list(links))
        copied = ('shop', 'link', [])
        low, other = page(2, bar(copied), MENU, BODY, y=900), page(3, bar(copied), MENU, BODY, y=400)
        for tree, y in ((low, 900), (other, 400)):
            tree['nodes'][1]['location']['top'] = y + 700; tree['nodes'][2].update(uid=1, backendId=1)      # another element of the same name
        self.assertIs(scrolling.with_what_scrolling_shows(top, low, other), top)
        self.assertIn('apply', [name for _, name in outline(self.merged(top, page(2, bar(link('apply')), MENU, BODY, y=900)))])

    def test_with_no_tree_at_another_depth_only_what_is_after_everything_is_added(self):
        top = page(1, BODY, FOOTER)
        out = scrolling.with_what_scrolling_shows(top, page(2, TOP_BUTTON, BODY, FOOTER, BOX, y=900))
        self.assertEqual(outline(out), [(1, 'body'), (1, 'foot'), (2, 'terms'), (1, 'box')])

    def test_what_has_only_moved_is_not_added_twice(self):
        out = self.merged(page(1, MENU, BODY), page(2, ('menu', 'navigation', []), ('bar', 'genericContainer', [link('shop')]), BODY, y=900))
        self.assertEqual(outline(out), [(1, 'menu'), (2, 'shop'), (1, 'bar'), (1, 'body')])

    def test_an_added_node_is_not_off_screen(self):
        out = self.merged(page(1, link('below body')), page(2, link('below body'), link('bar'), y=900))
        self.assertEqual([n['state'] for n in out['nodes'][1:]], [{'offscreen': True}, {}])

    def test_a_tree_with_nothing_more_is_left_as_it_is(self):
        top = page(1, HEADER, BODY)
        self.assertIs(scrolling.with_what_scrolling_shows(top, page(2, BODY, y=900)), top)

    def test_a_relation_and_the_focus_follow_their_nodes_to_their_new_numbers(self):
        top, low = page(1, BODY, link('field')), page(2, TOP_BUTTON, BODY, link('field'), y=900)
        top['focusIx'] = 2; top['nodes'][2]['labelledByIx'] = [1]
        low['nodes'][2]['detailsIx'] = [3]      # the arrow's details are the body, which the swept tree has
        out = self.merged(top, low)
        self.assertEqual((out['nodes'][out['focusIx']]['name'], [out['nodes'][i]['name'] for i in out['nodes'][4]['labelledByIx']]), ('field', ['body']))
        self.assertEqual([out['nodes'][i]['name'] for i in out['nodes'][2]['detailsIx']], ['body'])

    def test_a_part_goes_before_the_first_later_sibling_still_under_the_same_node(self):
        out = self.merged(page(1, BODY, FOOTER), page(2, ('bar', 'genericContainer', []), ('foot', 'contentInfo', [link('terms'), BODY]), y=900))
        self.assertEqual(outline(out), [(1, 'body'), (1, 'bar'), (1, 'foot'), (2, 'terms')])

    def test_a_relation_to_no_node_stays_one(self):
        top = page(1, BODY); top['nodes'][1]['labelledByIx'] = [-1]
        self.assertEqual(self.merged(top, page(2, BODY, BOX, y=900))['nodes'][1]['labelledByIx'], [-1])

    def test_a_link_to_the_top_that_the_scrolled_page_shows_is_not_added_twice(self):
        top, low = page(1, BODY, FOOTER), page(2, TOP_BUTTON, BODY, FOOTER, y=900)
        def found(name, backend, ix): return {'parentIx': 2, 'before': None, 'nodes': [{'ix': ix, 'uid': backend, 'backendId': backend, 'role': 'link', 'name': name, 'state': {}}]}
        top['topLinks'] = [found('shown', low['nodes'][1]['backendId'], 4), found('other', 1, 5)]
        out = self.merged(top, low)
        self.assertEqual([(f['nodes'][0]['name'], out['nodes'][f['parentIx']]['name']) for f in out['topLinks']], [('other', 'foot')])


class TheTopLink(unittest.TestCase):
    def test_it_is_listed_under_its_own_node_where_something_follows_that(self):
        snap = page(1, FOOTER, BOX)
        snap['topLinks'] = [{'parentIx': 1, 'before': None, 'nodes': [{'ix': 4, 'uid': 9, 'role': 'link', 'name': 'top', 'depth': 2, 'state': {}}]}]
        self.assertEqual(outline(sweeper.with_top_links_shown(snap)), [(1, 'foot'), (2, 'terms'), (2, 'top'), (1, 'box')])


class TheLoadsSweep(Predicting):
    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(sys.modules, {'shapes': types.SimpleNamespace(shape_of=lambda phrase: ())}); patch.start(); self.addCleanup(patch.stop)

    def swept(self, *steps):
        """The names each tree the load's sweeps would walk holds, after each step (a tree or an event) and a quiet page."""
        for step in steps: (self.predictor.on_snapshot if 'nodes' in step else self.predictor.on_page_event)(step)
        self.predictor.settle_states(float('inf'))
        return [[name for _, name in outline(walk.snap)] for walk in self.predictor.pending_sweeps]

    def test_it_has_what_the_tree_read_furthest_down_shows(self):
        trees = page(1, BODY), page(2, BODY, link('middle'), y=400), page(3, BODY, BOX, y=900), page(4, BODY, link('way up'), y=200), page(5, BODY)
        self.assertEqual(self.swept(*trees), [['body', 'box']])

    def test_a_page_that_is_not_scrolled_is_swept_as_it_was(self):
        """The first tree has a box after everything, which a tree read further down would add: with both read at the top, the box the page has since taken away stays away."""
        last = page(2, BODY)
        self.assertEqual(self.swept(page(1, BODY, BOX), last), [['body']])
        self.assertIs(self.predictor.pending_sweeps[0].snap, last)
        self.assertIsNone(self.predictor.pages[1].low)      # nothing was read further down

    def test_a_button_fixed_in_the_window_is_told_from_two_depths_of_the_scroll(self):
        self.assertEqual(self.swept(page(1, HEADER), page(2, TOP_BUTTON, HEADER, y=400), page(3, TOP_BUTTON, HEADER, y=900), page(4, HEADER)), [['back to top', 'arrow', 'head', 'home']])

    def test_of_two_trees_read_at_one_place_the_later_one_is_added(self):
        self.assertEqual(self.swept(page(1, BODY), page(2, BODY, y=900), page(3, BODY, BOX, y=900), page(4, BODY)), [['body', 'box']])

    def test_a_dialog_alone_read_further_down_does_not_take_the_place_of_the_page(self):
        dialog = page(3, ('ask', 'dialog', []), y=1200)
        self.assertEqual(self.swept(page(1, BODY), page(2, BODY, BOX, y=900), dialog, page(4, BODY)), [['body', 'box']])

    def test_a_late_sweep_of_the_same_top_with_more_found_further_down_is_made(self):
        self.predictor.on_snapshot(page(1, BODY))
        self.predictor.settle_states(float('inf'))      # quiet, and swept, before the page is scrolled
        self.assertEqual(self.swept(page(2, BODY, link('more'), y=900), page(3, BODY)), [['body'], ['body', 'more']])

    def test_a_tree_read_after_the_first_key_adds_nothing(self):
        trees = page(1, BODY), key(5, name='Tab', page=1), page(6, BODY, BOX, y=900), page(7, BODY)
        self.assertEqual(self.swept(*trees), [['body']])

    def test_a_tree_read_for_a_key_adds_nothing(self):
        self.assertEqual(self.swept(page(1, BODY), page(2, BODY, MENU), page(6, BODY, BOX, y=900, why=('keyup',))), [['body', 'menu', 'shop']])


HERE = os.path.dirname(os.path.abspath(__file__))
# the made-up harbour page (fixtures/scrolled-top-link), swept at its top, and with what a tree read further down shows: a clickable box of one icon after the footer, as the scroll-up control of 18513 is
BOX_AFTER_THE_FOOTER = """import copy, gzip, json, sys
sys.path.insert(0, '.')
import axtree, sweeper
from predictor import nvda, scrolling
with gzip.open('fixtures/scrolled-top-link/tree.json.gz', 'rt') as f: top = axtree.Converter().convert(json.load(f))
modules = nvda.boot_nvda()      # after the file is read: NVDA's boot changes the working directory
del top['topLinks']
low = copy.deepcopy(top); low['viewport'] = dict(low['viewport'], pageY=900)
nodes = low['nodes']; n = len(nodes)
def like(kind, **changed): return dict(next(node for node in top['nodes'] if node['role'] == kind), **changed)
box = like('paragraph', ix=n, uid=9000, backendId=9000, depth=2, role='genericContainer', htmlTag='div', childrenIx=[n + 1], defaultActionVerb='click')
text = like('staticText', ix=n + 1, uid=9001, depth=3, name=chr(0xf0aa), childrenIx=[n + 2], defaultActionVerb='clickAncestor')
line = like('inlineTextBox', ix=n + 2, uid=9002, depth=4, name=chr(0xf0aa), defaultActionVerb='clickAncestor', wordStarts=[0], wordEnds=[1], sentenceStarts=[0], sentenceEnds=[1])
for node in (text, line): node.pop('backendId', None)
nodes += [box, text, line]; nodes[1]['childrenIx'] = nodes[1]['childrenIx'] + [n]
links = lambda snap: sweeper.sweep_snapshot(dict(snap, sel=None, t=0), modules)['lists']['links']
print(json.dumps({'top': links(top), 'shown': links(scrolling.with_what_scrolling_shows(top, low))}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_an_empty_box_after_the_footer_makes_the_first_link_say_its_landmark(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', BOX_AFTER_THE_FOOTER], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        found = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual(found['shown'][0], 'content info landmark, Accessibility, link')
        self.assertNotIn('content info', ' '.join(found['top']))
