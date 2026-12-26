"""A11-935: a page that turns is reported as it rests. 18153's slider shows four slides in turn and stops on the second: the late sweeps of its `load` were used up by the second, third and fourth (`late_tree`), so the report
ended on the fourth, though the fleet's NVDA read the second, some 45 s after the load. When the test's first key comes, the tree before it is swept too. The trees are the tests' own."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import modals
from predictor.predictor import Predictor
from test_empty_load_sweep import root, snapshot
from test_node_loss import StandInNvda, node

QUIET = 2e12      # a clock past every tree's quiet


def slide(t, n, **over):
    """The page while it shows slide `n`: the slide's heading, and links that are on every one."""
    return dict(snapshot([root([1, 2, 3, 4]), node(1, 'heading', f'Slide {n}'), node(2, 'link', 'More'), node(3, 'link', 'Home'), node(4, 'link', 'Help')], t), **over)


def key(t, n): return slide(t, n, why=['keydown'])


def modal(t):
    """A modal notice that opened over the page: the dialog is all the tree has."""
    return snapshot([root([1]), node(1, 'dialog', 'Cookies', childrenIx=[2, 3]), node(2, 'link', 'Accept'), node(3, 'link', 'Refuse')], t)


class ATurningPage(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)
        self.t = 0

    def show(self, *slides, quiet=True):
        for n in slides:
            self.t += 1000
            self.predictor.on_snapshot(slide(self.t, n))
            if quiet: self.predictor.settle_states(QUIET)

    def first_key(self, n):
        self.predictor.on_snapshot(key(self.t + 1000, n))
        self.predictor.finish()
        return [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def reported(self, records): return [r['lists']['headings'][0] for r in records]

    def test_a_page_that_rests_on_its_second_slide_after_a_round_ends_its_report_on_it(self):
        self.show(1, 2, 3, 4, 1, 2)
        records = self.first_key(2)
        self.assertEqual(self.reported(records), ['Slide 1', 'Slide 2', 'Slide 3', 'Slide 4', 'Slide 2'])
        self.assertEqual([bool(r.get('late')) for r in records], [False, True, True, True, True])
        self.assertEqual({r['t'] for r in records}, {records[0]['t']})      # the same load (measure.chosen_sweep)

    def test_it_does_so_when_the_key_is_told_before_the_tree_read_for_it(self):
        self.show(1, 2, 3, 4, 1, 2)
        self.predictor.on_page_event({'e': 'keydown', 't': self.t + 500, 'page': 1, 'url': 'http://x/', 'pageUrl': 'http://x/', 'key': 'Tab', 'code': 'Tab', 'ctrl': False, 'alt': False, 'meta': False, 'shift': False})
        self.assertEqual(self.reported(self.first_key(2))[-1], 'Slide 2')

    def test_the_slide_it_rests_on_is_not_walked_again(self):
        self.show(1, 2, 3, 4, 1, 2)
        self.first_key(2)
        self.assertEqual(len(self.walks), 4)

    def test_a_tree_still_waiting_for_its_quiet_at_the_key_is_the_one_reported(self):
        self.show(1, 2)
        self.show(1, quiet=False)
        self.assertEqual(self.reported(self.first_key(1))[-1], 'Slide 1')

    def test_a_page_at_rest_gets_no_further_sweep(self):
        self.show(1, 2)
        self.assertEqual(self.reported(self.first_key(2)), ['Slide 1', 'Slide 2'])

    def test_a_late_state_still_open_as_a_late_notice_takes_the_page_is_still_reported(self):
        self.show(1)
        self.show(2, quiet=False)
        self.predictor.on_snapshot(modal(1000 + modals.NOTICE_BEFORE_THE_READ_MS + 1))
        self.assertEqual(self.reported(self.first_key(2))[-1], 'Slide 2')

    def test_a_walk_already_made_is_not_told_as_lost_when_the_run_is_abandoned(self):
        self.show(1, 2, 1)
        self.predictor.run_sweep(); self.predictor.run_sweep(); self.predictor.run_sweep()
        self.predictor.on_snapshot(key(self.t + 1000, 1))
        self.predictor.abandon(RuntimeError('boom'))
        self.assertEqual([r for r in self.records if r['kind'] == 'sweep-skipped'], [])

    def test_a_notice_that_opened_after_the_fleet_reads_is_still_left_out(self):
        self.show(1)
        self.predictor.on_snapshot(modal(1000 + modals.NOTICE_BEFORE_THE_READ_MS + 1))
        self.assertEqual(self.reported(self.first_key(1)), ['Slide 1'])


if __name__ == '__main__': unittest.main()
