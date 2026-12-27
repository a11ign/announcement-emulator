"""A11-1023 (18128): the header a scroll redraws is listed from the scrolled tree whose swap is furthest along (`tree_of_the_redrawn_banner`), not from the one read furthest down, which a slow browser can read in the
middle of the swap. The trees are the tests' own."""
import itertools, unittest

from predictor.predictor import Predictor
from predictor.scrolling import further_swapped, tree_of_the_redrawn_banner
from test_a11_1010_redrawn_gone_and_blank import BODY, COMPACT, DEPTH, ENGLISH, LOGO, MORE, TALL, el, page
from test_node_loss import StandInNvda

BOTH = el(10, 'banner', 0, LOGO, ENGLISH, MORE)


class TheHeaderThatIsListed(StandInNvda):
    def banner_of_the_load(self, *scrolled, at_top=True):
        """The names under the redrawn banner of the tree walked for a `load` whose scrolled trees are `(depth, banner)`, in the order read, between the page's top before and after; None where there is none."""
        predictor = Predictor(lambda record: None)
        trees = [(0, TALL)] * at_top + [*scrolled, (0, TALL)]
        for t, (depth, banner) in enumerate(trees, 1): predictor.on_snapshot(page(depth, banner, *BODY, t=t * 1000))
        held = predictor.pages[1]
        found = predictor.walked_for(held, held.state['snap'], 'load').get('redrawnBanner')
        return found and sorted(n['name'] for n in found['nodes'][1:])

    def test_the_deepest_tree_holds_the_old_header_alone(self):
        self.assertEqual(self.banner_of_the_load((DEPTH, TALL), (DEPTH // 2, COMPACT)), ['Logo', 'More'])

    def test_the_deepest_tree_holds_both_headers(self):
        self.assertEqual(self.banner_of_the_load((DEPTH, BOTH), (DEPTH // 2, COMPACT)), ['Logo', 'More'])

    def test_it_is_the_same_whenever_and_wherever_the_finished_header_was_read(self):
        for first, second in itertools.permutations((DEPTH, DEPTH // 2)):
            for finished, other in itertools.permutations(((first, COMPACT), (second, BOTH))):
                with self.subTest(read=(finished, other)):
                    self.assertEqual(self.banner_of_the_load(finished, other), ['Logo', 'More'])

    def test_of_three_trees_the_finished_one_read_last_is_kept(self):
        self.assertEqual(self.banner_of_the_load((DEPTH // 3, TALL), (DEPTH, TALL), (DEPTH // 2, COMPACT)), ['Logo', 'More'])

    def test_a_header_going_back_on_the_way_up_does_not_replace_the_finished_one(self):
        self.assertEqual(self.banner_of_the_load((DEPTH, TALL), (DEPTH // 2, COMPACT), (DEPTH // 3, BOTH), (DEPTH // 4, TALL)), ['Logo', 'More'])

    def test_trees_read_further_down_do_not_push_it_out(self):
        self.assertEqual(self.banner_of_the_load((DEPTH // 3, COMPACT), (DEPTH // 2, TALL), (DEPTH, TALL)), ['Logo', 'More'])

    def test_a_header_emptied_in_the_middle_of_the_swap_is_not_taken(self):
        empty = el(10, 'banner', 0)
        for read in itertools.permutations(((DEPTH, COMPACT), (DEPTH // 2, empty))):
            with self.subTest(read=[depth for depth, _ in read]):
                self.assertEqual(self.banner_of_the_load(*read), ['Logo', 'More'])

    def test_one_scrolled_tree_is_taken_as_it_is(self):
        self.assertEqual(self.banner_of_the_load((DEPTH, COMPACT)), ['Logo', 'More'])
        self.assertIsNone(self.banner_of_the_load((DEPTH, BOTH)))

    def test_with_no_tree_of_the_top_the_trees_kept_are_as_before(self):
        self.assertIsNone(self.banner_of_the_load((DEPTH // 3, TALL), (DEPTH, TALL), (DEPTH // 2, COMPACT), at_top=False))


class TheSecondTreeKept(StandInNvda):
    """`Page.passed` also tells what is fixed in the window (`stays_in_the_window`), so it is replaced only for a header swapped further than both trees kept."""
    def depth_of_passed(self, *scrolled):
        predictor = Predictor(lambda record: None)
        for t, (depth, banner) in enumerate([(0, TALL), *scrolled], 1): predictor.on_snapshot(page(depth, banner, *BODY, t=t * 1000))
        return predictor.pages[1].passed['viewport']['pageY']

    def test_it_stays_where_the_lowest_has_the_header_swapped_as_far(self):
        self.assertEqual(self.depth_of_passed((DEPTH, COMPACT), (DEPTH // 2, TALL), (DEPTH // 3, COMPACT)), DEPTH // 2)

    def test_it_stays_where_it_has_the_header_swapped_as_far(self):
        self.assertEqual(self.depth_of_passed((DEPTH, TALL), (DEPTH // 2, COMPACT), (DEPTH // 3, COMPACT)), DEPTH // 2)


class TheTreeChosen(unittest.TestCase):
    def setUp(self):
        self.snap = page(0, TALL, *BODY)

    def chosen_is_passed(self, low, passed):
        return tree_of_the_redrawn_banner(self.snap, low, passed) is passed

    def test_the_lowest_where_the_two_are_level(self):
        low, passed = page(DEPTH, COMPACT, *BODY), page(DEPTH // 2, COMPACT, *BODY)
        self.assertIs(tree_of_the_redrawn_banner(self.snap, low, passed), low)

    def test_the_lowest_where_there_is_no_other(self):
        low = page(DEPTH, TALL, *BODY)
        self.assertIs(tree_of_the_redrawn_banner(self.snap, low, None), low)

    def test_not_one_scrolled_no_further_than_the_tree_swept(self):
        self.assertFalse(self.chosen_is_passed(page(DEPTH, TALL, *BODY), page(0, COMPACT, *BODY)))

    def test_not_one_of_another_document(self):
        other = page(DEPTH // 2, COMPACT, *BODY)
        other['nodes'][0]['uid'] = 99
        self.assertFalse(self.chosen_is_passed(page(DEPTH, TALL, *BODY), other))

    def test_not_one_that_has_not_the_banner(self):
        self.assertFalse(self.chosen_is_passed(page(DEPTH, TALL, *BODY), page(DEPTH // 2, el(11, 'banner', 0, MORE), *BODY)))

    def test_the_lowest_where_the_page_has_removed_the_header_there(self):
        self.assertFalse(self.chosen_is_passed(page(DEPTH, *BODY), page(DEPTH // 2, COMPACT, *BODY)))

    def test_not_one_that_has_emptied_the_header(self):
        self.assertFalse(self.chosen_is_passed(page(DEPTH, COMPACT, *BODY), page(DEPTH // 2, el(10, 'banner', 0), *BODY)))

    def test_one_with_the_banner_is_further_than_one_without(self):
        self.assertTrue(further_swapped(self.snap, page(DEPTH // 2, COMPACT, *BODY), page(DEPTH, *BODY)))

    def test_a_second_banner_that_a_tree_lacks_does_not_count_for_it(self):
        second = el(40, 'banner', 100, el(41, 'link', 110, name='Skip'))
        self.snap = page(0, TALL, second, *BODY)
        self.assertFalse(further_swapped(self.snap, page(DEPTH // 2, TALL, *BODY), page(DEPTH, TALL, second, *BODY)))
        self.assertTrue(further_swapped(self.snap, page(DEPTH // 2, COMPACT, second, *BODY), page(DEPTH, TALL, *BODY)))


if __name__ == '__main__':
    unittest.main()
