"""A11-1004: an element a walk down from the top does not meet (`unmetFromTop`) is not in that walk's list. A page that draws a header only while it is scrolled shows it to the walk up from the end, and Control+Home
takes it away again before the walk down (18686). The key names, by sweep, the elements to leave out, and the predictor says which those are (`unmet_from_the_top`): Control+Home brings the page's first element into view, so a
page whose first element is fixed in the window stays scrolled (18627). The trees are the tests' own."""
import json, os, subprocess, sys, tempfile, types, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sweeper
from predictor.predictor import Predictor
from predictor.scrolling import unmet_from_the_top, with_what_scrolling_shows, with_swapped_buttons
from test_node_loss import StandInNvda, node
from test_replay import DOWNLOADS, HAVE, PYTHON

NAMES = {'headings': 'heading', 'links': 'link'}
TOP = 101      # the uid of the element drawn only while the page is scrolled


def small_tree(**over):
    """A heading and a link drawn only while the page is scrolled, then one of each that is always there."""
    def made(ix, uid, role, name, kids=()): return {'ix': ix, 'uid': uid, 'role': role, 'name': name, 'childrenIx': list(kids), 'depth': min(ix, 1)}
    nodes = [made(0, 1, 'rootWebArea', 'Shop', (1, 2, 3, 4)), made(1, TOP, 'heading', 'Shop'), made(2, 102, 'link', 'Home'), made(3, 103, 'heading', 'Sale'), made(4, 104, 'link', 'Cart')]
    return {'nodes': nodes, 'focusIx': 0, **over}


class TheKey(unittest.TestCase):
    """The walks are stand-ins that list what the tree they are given has, each with the mark `forward` of the test."""
    def swept(self, snap, forward):
        def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
            lists = {kind: [n['name'] for n in walker.snap['nodes'] if n['role'] == role] for kind, role in NAMES.items()}
            return lists, [{'type': role, 'forward': forward, 'prevStop': 'budget', 'nextStop': 'budget', 'prevStopPhrase': f"{len(walker.snap['nodes'])} nodes"} for role in NAMES.values()]
        walker = lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[])
        modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                                        sweep=types.SimpleNamespace(Walker=walker, structure_sweep=structure_sweep, anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'end')))
        with mock.patch.object(sweeper, 'SweepSession', lambda snap: types.SimpleNamespace(snap=snap, refused=[])):
            found = sweeper.sweep_snapshot(snap, modules)
        return found['lists'], found['walks']

    def test_a_walk_from_the_top_lists_the_tree_without_the_elements(self):
        lists, walks = self.swept(small_tree(unmetFromTop={'heading': [TOP]}), 'fromTop')
        self.assertEqual(lists, {'headings': ['Sale'], 'links': ['Home', 'Cart']})
        self.assertEqual((walks['heading']['prevStopPhrase'], walks['link']['prevStopPhrase']), ('4 nodes', '5 nodes'))      # the mark comes with its list, and only that kind's

    def test_each_kind_loses_its_own(self):
        lists, _ = self.swept(small_tree(unmetFromTop={'heading': [TOP], 'link': [102]}), 'fromTop')
        self.assertEqual(lists, {'headings': ['Sale'], 'links': ['Cart']})

    def test_another_walk_meets_them(self):
        for forward in ('tail', 'fromHere'):
            lists, _ = self.swept(small_tree(unmetFromTop={'heading': [TOP]}), forward)
            self.assertEqual(lists['headings'], ['Shop', 'Sale'])

    def test_a_walk_from_the_top_meets_what_a_walk_up_does_not(self):
        lists, _ = self.swept(small_tree(unmetWalkingUp={'heading': [TOP]}), 'fromTop')
        self.assertEqual(lists['headings'], ['Shop', 'Sale'])

    def test_without_the_key_the_sweep_is_as_it_was(self):
        self.assertEqual(self.swept(small_tree(), 'fromTop'), self.swept(small_tree(unmetFromTop={}), 'fromTop'))
        self.assertEqual(self.swept(small_tree(), 'fromTop')[0], {'headings': ['Shop', 'Sale'], 'links': ['Home', 'Cart']})


HEADINGS = [f'Part {n}' for n in range(1, 8)]


def long_page(**over):
    """A paragraph, a heading drawn only while the page is scrolled (uid `TOP`), then seven headings. The first says what that one says, as a page's two headers do."""
    named = [('paragraph', 'Intro'), ('heading', HEADINGS[0]), *(('heading', name) for name in HEADINGS)]
    nodes = [{'ix': 0, 'uid': 1, 'role': 'rootWebArea', 'htmlTag': '#document', 'name': 'Shop', 'childrenIx': [], 'depth': 0, 'docLoaded': True, 'docUrl': 'http://shop.test/', 'state': {}}]
    for place, (role, name) in enumerate(named):
        ix, uid = len(nodes), TOP if place == 1 else 200 + place
        nodes[0]['childrenIx'].append(ix)
        nodes += [{'ix': ix, 'uid': uid, 'role': role, 'htmlTag': 'h2' if role == 'heading' else 'p', 'name': '', 'display': 'block', 'childrenIx': [ix + 1], 'indexInParent': place, 'depth': 1, 'state': {}},
                  {'ix': ix + 1, 'uid': uid + 100, 'role': 'staticText', 'htmlTag': '', 'name': name, 'childrenIx': [], 'indexInParent': 0, 'depth': 2, 'state': {}}]
    return {'nodes': nodes, 'focusIx': 0, 'sel': None, 'url': 'http://shop.test/', 't': 0, **over}


SWEEP = '''import json, sys
sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
trees = json.load(sys.stdin)      # not this module's: the bundle's Python has no unittest
print(json.dumps([sweeper.sweep_snapshot(tree, nvda)['planned']['lists']['headings'] for tree in trees]))'''


DEPTH = 900


def element(number, role, top, name=None, window=False, **extra):
    """An element of the number `number`, the same from tree to tree, with its text in it unless it is a picture. `top` is its place in the document; one that is fixed in the `window` says its place there."""
    return {'number': number, 'role': role, 'top': top, 'name': name or f'{role} {number}', 'window': window, **extra}


def page(depth, *elements):
    """The page scrolled `depth` pixels down with these elements."""
    nodes = [node(0, 'rootWebArea', 'Shop', childrenIx=[], depth=0, docLoaded=True, docUrl='http://x/')]
    for each in elements:
        ix, number = len(nodes), each['number']
        nodes[0]['childrenIx'].append(ix)
        top = each['top'] if each['top'] is None else each['top'] + (depth if each['window'] else 0)
        place = {} if top is None else {'location': {'left': 0, 'top': top, 'width': 100, 'height': 20}}
        holds_text = each['role'] != 'image'
        nodes.append(dict(node(ix, each['role'], each['name'], depth=1, backendId=1000 + number, childrenIx=[ix + 1] if holds_text else [], **place), uid=number))
        if holds_text:      # as the browser's tree has a text: a box of its line under it, which says no place
            nodes += [dict(node(ix + 1, 'staticText', each['name'], depth=2, backendId=2000 + number, childrenIx=[ix + 2], **place), uid=500 + number),
                      dict(node(ix + 2, 'inlineTextBox', each['name'], depth=3), uid=800 + number)]
    return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': 'http://x/', 't': 1000 + depth, 'page': 1, 'seq': depth, 'why': ['mutation'],
            'viewport': {'pageX': 0, 'pageY': depth, 'clientWidth': 1000, 'clientHeight': 800}}


TITLE = element(1, 'heading', 40)
MENU = element(2, 'link', 80)
FAR = element(3, 'link', 2000)
BAR = element(4, 'heading', 10, window=True)
BAR_LINK = element(5, 'link', 40, window=True)
BAR_PICTURE = element(6, 'image', 40, window=True)


def unmet(top, low, passed=None):
    """What the predictor says is not met, of the tree walked for a page at its top (`top`) that was read further down too (`low`, and `passed` on the way)."""
    top, low = page(0, *top), page(DEPTH, *low)
    passed = page(DEPTH // 2, *passed) if passed is not None else page(DEPTH // 2, *[e for e in (TITLE, BAR, BAR_LINK, BAR_PICTURE)])
    return unmet_from_the_top(top, low, with_what_scrolling_shows(with_swapped_buttons(top, low), low, passed))


class WhatTheWalkFromTheTopDoesNotMeet(unittest.TestCase):
    def test_a_header_drawn_only_while_scrolled_under_a_first_element_that_scrolls_away(self):
        """18686."""
        self.assertEqual(unmet((TITLE, MENU, FAR), (BAR, BAR_LINK, BAR_PICTURE, TITLE, MENU, FAR)), {'heading': [4], 'link': [5], 'graphic': [6]})

    def test_is_met_under_a_first_element_that_is_fixed_in_the_window(self):
        """18627: Control+Home scrolls nothing, and the page stays as the walk up had it."""
        banner = element(7, 'paragraph', 700, window=True)
        self.assertEqual(unmet((banner, TITLE, MENU, FAR), (banner, BAR, BAR_LINK, TITLE, MENU, FAR), passed=(banner, BAR, BAR_LINK)), {})

    def test_is_met_where_an_element_of_its_kind_before_it_has_had_the_page_scroll(self):
        """18129: the page's last link."""
        last = element(8, 'link', 2100)
        self.assertEqual(unmet((TITLE, MENU, FAR), (TITLE, MENU, FAR, last)), {})

    def test_one_before_it_that_needs_no_scroll_does_not_make_it_met(self):
        self.assertEqual(unmet((TITLE, MENU, FAR), (TITLE, MENU, BAR_LINK, FAR)), {'link': [5]})

    def test_an_element_of_another_kind_that_needs_a_scroll_does_not_make_it_met(self):
        sale = element(9, 'heading', 2000)
        self.assertEqual(unmet((TITLE, sale), (TITLE, sale, element(8, 'link', 2100))), {'link': [8]})

    def test_nothing_is_left_out_where_a_tree_does_not_say_a_place(self):
        header = (BAR_LINK, TITLE, MENU, FAR)
        self.assertEqual(unmet((TITLE, MENU, FAR), header), {'link': [5]})
        self.assertEqual(unmet((dict(TITLE, top=None), MENU, FAR), header), {})
        self.assertEqual(unmet((TITLE, MENU, FAR), (BAR_LINK, dict(TITLE, top=None), MENU, FAR)), {})
        self.assertEqual(unmet((TITLE, MENU, FAR), (dict(BAR_LINK, top=None), TITLE, MENU, FAR), passed=(dict(BAR_LINK, top=None),)), {})
        top, low = page(0, TITLE, MENU), page(DEPTH, TITLE, MENU, element(8, 'link', 2100))
        del top['viewport']['clientHeight']
        self.assertEqual(unmet_from_the_top(top, low, low), {})

    def test_an_element_without_a_place_is_met(self):
        walked = page(0, TITLE, MENU, element(8, 'link', None))
        self.assertEqual(unmet_from_the_top(page(0, TITLE, MENU), page(DEPTH, TITLE, MENU), walked), {})

    def test_the_first_element_is_the_first_that_the_buffer_holds_something_of(self):
        """An empty box fixed over the page is nothing to put the caret on."""
        cover = element(10, 'genericContainer', 0, window=True)
        top, low = page(0, cover, TITLE, MENU), page(DEPTH, cover, TITLE, MENU)
        for tree in (top, low):
            blank = tree['nodes'][1]
            blank.update(name='', childrenIx=[])
            tree['nodes'][2]['name'] = '  '
        walked = page(0, cover, element(8, 'link', 40), TITLE, MENU)
        self.assertEqual(unmet_from_the_top(top, low, walked), {'link': [8]})

    def test_a_named_part_is_not_the_first_element_but_what_it_holds_is(self):
        """A named part fixed over the page, whose first text scrolls with it."""
        top, low = page(0, TITLE, MENU), page(DEPTH, TITLE, MENU)
        for tree, depth in ((top, 0), (low, DEPTH)):
            part = dict(node(len(tree['nodes']), 'region', 'Shop news', depth=1, location={'left': 0, 'top': depth, 'width': 100, 'height': 20}), uid=900, childrenIx=[1])
            tree['nodes'] = [tree['nodes'][0], dict(part, ix=1, childrenIx=[2]), *(dict(n, ix=n['ix'] + 1, childrenIx=[k + 1 for k in n['childrenIx']]) for n in tree['nodes'][1:])]
            tree['nodes'][0]['childrenIx'] = [1, 5]
        walked = page(0, element(8, 'link', 40), TITLE, MENU)
        self.assertEqual(unmet_from_the_top(top, low, walked), {'link': [8]})

    def test_a_picture_without_a_name_can_be_the_first_element(self):
        picture = element(11, 'image', 10, window=True)
        top, low = page(0, picture, TITLE, MENU), page(DEPTH, picture, TITLE, MENU)
        for tree in (top, low): tree['nodes'][1]['name'] = ''
        self.assertEqual(unmet_from_the_top(top, low, page(0, picture, element(8, 'link', 40), TITLE, MENU)), {})

    def test_a_fixed_button_that_holds_only_a_box_with_nothing_in_it_is_the_first_element(self):
        button = element(12, 'button', 10, window=True)
        top, low = page(0, button, TITLE, MENU), page(DEPTH, button, TITLE, MENU)
        for tree in (top, low): tree['nodes'][2].update(role='genericContainer', name='')
        self.assertEqual(unmet_from_the_top(top, low, page(0, button, element(8, 'link', 40), TITLE, MENU)), {})

    def test_it_is_met_where_one_of_its_kind_before_it_has_no_place(self):
        self.assertEqual(unmet((TITLE, dict(MENU, top=None), FAR), (BAR_LINK, TITLE, dict(MENU, top=None), FAR)), {'link': [5]})
        self.assertEqual(unmet((TITLE, dict(MENU, top=None), FAR), (TITLE, dict(MENU, top=None), BAR_LINK, FAR)), {})


class WhatIsWalked(StandInNvda):
    def walked(self, top, low):
        predictor = Predictor(lambda record: None)
        for t, (depth, elements) in enumerate(((0, top), (DEPTH // 2, low), (DEPTH, low), (0, top)), 1): predictor.on_snapshot(dict(page(depth, *elements), t=t * 1000))
        held = predictor.pages[1]
        return predictor.walked_for(held, held.state['snap'], 'load')

    def test_the_load_s_tree_names_them(self):
        self.assertEqual(self.walked((TITLE, MENU, FAR), (BAR, BAR_LINK, TITLE, MENU, FAR))['unmetFromTop'], {'heading': [4], 'link': [5]})

    def test_a_tree_the_scroll_adds_nothing_to_has_no_such_key(self):
        self.assertNotIn('unmetFromTop', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR)))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWalkUnderAStepPlan(unittest.TestCase):
    """NVDA's own walk, three steps up from the end and three down from the top: a step spent on the scrolled header is one heading fewer at the end of the walk down."""
    def test_the_walk_from_the_top_reaches_one_heading_further(self):
        with tempfile.TemporaryDirectory() as folder:
            plans = os.path.join(folder, 'plans.json')
            with open(plans, 'w', encoding='utf-8') as f: json.dump({'http://shop.test/': {'caps': {'heading': 3}, 'forward': {'heading': 'fromTop'}}}, f)
            out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, HERE], input=json.dumps([long_page(), long_page(unmetFromTop={'heading': [TOP]})]), capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), sweeper.PLANS_FILE: plans})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        before, after = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual((len(before), len(after)), (5, 6))
        self.assertEqual(set(after) - set(before), {'Part 3, heading'})


if __name__ == '__main__': unittest.main()
