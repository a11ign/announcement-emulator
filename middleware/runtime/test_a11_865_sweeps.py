"""A11-865: a walk from the top that the fleet's worker ends where it meets the walk back (screenreader-worker `src/sweep-meeting.ts`, A11-804). Foresay's planned walk ends there too, so that the caret is left where the
fleet's was and the next sweep, of the landmarks, starts from there. Every page here is a model made for the test."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_sweep_under_a_plan import rows, walk, with_head
import sweep


def meeting(cap, census=None, **head):
    return {'caps': {'link': cap}, 'forward': {'link': 'fromTop'}, 'meet': {'link': census}, **head}


class AWalkFromTheTopThatMeetsTheWalkBack(unittest.TestCase):
    def test_a_long_run_ends_it_and_the_rows_read_again_are_listed_once(self):
        out, prev, nxt, _, page = walk(30, meeting(20))
        self.assertEqual(out, rows(range(29, 9, -1), range(1, 10)))      # the walk from the top steps past the element it starts on
        self.assertEqual((prev['stop'], nxt['stop'], nxt['steps']), ('budget', 'met', 19))
        self.assertEqual(page.at, 19)      # the caret is left there, for the sweep that goes on from it

    def test_the_element_read_at_the_top_is_counted_in_the_run(self):
        out, _, nxt, extra, _ = walk(30, meeting(20, head={'link': True}))
        self.assertEqual((out, nxt['stop'], extra['head']), (rows(range(29, 9, -1), range(0, 10)), 'met', 'read'))

    def test_a_short_run_ends_it_only_where_the_pages_count_agrees(self):
        _, _, nxt, _, _ = walk(30, meeting(20, census=30))
        self.assertEqual((nxt['stop'], nxt['steps']), ('met', 13))
        _, _, nxt, _, _ = walk(30, meeting(20, census=50))
        self.assertEqual((nxt['stop'], nxt['steps']), ('met', 19))      # the long run's own proof, six steps later

    def test_walks_that_do_not_reach_each_other_take_every_step(self):
        out, _, nxt, _, _ = walk(100, meeting(30))
        self.assertEqual((out, nxt['stop']), (rows(range(99, 69, -1), range(1, 31)), 'budget'))

    def test_a_plan_whose_record_watched_for_no_meeting_is_walked_to_its_cap(self):
        out, _, nxt, _, page = walk(30, with_head(20))
        self.assertEqual((nxt['stop'], page.at, len(out)), ('budget', 19, 30))


class TheSameElement(unittest.TestCase):
    def test_container_words_in_front_do_not_make_another_element(self):
        self.assertTrue(sweep.same_element('main landmark, Home, link', 'Home, link'))
        self.assertFalse(sweep.same_element('Go Home, link', 'Home, link'))


if __name__ == '__main__': unittest.main()
