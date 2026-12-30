"""A11-807: what each page told the predictor is counted as it arrives, and the totals give it: the keys and focus moves of each page, with the time of the first event or tree it gave. A page whose script has gone
deaf gives trees and no events, which nothing counted from what was told can show (page 18626 of exam 5 was read with 2 predicted utterances for a walk of 160 stops, and the report said nothing); the middleware
sets these counts against the keys the test pressed (`src/silence.ts`).

No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor.predictor import Predictor
from test_lost_events import Predicting, key, focus, page_tree


class WhatThePagesGave(Predicting):
    def test_the_keys_and_the_focus_moves_of_each_page_are_counted_by_the_page(self):
        self.hear(key(20, page=1), key(30, page=1), focus(40, page=1), key(50, page=2, url='http://y/'), focus(60, page=2, url='http://y/'), focus(70, page=2, url='http://y/'))
        heard = self.predictor.finish()['heard']
        self.assertEqual(heard, [{'page': 1, 't': 20, 'url': 'http://x/', 'keys': 2, 'focusMoves': 1, 'byKey': {'character': 2}}, {'page': 2, 't': 50, 'url': 'http://y/', 'keys': 1, 'focusMoves': 2, 'byKey': {'character': 1}}])

    def test_the_keys_are_counted_by_their_names_and_no_typed_character_is_one(self):
        """A11-1162: the middleware sets these against the named keys the test pressed, so that one press of many that never came shows."""
        presses = [{'name': 'Tab'}, {'name': 'Tab'}, {'name': 'Tab', 'shift': True}, {'name': 'Home', 'ctrl': True}, {'name': 's'}, {'name': '3'}]
        self.hear(*(key(20 + at, page=1, **press) for at, press in enumerate(presses)))
        self.predictor.restart()
        self.hear(key(900, name='Tab', page=1))
        heard = self.predictor.finish()['heard'][0]
        self.assertEqual((heard['keys'], heard['byKey']), (7, {'Tab': 3, 'Shift+Tab': 1, 'Control+Home': 1, 'character': 2}))

    def test_a_page_that_gave_only_trees_is_heard_with_no_keys_and_no_focus_moves(self):
        self.predictor.on_snapshot(page_tree(100))
        self.assertEqual(self.predictor.finish()['heard'], [{'page': 1, 't': 100, 'url': 'http://x/', 'keys': 0, 'focusMoves': 0, 'byKey': {}}])

    def test_the_time_of_a_page_is_the_earliest_of_its_first_event_and_its_first_tree(self):
        self.predictor.on_snapshot(page_tree(100))
        self.hear(key(40, page=1), key(300, page=1))
        self.assertEqual([(h['t'], h['keys']) for h in self.predictor.finish()['heard']], [(40, 2)])
        self.predictor = Predictor(self.records.append)
        self.hear(key(300, page=1))
        self.predictor.on_snapshot(page_tree(100))
        self.assertEqual([(h['t'], h['keys']) for h in self.predictor.finish()['heard']], [(100, 1)])

    def test_an_event_with_no_address_does_not_take_the_page_s_address_away(self):
        self.hear(key(50, page=1), dict(key(40, page=1), url=None, pageUrl=None))
        self.assertEqual([(h['t'], h['url']) for h in self.predictor.finish()['heard']], [(40, 'http://x/')])

    def test_the_counts_are_kept_when_the_browser_is_reached_again(self):
        self.predictor.on_snapshot(page_tree(100))
        self.hear(key(110, page=1), focus(120, page=1))
        self.predictor.restart()
        self.hear(key(900, page=4))
        heard = {h['page']: (h['keys'], h['focusMoves']) for h in self.predictor.finish()['heard']}
        self.assertEqual(heard, {1: (1, 1), 4: (1, 0)})

    def test_what_is_heard_is_counted_though_nothing_of_it_is_told(self):
        """The counts are of arrival: a move of a page that never had a tree is lost, and still heard."""
        self.hear(focus(10, page=1), key(20, page=1))
        stats = self.predictor.finish()
        self.assertEqual((stats['lostEvents'], stats['heard'][0]['keys'], stats['heard'][0]['focusMoves']), (2, 1, 1))

    def test_a_focus_in_a_frame_is_no_move_of_the_page_and_an_event_of_no_page_is_counted_for_none(self):
        self.hear(focus(10, page=1, frame=True), key(20), key(30, page=True))
        self.assertEqual(self.predictor.finish()['heard'], [])

    def test_no_record_is_made_for_what_is_heard(self):
        self.hear(key(20, page=1))
        self.predictor.finish()
        self.assertEqual({r['kind'] for r in self.records} - {'lost'}, set())


if __name__ == '__main__': unittest.main()
