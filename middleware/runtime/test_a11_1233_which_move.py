"""A11-1233: a focus the walk did not stop at is named by its move's number (`nth`), which the move's speech record has too: its time does not say which of two moves of one millisecond is meant.

No NVDA: the stand-ins of `test_a11_909_silent_tab.py`. An article is a stop NVDA says nothing on, so each move to it is recorded."""
import unittest

from predictor.predictor import Predictor
from test_a11_909_silent_tab import Telling, tree
from test_a11_1054_one_stop_a_tab import move, tab
from test_node_loss import node


def article(t):
    """Two articles, nodes 3 and 4."""
    snap = dict(tree(t, focused=3), doc='one')
    first = dict(snap['nodes'][-1], role='article')
    snap['nodes'][-1:] = [first, node(4, 'article', 'Second', htmlTag='article', backendId=4)]
    snap['nodes'][0]['childrenIx'].append(4)
    return snap


class WhichMove(Telling):
    def heard(self):
        """Two focus moves of one millisecond after one Tab: the marks' numbers, and the numbers the told stops carry."""
        self.run_page(article(1), tab(10), move(11), move(11, uid=4), article(10_000))
        told = [r.get('nth') for r in self.records if r['kind'] == 'speech' and r['cause'] == 'focus']
        marks = [r['nth'] for r in self.records if r['kind'] == 'focus-passed']
        return marks, told

    def test_the_mark_carries_the_number_of_one_of_the_two_told_stops(self):
        marks, told = self.heard()
        self.assertEqual(len(marks), 1)
        self.assertEqual(len(set(told)), 2, told)
        self.assertEqual(marks[0], min(told), 'the passed move is the one heard first')


class AUsersRun(Telling):
    REPORT_FOCUS = False

    def test_a_users_run_records_no_number(self):
        self.predictor.spoken_since = lambda start: ['said']      # the stand-in NVDA says nothing, and a user's run records no silent stop
        self.run_page(dict(tree(1), doc='one'), tab(10), move(11), dict(tree(10_000, focused=3), doc='one'))
        told = [r for r in self.records if r['kind'] == 'speech' and r['cause'] == 'focus']
        self.assertTrue(told, self.records)
        self.assertTrue(all('nth' not in r for r in told), told)


if __name__ == '__main__': unittest.main()
