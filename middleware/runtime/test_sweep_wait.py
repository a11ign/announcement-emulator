"""A11-688: a drain does not wait for ever for a sweep result. A sweeper that gives none within SWEEP_WAIT is ended and the walks still out are told as `sweep-skipped`; a walk whose tree could not be sent is told at once."""
import sys, threading, time, unittest
from unittest import mock

import main, predict, replay, sweeper
from test_sweeper import WithASweeper, stand_in
from test_node_loss import tree

LIMIT = 0.4      # SWEEP_WAIT in these tests


def one_failing_send(real):
    """`Sweeper.send` that raises for its first call and is the real one after it."""
    errors = [TypeError('Object of type set is not JSON serializable')]
    def send(self, ident, snap):
        if errors: raise errors.pop()
        return real(self, ident, snap)
    return send


class WithALimit(WithASweeper):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(sweeper, 'SWEEP_WAIT', LIMIT); patch.start(); self.addCleanup(patch.stop)

    def not_made(self): return self.of_kind('sweep-skipped')


class ASweeperThatNeverAnswers(WithALimit):
    def test_the_drain_ends_and_the_walks_out_are_told_as_not_made(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states()
        started = time.monotonic(); stats = self.finish(limit=10)
        self.assertGreaterEqual(time.monotonic() - started, LIMIT)
        self.assertEqual(sorted(r['reason'] for r in self.not_made()), ['the sweeper gave no result within 0.4 s'] * 2)
        self.assertEqual(stats['failedSweeps'], 2); self.assertEqual(self.of_kind('sweep'), [])

    def test_it_is_said_once_and_the_process_is_ended(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states(); self.finish()
        errors = [r for r in self.of_kind('error') if r['where'] == 'sweeper']
        self.assertEqual([e['message'] for e in errors], ['no sweep result came within 0.4 s: the sweeper is ended, and the sweeps that waited for it are not made'])
        self.assertIsNotNone(self.sweeper.child.poll())

    def test_the_sweeper_is_lost_and_the_drain_goes_on_to_the_flags(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states(); self.finish()
        self.assertTrue(self.predictor.sweeper_lost)
        with mock.patch.object(predict.flags, 'derive_flags', return_value=[]) as derive: self.predictor.finish()
        derive.assert_called_once()

    def test_a_late_answer_for_a_walk_given_up_on_is_ignored(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states(); self.finish()
        self.predictor.on_swept({'id': 1, 'found': {'lists': {}, 'counts': {}, 'census': {}, 'keys': 0, 'errors': [], 'stops': {}, 'walks': {}, 'notDelivered': 0, 'ms': 9}})
        self.assertEqual(self.of_kind('sweep'), [])


class ASweepThatIsSlowButInTime(WithALimit):
    def test_it_is_waited_for_and_recorded(self):
        self.predictor_with(stand_in(seconds=0.2)); self.two_states(); stats = self.finish()
        self.assertEqual(len(self.of_kind('sweep')), 2); self.assertEqual(self.not_made(), []); self.assertEqual(stats['failedSweeps'], 0)

    def test_the_limit_is_counted_from_the_sweep_sent_and_not_from_the_wait(self):
        self.predictor_with(stand_in(seconds=0)); self.two_states(); self.predictor.run_sweep()
        self.assertEqual(len(self.sweeper.sent), 1)
        deadline = time.time() + 5
        while self.sweeper.sent and time.time() < deadline: time.sleep(0.01)
        self.assertEqual(self.sweeper.sent, {})


class ATreeThatCannotBeSent(WithALimit):
    def test_the_walk_is_told_as_not_made_and_the_error_goes_to_the_caller(self):
        self.predictor_with(stand_in()); self.two_states()
        with mock.patch.object(sweeper.Sweeper, 'send', one_failing_send(sweeper.Sweeper.send)):
            with self.assertRaises(TypeError): self.predictor.run_sweep()
            self.assertEqual(self.predictor.sweeping, {})
            self.assertEqual([r['reason'] for r in self.not_made()], ['the tree could not be sent to the sweeper: TypeError: Object of type set is not JSON serializable'])
            self.assertEqual(self.predictor.stats['failedSweeps'], 1)
            self.finish()      # the walk of the second state goes to the healthy sweeper
        self.assertEqual(len(self.of_kind('sweep')), 1)

    def test_through_the_feed_it_is_an_error_record_and_the_drain_ends(self):
        self.predictor_with(stand_in()); self.two_states()
        feed = main.Feed(self.predictor, lambda message: self.records.append(message['rec']))
        with mock.patch.object(sweeper.Sweeper, 'send', one_failing_send(sweeper.Sweeper.send)):
            feed.tick(lambda: False); feed.tick(lambda: False)
            stats = []
            t = threading.Thread(target=lambda: stats.append(feed.drained()), daemon=True); t.start(); t.join(10)
        self.assertFalse(t.is_alive(), 'drained() did not return')
        self.assertIn('idle', [r['where'] for r in self.of_kind('error')])


class ASendThatFailsLeavesNothingToWaitFor(unittest.TestCase):
    def test_a_write_that_raises_is_not_waited_for(self):
        made = sweeper.Sweeper(command=[sys.executable, '-c', 'import sys\nfor _ in sys.stdin: pass'])
        try:
            with self.assertRaises(TypeError): made.send(1, {'nodes': {1, 2}})
            self.assertEqual(made.sent, {})
        finally: made.child.kill(); made.close(); made.child.stdout.close()


class AReplayedSweeper(unittest.TestCase):
    def test_a_wait_with_nothing_coming_ends_after_the_limit(self):
        with mock.patch.object(sweeper, 'SWEEP_WAIT', 0.2):
            recorded = replay.RecordedSweeper(command=[sys.executable, '-c', 'import sys, time\nfor _ in sys.stdin: time.sleep(60)'])
            try:
                recorded.send(1, {'nodes': []})
                started = time.monotonic(); self.assertIsNone(recorded.next_result(True)); self.assertGreaterEqual(time.monotonic() - started, 0.2)
            finally: recorded.child.kill(); recorded.close(); recorded.child.stdout.close()


if __name__ == '__main__': unittest.main()
