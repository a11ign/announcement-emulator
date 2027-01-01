"""A11-1227: a tree answers a key only if it was read after it.

With the page's clock held, time stands while a tree is read, so a tree read before the focus left an element can carry the Tab's own millisecond and still have the focus there. Where the next key says the document
has the focus, the key decides such a tree.

No NVDA: the stand-ins of `test_a11_982_stops.py`."""
import unittest

from predictor.page import LATE_FOCUS_MS
from test_a11_909_silent_tab import Telling, field
from test_a11_982_stops import next_key, of, tab

FIELD, DOCUMENT = 'focus on 3', 'focus on 0'


class ATreeOfTheKeysMillisecond(Telling):
    def stops_of_the_tab(self, *steps, at=10):
        """What the Tab at `at` is told, after a field at node 3 took the focus."""
        self.predictor.repeat_focus = lambda *_: f"focus on {self.predictor.doc.s.snap['focusIx']}"
        self.run_page(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), *steps)
        return [stop[3] for stop in self.stops() if stop[0] == at]

    def test_one_that_still_has_the_left_element_gives_way_to_a_key_on_the_body(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 10, focused=3), next_key(30), of('one', 40)), [DOCUMENT])

    def test_the_key_decides_where_the_newest_tree_is_of_its_own_millisecond_and_has_the_next_stop(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 10, focused=3), of('one', 30, focused=1), next_key(30), of('one', 40)), [DOCUMENT])

    def test_one_of_a_later_millisecond_still_decides(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 14, focused=3), next_key(30), of('one', 40)), [FIELD])

    def test_a_tab_that_stays_on_its_element_still_says_that_element(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 10, focused=3), next_key(30, tag='INPUT'), of('one', 40, focused=3)), [FIELD])

    def test_one_read_before_a_held_tab_was_let_go_gives_way_too(self):
        let_go = {'e': 'let-go', 't': 20, 'url': 'http://x/', 'pageUrl': 'http://x/'}
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 12, focused=3), let_go, of('one', 22, focused=3), next_key(30), of('one', 40), at=20), [DOCUMENT])

    def test_a_body_element_that_keeps_the_focus_is_still_said(self):
        seen = of('one', 10, focused=3); seen['nodes'][-1]['htmlTag'] = 'body'      # a key names it BODY too
        self.assertEqual(self.stops_of_the_tab(tab(10), seen, next_key(30), of('one', 40)), [FIELD])

    def test_the_key_answers_in_its_own_millisecond_where_the_tabs_tree_has_the_focus_nowhere(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 10, focused=-1), of('one', 30, focused=1), next_key(30), of('one', 40)), [DOCUMENT])

    def test_with_no_next_key_a_tree_of_a_later_moves_millisecond_does_not_decide(self):
        late = 10 + LATE_FOCUS_MS + 1
        self.assertEqual(self.stops_of_the_tab(tab(10), dict(field(late), doc='one'), of('one', late, focused=3)), [])

    def test_with_no_next_key_the_tree_decides(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 10, focused=3)), [FIELD])

    def test_one_with_another_element_than_the_one_left_is_not_the_keys_to_decide(self):
        self.assertEqual(self.stops_of_the_tab(tab(10), of('one', 10, focused=1), next_key(30), of('one', 40)), [])


if __name__ == '__main__': unittest.main()
