"""A11-996: a button the scroll drops, with another shown in its place, is listed as that other one where a walk up from the end meets the header while the page is still scrolled (18689's "MENU"). The trees are the
tests' own."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor import scrolling
from predictor.predictor import Predictor
from test_node_loss import node

HEIGHT = 800


def tree(depth, *header, below=2000):
    """The page scrolled `depth` pixels down: a header holding `header`, each `(number, role, name)`, and a button `below` pixels down the page. The number is the element's from tree to tree."""
    def element(ix, number, role, name, top, **extra):
        return node(ix, role, name, uid=f'u{number}', backendId=100 + number, location={'left': 0, 'top': top, 'width': 100, 'height': 20}, **extra)
    held = [element(2 + place, number, role, name, depth + 10, state={'offscreen': True} if depth else {}) for place, (number, role, name) in enumerate(header)]
    last = 2 + len(held)
    nodes = [node(0, 'rootWebArea', 'Shop', childrenIx=[1, last], depth=0), node(1, 'genericContainer', uid='header', backendId=99, childrenIx=list(range(2, last))), *held,
             element(last, 50, 'button', 'Subscribe', below)]
    return {'nodes': nodes, 'focusIx': 0, 'url': 'http://x/', 'viewport': {'pageY': depth, 'clientHeight': HEIGHT}}


AT_TOP = (1, 'button', 'Menu')
SCROLLED = (2, 'button', 'Menu MENU')


def buttons(snap): return [n['name'] for n in snap['nodes'] if n['role'] == 'button']


class SwappedByTheScroll(unittest.TestCase):
    def walked(self, at_top, scrolled, **over):
        return scrolling.with_swapped_buttons(tree(0, *at_top, **over), tree(900, *scrolled, **over))

    def test_it_is_listed_with_the_name_the_scrolled_page_has(self):
        walked = self.walked([AT_TOP], [SCROLLED])
        self.assertEqual(buttons(walked), ['Menu MENU', 'Subscribe'])
        self.assertNotIn('offscreen', walked['nodes'][2]['state'])

    def test_one_the_scroll_only_drops_stays(self):
        self.assertEqual(buttons(self.walked([AT_TOP, (3, 'button', 'Search')], [])), ['Menu', 'Search', 'Subscribe'])

    def test_one_the_scroll_only_adds_is_not_put_in(self):
        self.assertEqual(buttons(self.walked([], [SCROLLED])), ['Subscribe'])

    def test_a_button_that_only_moved_is_not_swapped(self):
        self.assertEqual(buttons(self.walked([AT_TOP, (3, 'button', 'Search')], [(3, 'button', 'Search'), AT_TOP])), ['Menu', 'Search', 'Subscribe'])

    def test_a_link_in_the_same_place_is_not_swapped(self):
        walked = self.walked([(1, 'link', 'Got a tip?')], [(2, 'link', 'Home')])
        self.assertEqual([n['name'] for n in walked['nodes'] if n['role'] == 'link'], ['Got a tip?'])

    def test_not_where_the_walk_up_has_reached_the_top_of_the_page(self):
        """The next button below needs no scroll, so the page is drawn as at its top when the walk goes on up."""
        self.assertEqual(buttons(self.walked([AT_TOP], [SCROLLED], below=100)), ['Menu', 'Subscribe'])

    def test_one_the_tree_already_has_is_not_put_in_twice(self):
        snap = tree(0, AT_TOP, SCROLLED)
        self.assertEqual(buttons(scrolling.with_swapped_buttons(snap, tree(900, SCROLLED))), ['Menu', 'Menu MENU', 'Subscribe'])

    def test_buttons_are_not_paired_where_the_element_holds_more_of_them_than_before(self):
        self.assertEqual(buttons(self.walked([AT_TOP], [(4, 'button', 'Offer'), SCROLLED])), ['Menu', 'Subscribe'])

    def test_the_button_that_holds_the_focus_stays(self):
        snap = dict(tree(0, AT_TOP), focusIx=2)
        self.assertEqual(buttons(scrolling.with_swapped_buttons(snap, tree(900, SCROLLED))), ['Menu', 'Subscribe'])

    def test_one_is_not_put_in_where_a_sweep_would_not_read_it(self):
        low = tree(900, SCROLLED)
        low['nodes'][2]['ariaHidden'] = 1
        self.assertEqual(buttons(scrolling.with_swapped_buttons(tree(0, AT_TOP), low)), ['Menu', 'Subscribe'])

    def test_one_that_holds_an_element_the_tree_has_elsewhere_is_not_put_in(self):
        low = tree(900, SCROLLED)
        low['nodes'][2]['childrenIx'] = [4]
        low['nodes'].append(node(4, 'image', 'Logo', backendId=150))
        snap = tree(0, AT_TOP)
        snap['nodes'][-1]['backendId'] = 150
        self.assertEqual(buttons(scrolling.with_swapped_buttons(snap, low)), ['Menu', 'Subscribe'])

    def test_a_link_to_the_top_inside_the_button_moves_to_the_other(self):
        snap = tree(0, AT_TOP)
        snap['nodes'][2]['childrenIx'] = [4]
        snap['nodes'].append(node(4, 'image', 'Icon', uid='u70', backendId=170))
        snap['topLinks'] = [{'parentIx': 2, 'before': 4, 'nodes': [{'backendId': 500}]}]
        found, = scrolling.with_swapped_buttons(snap, tree(900, SCROLLED))['topLinks']
        self.assertEqual((found['parentIx'], found['before']), (2, 2))

    def test_a_link_to_the_top_keeps_its_place_beside_a_swapped_button(self):
        snap = dict(tree(0, AT_TOP), topLinks=[{'parentIx': 1, 'before': 2, 'nodes': [{'backendId': 500}]}])
        swapped = scrolling.with_swapped_buttons(snap, tree(900, SCROLLED))
        found, = swapped['topLinks']
        self.assertEqual((swapped['nodes'][found['parentIx']]['uid'], swapped['nodes'][found['before']]['name']), ('header', 'Menu MENU'))

    def walked_load(self, at_top, scrolled):
        predictor = Predictor.__new__(Predictor)
        predictor.dialog_read_from = lambda page, snap: None
        page = type('Page', (), {'low': scrolled, 'passed': None, 'at_top': None, 'scrolled_at': None})()
        return buttons(predictor.walked_for(page, at_top, 'load'))

    def test_the_walked_load_has_it(self):
        self.assertEqual(self.walked_load(tree(0, AT_TOP), tree(900, SCROLLED)), ['Menu MENU', 'Subscribe'])

    def test_a_button_the_scroll_adds_below_does_not_count_as_one_it_keeps(self):
        low = tree(900, SCROLLED)
        low['nodes'][-1].update(uid='u60', backendId=160, name='Back to top')
        self.assertEqual(self.walked_load(tree(0, AT_TOP, below=100), low), ['Menu', 'Subscribe', 'Back to top'])


if __name__ == '__main__':
    unittest.main()
