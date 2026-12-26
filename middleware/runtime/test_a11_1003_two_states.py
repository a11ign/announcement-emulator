"""A11-1003 (18514): a hero draws its pictures as the page is scrolled and the page keeps them there, under an element that the tree at the top has, before the rest of the page. The fleet's NVDA lists them, so
`with_what_scrolling_shows` adds a new part that shows pictures and nothing else where a tree read at another depth has each of them as the same element at the same place in the document. The trees are the tests' own."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor.scrolling import unmet_from_the_top, with_what_scrolling_shows

HERO, WRAPPER, PICTURE, PHOTO = 20, 30, 31, 32      # backendIds


def tree(depth, hero_holds, t=1, above=()):
    """A page of a hero, with `hero_holds` in it, and a link after it. `above` is put before the hero. A node is (backendId, role, name, place, children)."""
    nodes = []
    def put(made, level):
        backend, role, name, place, kids = made
        node = {'ix': len(nodes), 'uid': backend + 100, 'backendId': backend, 'role': role, 'name': name, 'depth': level, 'state': {'offscreen': True}, 'childrenIx': []}
        if place is not None: node['location'] = {'left': place[0], 'top': place[1], 'width': 100, 'height': 100}
        nodes.append(node)
        node['childrenIx'] = [put(kid, level + 1) for kid in kids]
        return node['ix']
    put((1, 'rootWebArea', 'Shop', (0, 0), [*above, (HERO, 'genericContainer', '', (0, 100), list(hero_holds)), (90, 'link', 'Cart', (0, 9000), [])]), 0)
    return {'nodes': nodes, 'focusIx': 0, 't': t, 'viewport': {'pageY': depth, 'clientHeight': 988}}


def picture(backend=PICTURE, place=(0, 3000), name='Campus', wrapped_by=WRAPPER, beside=()):
    return (wrapped_by, 'genericContainer', '', place, [(backend, 'image', name, place, []), *beside])


NO_OTHER_TREE = object()


def shown(*low_holds, other_holds=None, other_depth=3000, low_depth=4000, at_top=None):
    """The `backendId`s that `with_what_scrolling_shows` adds to the page read at the top, from the tree read at `low_depth`, told with one read at `other_depth`."""
    snap = tree(0, [], t=2)
    other = None if other_holds is NO_OTHER_TREE else tree(other_depth, low_holds if other_holds is None else other_holds)
    merged = with_what_scrolling_shows(snap, tree(low_depth, low_holds), other, at_top)
    return sorted({node['backendId'] for node in merged['nodes']} - {node['backendId'] for node in snap['nodes']})


class PicturesThePageKeeps(unittest.TestCase):
    def test_pictures_both_scrolled_trees_have_in_one_place_are_added_and_not_off_screen(self):
        self.assertEqual(shown(picture()), [WRAPPER, PICTURE])
        merged = with_what_scrolling_shows(tree(0, [], t=2), tree(4000, [picture()]), tree(3000, [picture()]))
        self.assertEqual([node['state'] for node in merged['nodes'] if node.get('backendId') == PICTURE], [{}])

    def test_a_picture_that_is_the_part_itself_is_added(self):
        bare = (PICTURE, 'image', 'Campus', (0, 3000), [])
        self.assertEqual(shown(bare), [PICTURE])

    def test_every_picture_of_the_part_must_be_kept(self):
        two = picture(beside=[(PHOTO, 'image', 'Library', (0, 3200), [])])
        self.assertEqual(shown(two), [WRAPPER, PICTURE, PHOTO])
        self.assertEqual(shown(two, other_holds=[picture()]), [])

    def test_a_picture_drawn_anew_as_an_item_of_a_carousel_is_not_added(self):
        self.assertEqual(shown(picture(), other_holds=[picture(backend=PHOTO)]), [])

    def test_a_picture_that_has_moved_is_not_added(self):
        for place in ((0, 3400), (400, 3000)):
            self.assertEqual(shown(picture(), other_holds=[picture(place=place)]), [], place)

    def test_a_picture_without_a_place_is_not_added(self):
        self.assertEqual(shown(picture(place=None)), [])
        self.assertEqual(shown(picture(), other_holds=[picture(place=None)]), [])

    def test_a_part_that_shows_more_than_pictures_is_not_added(self):
        for more in ((40, 'link', 'Visit', (0, 3200), []), (40, 'staticText', 'Visit', (0, 3200), []), (40, 'genericContainer', 'Visit us', (0, 3200), []), (40, 'link', '', (0, 3200), [])):
            self.assertEqual(shown(picture(beside=[more])), [], more[1])

    def test_a_part_that_holds_more_than_pictures_is_not_added_though_the_page_has_the_rest(self):
        link = (90, 'link', 'Cart', (0, 9000), [])      # `tree` has this element after the hero at every depth
        self.assertEqual(shown(picture(beside=[link])), [])

    def test_a_part_with_no_picture_is_not_added(self):
        self.assertEqual(shown((WRAPPER, 'genericContainer', '', (0, 3000), [])), [])

    def test_one_reading_of_a_depth_says_nothing_of_what_the_page_keeps(self):
        self.assertEqual(shown(picture(), other_holds=NO_OTHER_TREE), [])
        self.assertEqual(shown(picture(), other_depth=4000), [])

    def test_a_picture_the_page_removed_since_it_showed_it_is_not_added(self):
        self.assertEqual(shown(picture(), at_top=tree(0, [picture()])), [])

    def test_a_walk_down_from_the_top_still_leaves_it_out_where_only_a_scroll_shows_it(self):
        first = [(2, 'link', 'Skip', (0, 10), [])]
        snap, low = tree(0, [], t=2, above=first), tree(4000, [picture()], above=first)
        walked = with_what_scrolling_shows(snap, low, tree(3000, [picture()], above=first))
        self.assertEqual(unmet_from_the_top(snap, low, walked), {'graphic': [PICTURE + 100]})


if __name__ == '__main__':
    unittest.main()
