"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

buffer_state.py on records made up for the purpose (A11-992)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import buffer_state as bs

FRESH = {'event': 'browseBufferFresh'}
SWEEP = {'event': 'sweep'}


def refreshed(**values): return {'event': 'browseBufferRefreshed', 'refreshed': True, 'documentReplaced': False, **values}


UNSAID = {'event': 'browseBufferRefreshed', 'refreshed': True}


def state(*marks, protocol=54): return bs.buffer_state({'capture': {'diagnostics': list(marks), 'environment': {'captureProtocol': protocol}}})


class BufferState(unittest.TestCase):
    def test_a_confirmed_rebuild_before_the_first_sweep(self):
        self.assertEqual(state(refreshed(), SWEEP), bs.REBUILT)

    def test_anything_else_the_worker_says_of_the_buffer_is_no_rebuild(self):
        for mark in (FRESH, refreshed(refreshed=False), refreshed(documentReplaced=True), refreshed(documentReplaced=None), {'event': 'browseBufferRefreshSkipped', 'refreshed': False}, {'event': 'browseBufferRefreshFailed'}):
            self.assertEqual(state(mark, SWEEP), bs.NOT_REBUILT, mark)

    def test_a_mark_that_does_not_say_whether_the_document_was_replaced(self):
        self.assertEqual(state(UNSAID, SWEEP, protocol=53), bs.REBUILT)      # that worker has no such field
        for protocol in (54, None):
            self.assertEqual(state(UNSAID, SWEEP, protocol=protocol), bs.NOT_REBUILT, protocol)

    def test_the_last_mark_before_the_sweep_counts(self):
        self.assertEqual(state(refreshed(), FRESH, SWEEP), bs.NOT_REBUILT)
        self.assertEqual(state(FRESH, refreshed(), SWEEP), bs.REBUILT)

    def test_a_rebuild_after_the_first_sweep_does_not_count(self):
        self.assertEqual(state(FRESH, SWEEP, refreshed(), SWEEP), bs.NOT_REBUILT)

    def test_nothing_said(self):
        self.assertEqual(state(SWEEP), bs.NOT_SAID)
        self.assertEqual(state(refreshed()), bs.NOT_SAID)
        self.assertEqual(bs.buffer_state(None), bs.NOT_SAID)

    def test_list_counts_and_names(self):
        records = {'a.json': {'capture': {'diagnostics': [refreshed(), SWEEP]}}, 'b.json': {'capture': {'diagnostics': [FRESH, SWEEP]}}}
        self.assertEqual(bs.lines_of('r', records), ['r: 2 records: rebuilt 1, not rebuilt 1, not said 0', '  not rebuilt: b.json'])


if __name__ == '__main__': unittest.main()
