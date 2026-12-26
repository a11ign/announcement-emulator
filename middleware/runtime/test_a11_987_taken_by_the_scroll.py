"""A11-987: a link the page drops while it is scrolled is not in a list that NVDA walks once, up from the end (18521: a promo bar's link, drawn again once the page was back at its top, took the landmark's words from
the link before it). A walk that goes on from the top meets it (18631, 18689), and so does one up where the next element below needs no scroll (18128). The trees are the tests' own."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor.predictor import Predictor
from test_node_loss import StandInNvda, node
from test_replay import HAVE, replay_file

QUIET = 2e12      # a clock past every tree's quiet
HEIGHT = 800
NAMES = {'headings': 'heading', 'links': 'link', 'graphics': 'image', 'formFields': 'button', 'landmarks': 'banner'}


def element(ix, role, name, top, **extra):
    return node(ix, role, name, depth=1, backendId=100 + ix, location={'left': 0, 'top': top, 'width': 100, 'height': 20}, **extra)


def page(t, depth, *elements, **over):
    """The page scrolled `depth` pixels down, with these elements, each `(number, role, name, top)`: the number is the element's from tree to tree."""
    nodes = [node(0, 'rootWebArea', 'Shop', childrenIx=list(range(1, len(elements) + 1)), depth=0, docLoaded=True, docUrl='http://x/')]
    for ix, (number, role, name, top) in enumerate(elements, 1): nodes.append(dict(element(number, role, name, top), ix=ix))
    return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': 'http://x/', 't': t, 'page': 1, 'seq': t, 'why': ['mutation'],
            'viewport': {'pageX': 0, 'pageY': depth, 'clientWidth': 1000, 'clientHeight': HEIGHT}, **over}


PROMO = (1, 'link', 'Details', 150)
FAR = (2, 'link', 'Gift cards', 2000)
NEAR = (2, 'link', 'Gift cards', 200)


class WalkedOnceUp(StandInNvda):
    def setUp(self):
        super().setUp()
        self.forward, self.records, self.t = 'tail', [], 0

        def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
            lists = {kind: [n['name'] for n in walker.snap['nodes'] if n['role'] == role] for kind, role in NAMES.items()}
            forward = {kind: self.forward for kind in ('heading', 'graphic', 'link')} | {'formField': 'fromHere', 'landmark': 'fromHere'}
            return lists, [{'type': kind, 'forward': way, 'prevStop': 'exhausted', 'nextStop': 'exhausted'} for kind, way in forward.items()]
        sys.modules['sweep'].structure_sweep = structure_sweep
        self.predictor = Predictor(self.records.append)

    def show(self, depth, *elements, quiet=False):
        self.t += 1000
        self.predictor.on_snapshot(page(self.t, depth, *elements))
        if quiet: self.predictor.settle_states(QUIET)

    def dropped_and_drawn_again(self, *elements, gone=(PROMO,), depth=900, quiet_first=False):
        rest = tuple(e for e in elements if e not in gone)
        self.show(0, *elements, quiet=quiet_first)
        self.show(depth, *rest)
        self.show(0, *elements, quiet=True)
        return self.lists()

    def lists(self):
        self.predictor.finish()
        return [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load'][-1]['lists']

    def test_it_is_not_in_the_list_of_a_walk_up_that_reached_the_top(self):
        self.assertEqual(self.dropped_and_drawn_again(PROMO, FAR)['links'], ['Gift cards'])

    def test_a_heading_and_a_graphic_are_not_either(self):
        heading, picture = (3, 'heading', 'Sale', 160), (4, 'image', 'Badge', 170)
        below = (5, 'heading', 'Shop', 2000), (6, 'image', 'Card', 2000)
        lists = self.dropped_and_drawn_again(heading, picture, *below, gone=(heading, picture))
        self.assertEqual((lists['headings'], lists['graphics']), (['Shop'], ['Card']))

    def test_nor_in_a_late_sweep_where_the_page_dropped_it_after_its_load_went_quiet(self):
        self.show(0, PROMO, FAR, quiet=True)
        self.show(900, FAR)
        self.show(0, PROMO, FAR, (3, 'link', 'Feedback', 2100), quiet=True)
        self.assertEqual(self.lists()['links'], ['Gift cards', 'Feedback'])

    def test_nor_where_the_page_was_scrolled_before_its_load(self):
        """18521: the link is drawn only in a tree of the loading document, and the first tree of the loaded one is scrolled."""
        loading = page(500, 0, PROMO, FAR)
        loading['nodes'][0]['docLoaded'] = False
        self.predictor.on_snapshot(loading)
        self.show(900, FAR)
        self.show(0, PROMO, FAR, quiet=True)
        self.assertEqual(self.lists()['links'], ['Gift cards'])

    def test_what_the_page_first_draws_once_it_is_scrolled_stays(self):
        self.show(0, FAR)
        self.show(900, FAR)
        self.show(0, PROMO, FAR, quiet=True)
        self.assertEqual(self.lists()['links'], ['Details', 'Gift cards'])

    def test_it_is_where_the_walk_went_on_from_the_top(self):
        self.forward = 'fromTop'
        self.assertEqual(self.dropped_and_drawn_again(PROMO, FAR)['links'], ['Details', 'Gift cards'])

    def test_it_is_where_the_next_one_below_needs_no_scroll(self):
        self.assertEqual(self.dropped_and_drawn_again(PROMO, NEAR)['links'], ['Details', 'Gift cards'])

    def test_it_is_where_none_of_its_kind_is_below(self):
        self.assertEqual(self.dropped_and_drawn_again((2, 'link', 'Home', 20), PROMO)['links'], ['Home', 'Details'])

    def test_a_form_field_and_a_landmark_dropped_the_same_way_stay(self):
        button, banner = (3, 'button', 'Close', 160), (4, 'banner', 'Promo', 140)
        lists = self.dropped_and_drawn_again(banner, button, PROMO, FAR, gone=(banner, button, PROMO))
        self.assertEqual((lists['formFields'], lists['landmarks'], lists['links']), (['Close'], ['Promo'], ['Gift cards']))

    def test_a_link_in_a_heading_that_is_left_out_stays_where_the_links_walk_meets_it(self):
        def tree(t, depth, dropped):
            heading, inner, near, far = (element(3, 'heading', 'Sale', 160, childrenIx=[2]), element(4, 'link', 'Shop sale', 170), element(5, 'link', 'Near', 200), element(6, 'heading', 'Shop', 2000))
            shown = page(t, depth)
            kids = [near, far] if dropped else [heading, inner, near, far]
            for ix, made in enumerate(kids, 1): shown['nodes'].append(dict(made, ix=ix))
            shown['nodes'][0]['childrenIx'] = [n['ix'] for n in shown['nodes'][1:] if n['uid'] != 4]
            return shown
        for depth, dropped, t in ((0, False, 1000), (900, True, 2000), (0, False, 3000)): self.predictor.on_snapshot(tree(t, depth, dropped))
        lists = self.lists()
        self.assertEqual((lists['headings'], lists['links']), (['Shop'], ['Shop sale', 'Near']))

    def test_it_is_where_the_next_one_below_is_fixed_in_the_window(self):
        self.show(0, PROMO, (2, 'link', 'Chat', 700))
        self.show(900, (2, 'link', 'Chat', 1600))
        self.show(0, PROMO, (2, 'link', 'Chat', 700), quiet=True)
        self.assertEqual(self.lists()['links'], ['Details', 'Chat'])

    def test_what_stays_in_the_tree_read_further_down_stays(self):
        self.show(0, PROMO, FAR)
        self.show(900, FAR)
        self.show(1800, PROMO, FAR)
        self.show(0, PROMO, FAR, quiet=True)
        self.assertEqual(self.lists()['links'], ['Details', 'Gift cards'])


class WhatTheSweeperIsSent(StandInNvda):
    def walked(self, *trees):
        predictor = Predictor(lambda record: None)
        for t, (depth, elements) in enumerate(trees, 1): predictor.on_snapshot(page(t * 1000, depth, *elements))
        held = predictor.pages[1]
        return predictor.walked_for(held, held.state['snap'], 'load')

    def test_a_page_that_lost_nothing_is_walked_as_it_was(self):
        for trees in ([(0, (PROMO, FAR))], [(0, (PROMO, FAR)), (900, (PROMO, FAR)), (0, (PROMO, FAR))]):
            self.assertNotIn('unmetWalkingUp', self.walked(*trees))

    def test_nor_is_a_tree_from_before_the_scroll(self):
        """A state that keeps the tree it had before the scroll: nothing was drawn again in it."""
        self.assertNotIn('unmetWalkingUp', self.walked((0, (PROMO, FAR)), (900, (FAR,))))

    def test_nor_is_one_whose_element_never_came_back(self):
        walked = self.walked((0, (PROMO, FAR)), (900, (FAR,)), (0, (FAR,)))
        self.assertNotIn('unmetWalkingUp', walked)


def shop(t, depth, promo):
    """A banner with a promo link and the cart, and a link far down the page."""
    def made(ix, role, name, top, kids=(), tag='a'):
        return {'ix': ix, 'uid': ix, 'backendId': 100 + ix, 'role': role, 'name': name, 'htmlTag': tag, 'childrenIx': list(kids), 'language': 'en', 'location': {'left': 0, 'top': top, 'width': 200, 'height': 20},
                'state': {'focusable': True, 'linked': True} if role == 'link' else {}, **({'display': 'block'} if role != 'link' else {'url': 'http://x/' + name, 'defaultActionVerb': 'jump', 'display': 'inline'}),
                **({'nameFrom': 'contents'} if role == 'link' else {})}
    nodes = [made(0, 'rootWebArea', 'Shop', 0, (1, 6)), made(1, 'banner', '', 0, (2, 4) if promo else (2,), 'header'), made(2, 'link', 'Cart', 40, (3,)), made(3, 'staticText', 'Cart', 40, tag=''),
             *([made(4, 'link', 'Details', 150, (5,)), made(5, 'staticText', 'Details', 150, tag='')] if promo else []), made(6, 'link', 'Gift cards', 2000, (7,)), made(7, 'staticText', 'Gift cards', 2000, tag='')]
    ix_of = {n['uid']: i for i, n in enumerate(nodes)}
    for i, n in enumerate(nodes):
        n['ix'], n['childrenIx'] = i, [ix_of[k] for k in n['childrenIx']]
        for place, kid in enumerate(n['childrenIx']): nodes[kid].update(indexInParent=place, depth=n.setdefault('depth', 0) + 1)
    nodes[0].update(docLoaded=True, docUrl='http://x/', docTitle='Shop', url='http://x/')
    return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': 'http://x/', 't': t, 'page': 1, 'seq': t, 'ms': 20, 'why': ['mutation'], 'viewport': {'pageX': 0, 'pageY': depth, 'clientWidth': 1000, 'clientHeight': HEIGHT}}


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    def test_the_next_link_up_has_the_landmark_s_words(self):
        rows = [{'k': 'snap', 'arrived': t / 1000, 'body': shop(t, depth, promo)} for t, depth, promo in ((1000, 0, True), (1400, 900, False), (1800, 0, True))]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'recording.jsonl')
            with open(path, 'w', encoding='utf-8') as f: f.writelines(json.dumps(row) + '\n' for row in rows)
            records = replay_file(path)['records']
        links = [r for r in records if r['kind'] == 'sweep' and r['trigger'] == 'load'][-1]['lists']['links']
        self.assertEqual(links, ['banner landmark, Cart, link', 'Gift cards, link'])


if __name__ == '__main__': unittest.main()
