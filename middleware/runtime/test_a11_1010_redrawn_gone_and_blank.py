"""A11-1010: three causes of units Foresay missed.
The header a scroll redraws (18128): a walk up from the page's end meets it, so the lists of those walks come from a sweep of the tree with that banner in it (`redrawn_banner`, `as_walked`).
An element the page took away (18139) is not added back from a tree read before the one swept (`removed_by_the_page`).
A text of white space with no box (18602) is no node (axtree.py `is_white_space_without_box`; the walk of the landmarks has those with a line feed back, A11-1043).
The trees and pages are the tests' own."""
import sys, types, unittest
from unittest import mock

from test_replay import ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import axtree, node_facts
import sweeper
from predictor.predictor import Predictor
from predictor.scrolling import redrawn_banner, with_what_scrolling_shows
from test_node_loss import StandInNvda, node

DEPTH, HEIGHT = 900, 800


def el(number, role, top=None, *kids, window=False, name=None):
    """The element of the number `number`, the same from tree to tree. `top` is its place in the document; one that is fixed in the `window` says its place there."""
    return {'number': number, 'role': role, 'top': top, 'kids': kids, 'window': window, 'name': role if name is None else name}


def page(depth, *elements, t=None):
    """The page scrolled `depth` pixels down with these elements."""
    nodes = [node(0, 'rootWebArea', 'Shop', childrenIx=[], depth=0, docLoaded=True, docUrl='http://x/', uid=0)]

    def add(each, under, deep):
        ix = len(nodes); under['childrenIx'].append(ix)
        place = {} if each['top'] is None else {'location': {'left': 0, 'top': each['top'] + (depth if each['window'] else 0), 'width': 100, 'height': 20}}
        made = dict(node(ix, each['role'], each['name'], depth=deep, backendId=1000 + each['number'], childrenIx=[], **place), uid=each['number'])
        nodes.append(made)
        for kid in each['kids']: add(kid, made, deep + 1)

    for each in elements: add(each, nodes[0], 1)
    return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': 'http://x/', 't': 1000 + depth if t is None else t, 'page': 1, 'seq': depth, 'why': ['mutation'],
            'viewport': {'pageX': 0, 'pageY': depth, 'clientWidth': 1000, 'clientHeight': HEIGHT}}


def names(tree): return [n['name'] for n in tree['nodes'][1:]]


# ---- the header a scroll redraws

LOGO = el(1, 'image', 10, window=True, name='Logo')
ENGLISH = el(2, 'button', 40, window=True, name='English')
MORE = el(3, 'button', 40, window=True, name='More')
TALL, COMPACT = el(10, 'banner', 0, LOGO, ENGLISH), el(10, 'banner', 0, LOGO, MORE)
HOME = el(20, 'link', 202, name='Home')
TITLE = el(21, 'heading', 246, name='Title')
FIND = el(22, 'button', 626, name='Find')
PICTURE = el(23, 'image', 1956, name='Picture')
BODY = (HOME, TITLE, FIND, PICTURE)


def redrawn(top, low): return redrawn_banner(page(0, *top), page(DEPTH, *low))


class TheBannerAScrollRedraws(unittest.TestCase):
    def test_form_fields_and_graphics_meet_it_and_headings_and_links_do_not(self):
        found = redrawn((TALL, *BODY), (COMPACT, *BODY))
        self.assertEqual((found['uid'], sorted(found['kinds'])), (10, ['formField', 'graphic']))
        self.assertEqual(sorted(n['name'] for n in found['nodes'][1:]), ['Logo', 'More'])

    def test_its_nodes_are_not_off_the_screen(self):
        low = page(DEPTH, COMPACT, *BODY)
        for each in low['nodes']: each['state'] = {'offscreen': True, 'focusable': True}
        self.assertEqual({tuple(n['state']) for n in redrawn_banner(page(0, TALL, *BODY), low)['nodes']}, {('focusable',)})

    def test_a_banner_that_only_gains_elements_is_not_swapped(self):
        """18627."""
        self.assertIsNone(redrawn((el(10, 'banner', 0, LOGO), *BODY), (COMPACT, *BODY)))

    def test_a_banner_that_only_loses_elements_is_met_by_no_graphics_walk(self):
        """The form field and list walks do meet it (`test_a11_1043_shrunk_banner.py`)."""
        self.assertEqual(redrawn((TALL, *BODY), (el(10, 'banner', 0, LOGO), *BODY))['kinds'], ['formField'])

    def test_another_element_that_is_redrawn_is_no_banner(self):
        self.assertIsNone(redrawn((el(10, 'navigation', 0, LOGO, ENGLISH), *BODY), (el(10, 'navigation', 0, LOGO, MORE), *BODY)))

    def test_a_banner_is_compared_with_the_same_element_alone(self):
        self.assertIsNone(redrawn((TALL, *BODY), (el(11, 'banner', 0, LOGO, MORE), *BODY)))

    def test_no_kind_is_named_where_no_element_below_needs_a_scroll(self):
        self.assertIsNone(redrawn((TALL, HOME, TITLE), (COMPACT, HOME, TITLE)))

    def test_the_first_element_below_decides_and_one_the_scroll_takes_does_not(self):
        early = el(24, 'button', 100, name='Early')
        self.assertNotIn('formField', redrawn((TALL, early, *BODY), (COMPACT, early, *BODY))['kinds'])
        self.assertIn('formField', redrawn((TALL, early, *BODY), (COMPACT, *BODY))['kinds'])

    def test_an_element_in_the_banner_is_not_the_first_below_it(self):
        deep = el(25, 'button', 700, name='Deep')
        found = redrawn((el(10, 'banner', 0, LOGO, ENGLISH, deep), HOME, PICTURE), (el(10, 'banner', 0, LOGO, MORE, deep), HOME, PICTURE))
        self.assertEqual(found['kinds'], ['graphic'])

    def test_an_element_moved_into_the_banner_is_not_listed_twice(self):
        moved = el(10, 'banner', 0, LOGO, MORE, FIND)
        self.assertIsNone(redrawn((TALL, *BODY), (moved, HOME, TITLE, PICTURE)))

    def test_a_banner_the_page_has_since_changed_is_no_redraw(self):
        """The older tree has "Sign in" in the header, and the page has "Account" in its place by the time the one swept is read."""
        at_top, low = page(0, COMPACT, *BODY, t=100), page(DEPTH, COMPACT, *BODY, t=500)
        self.assertIsNone(redrawn_banner(page(0, TALL, *BODY, t=900), low, at_top))


ROLES_LISTED = {'headings': ('heading', ('heading',)), 'links': ('link', ('link',)), 'graphics': ('graphic', ('image',)), 'formFields': ('formField', ('button',))}


class TheSweep(unittest.TestCase):
    """The walks are stand-ins that list what the tree they are given has, each with the mark `forward` of the test."""
    def swept(self, snap, forward):
        def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
            lists = {kind: [n['name'] for n in walker.snap['nodes'] if n['role'] in roles] for kind, (_, roles) in ROLES_LISTED.items()}
            return lists, [{'type': mark, 'forward': forward, 'prevStop': 'budget', 'nextStop': 'budget'} for mark, _ in ROLES_LISTED.values()]
        walker = lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[])
        modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                                        sweep=types.SimpleNamespace(Walker=walker, structure_sweep=structure_sweep, anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'end')))
        with mock.patch.object(sweeper, 'SweepSession', lambda snap: types.SimpleNamespace(snap=snap, refused=[])):
            return sweeper.sweep_snapshot(snap, modules)['lists']

    def tree(self, **over):
        top = page(0, TALL, *BODY)
        return dict(top, redrawnBanner=redrawn_banner(top, page(DEPTH, COMPACT, *BODY)), **over)

    TOP_S = {'headings': ['Title'], 'links': ['Home'], 'graphics': ['Logo', 'Picture'], 'formFields': ['English', 'Find']}

    def test_a_walk_up_meets_the_redrawn_banner(self):
        self.assertEqual(self.swept(self.tree(), 'tail'), dict(self.TOP_S, formFields=['More', 'Find']))

    def test_form_fields_walked_from_here_meet_it_and_graphics_do_not(self):
        tree = self.tree()
        tree['redrawnBanner'] = dict(tree['redrawnBanner'], nodes=page(DEPTH, el(10, 'banner', 0, MORE), *BODY)['nodes'][1:3])
        self.assertEqual(self.swept(tree, 'fromHere'), dict(self.TOP_S, formFields=['More', 'Find']))

    def test_a_kind_the_banner_does_not_name_keeps_its_list(self):
        tree = self.tree()
        tree['redrawnBanner'] = dict(tree['redrawnBanner'], kinds=['graphic'])
        self.assertEqual(self.swept(tree, 'tail'), self.TOP_S)

    def test_a_walk_from_the_top_does_not(self):
        self.assertEqual(self.swept(self.tree(), 'fromTop'), self.TOP_S)

    def test_the_tree_swept_is_not_changed(self):
        tree = self.tree()
        self.swept(tree, 'tail')
        self.assertIn('English', names(tree))

    def test_what_the_walk_does_not_meet_goes_from_the_same_sweep(self):
        lists = self.swept(self.tree(unmetWalkingUp={'graphic': [23]}), 'tail')
        self.assertEqual(lists['graphics'], ['Logo'])


# ---- the element the page took away

SIGN_IN = el(30, 'link', 100, name='Sign In')
MAIN = el(31, 'main', 0, el(32, 'link', 300, name='Story'))


def shown(at_top, snap, low):
    return names(with_what_scrolling_shows(snap, low, None, at_top))


class AnElementThePageTookAway(unittest.TestCase):
    """18139: `at_top` has "Sign In", the tree read after the scroll (`low`) does too, and the one swept, read later, has it no more."""
    def trees(self, low_t=500, at_top=(MAIN, SIGN_IN)):
        return page(0, *at_top, t=100), page(0, MAIN, t=900), page(DEPTH, MAIN, SIGN_IN, t=low_t)

    def test_it_is_not_added_back(self):
        self.assertEqual(shown(*self.trees()), ['main', 'Story'])

    def test_it_is_added_where_the_scrolled_tree_was_read_after_the_one_swept(self):
        """18153: the scroll did bring it back."""
        self.assertEqual(shown(*self.trees(low_t=950)), ['main', 'Story', 'Sign In'])

    def test_it_is_added_where_the_page_s_top_never_had_it(self):
        """18627."""
        self.assertEqual(shown(*self.trees(at_top=(MAIN,))), ['main', 'Story', 'Sign In'])

    def test_it_is_added_with_no_tree_of_the_top(self):
        _, snap, low = self.trees()
        self.assertEqual(shown(None, snap, low), ['main', 'Story', 'Sign In'])

    def test_it_is_not_added_back_inside_a_new_element(self):
        wrapper = el(33, 'paragraph', 100, SIGN_IN, window=True)
        at_top, snap = page(0, MAIN, SIGN_IN, t=100), page(0, MAIN, t=900)
        self.assertEqual(shown(at_top, snap, page(DEPTH, MAIN, wrapper, t=500)), ['main', 'Story', 'paragraph'])


# ---- the tree a load is walked from

class WhatIsWalked(StandInNvda):
    """The predictor's own tree of a `load`, with NVDA's side stood in for."""
    def test_the_load_s_tree_carries_it(self):
        predictor = Predictor(lambda record: None)
        for t, (depth, banner) in enumerate(((0, TALL), (DEPTH // 2, COMPACT), (DEPTH, COMPACT), (0, TALL)), 1): predictor.on_snapshot(page(depth, banner, *BODY, t=t * 1000))
        held = predictor.pages[1]
        walked = predictor.walked_for(held, held.state['snap'], 'load')
        self.assertEqual(sorted(walked['redrawnBanner']['kinds']), ['formField', 'graphic'])

    def test_the_load_s_tree_leaves_it_out(self):
        predictor = Predictor(lambda record: None)
        for t, (depth, elements) in enumerate(((0, (MAIN, SIGN_IN)), (DEPTH // 2, (MAIN, SIGN_IN)), (DEPTH, (MAIN, SIGN_IN)), (0, (MAIN,))), 1): predictor.on_snapshot(page(depth, *elements, t=t * 1000))
        held = predictor.pages[1]
        self.assertNotIn('Sign In', names(predictor.walked_for(held, held.state['snap'], 'load')))


# ---- white space with no box

ROLES = {name: number for number, name in node_facts.ROLES.items()}
BOX = [0, 0, 100, 20]


def convert(*texts):
    """The names of the texts of a page whose <footer> holds these `(text, box or None)`: the raw answers as the DevTools protocol gives them."""
    strings = []

    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)

    rows = [(-1, 'rootWebArea', '#document', None, BOX), (0, 'contentInfo', 'footer', None, BOX), *((1, 'staticText', '#text', text, box) for text, box in texts)]
    ax = [{'nodeId': str(i), 'ignored': False, 'chromeRole': {'value': ROLES[role]}, 'backendDOMNodeId': i, 'name': {'value': text or ''}, 'childIds': [str(j) for j, row in enumerate(rows) if row[0] == i],
           **({'parentId': str(parent)} if i else {})} for i, (parent, role, _, text, _) in enumerate(rows)]
    nodes = {'parentIndex': [row[0] for row in rows], 'nodeName': [s(row[2]) for row in rows], 'nodeType': [{'#document': 9, '#text': 3}.get(row[2], 1) for row in rows],
             'nodeValue': [-1 if row[3] is None else s(row[3]) for row in rows], 'backendNodeId': list(range(len(rows))), 'attributes': [[] for _ in rows]}
    boxed = {i: row[4] for i, row in enumerate(rows) if row[4]}
    layout = {'nodeIndex': list(boxed), 'styles': [[] for _ in boxed], 'bounds': list(boxed.values()), 'text': [-1 for _ in boxed]}
    dom = {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': layout}]}
    made = axtree.Converter().convert({'ax': ax, 'dom': dom, 'viewport': {}, 'page': {'url': 'http://x/', 'title': '', 'readyState': 'complete', 'lang': 'en'}})['nodes']
    return [n.get('name', '') for n in made if n['role'] == 'staticText']


class WhiteSpaceWithNoBox(unittest.TestCase):
    def test_it_is_no_node(self):
        self.assertEqual(convert(('\n  ', None), ('About', BOX), ('\t \r\f', None)), ['About'])

    def test_white_space_that_has_a_box_stays(self):
        self.assertEqual(convert(('\n  ', BOX)), ['\n  '])

    def test_a_no_break_space_stays(self):
        self.assertEqual(convert(('\xa0', BOX), ('\xa0', None)), ['\xa0', '\xa0'])

    def test_words_with_no_box_stay(self):
        self.assertEqual(convert((' Menu ', None)), [' Menu '])

    def test_an_element_with_no_box_and_no_text_stays(self):
        self.assertFalse(axtree.is_white_space_without_box(types.SimpleNamespace(partial=False, get=lambda b: {'type': 1, 'text': ''}), 1))

    def test_a_part_of_a_page_says_nothing_of_boxes(self):
        self.assertFalse(axtree.is_white_space_without_box(types.SimpleNamespace(partial=True, get=lambda b: {'type': 3, 'text': ' '}), 1))


if __name__ == '__main__':
    unittest.main()
