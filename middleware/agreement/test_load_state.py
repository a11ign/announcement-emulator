"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_load_state.py   (from the repository root)

load_state.py on records made up for the purpose (A11-967)."""
import contextlib, io, os, sys, unittest, unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import load_state as ls
import make_freeze
import round2_records

NO_EVENT = 'CDP: no Page.loadEventFired within 30000ms'


def record(*marks): return {'status': 200, 'capture': {'diagnostics': list(marks), 'structure': {'links': ['link, secretword']}}}


def mark(event, error=None): return {'event': event, **({'error': error} if error else {})}


class States(unittest.TestCase):
    def test_a_logged_timeout_is_a_load_that_did_not_end_whatever_else_is_logged(self):
        self.assertEqual(ls.load_state(record(mark('pageLoadTimedOut', NO_EVENT))), ls.DID_NOT_END)
        self.assertEqual(ls.load_state(record(mark('pageLoadTimedOut', NO_EVENT), mark('pageLoaded'))), ls.DID_NOT_END)

    def test_a_reload_that_waited_in_vain_is_one_too(self):
        for event in ('walkStartReload', 'pressStartReload'):
            self.assertEqual(ls.load_state(record(mark('pageLoaded'), mark(event, NO_EVENT))), ls.DID_NOT_END, event)

    def test_each_of_the_workers_reload_marks_alone_says_the_load_did_not_end(self):
        """A11-1236: the seven of screenreader-worker's `RELOAD_MARKS`; `keyboardReturn` holds its reload's record as `reload`."""
        for event in ('walkStartReload', 'revealStartReload', 'contextStartReload', 'pressStartReload', 'sweepStartReload', 'afterPressReload'):
            self.assertEqual(ls.load_state(record(mark('pageLoaded'), mark(event, NO_EVENT))), ls.DID_NOT_END, event)
        returned = {'event': 'keyboardReturn', 'by': 'reload', 'reload': {'reloaded': False, 'error': NO_EVENT}}
        self.assertEqual(ls.load_state(record(mark('pageLoaded'), returned)), ls.DID_NOT_END)
        for reload in ({'reloaded': True}, None): self.assertEqual(ls.load_state(record(mark('pageLoaded'), {**returned, 'reload': reload})), ls.ENDED, reload)

    def test_a_reload_that_failed_for_another_reason_is_not(self):
        self.assertEqual(ls.load_state(record(mark('pageLoaded'), mark('walkStartReload', 'the page landed on another URL'), mark('pressStartReload'))), ls.ENDED)

    def test_a_marked_load_ended_in_a_launched_window_and_a_reused_one(self):
        for event in ('pageLoaded', 'browserReused'): self.assertEqual(ls.load_state(record(mark(event))), ls.ENDED, event)

    def test_neither_is_not_known_and_so_is_no_record(self):
        for silent in (record(mark('documentReady')), record(), {'status': 0}, None): self.assertEqual(ls.load_state(silent), ls.NOT_KNOWN)


class Frozen(unittest.TestCase):
    def test_a_freeze_names_the_modules_that_decide_and_guard_a_capture(self):
        for module in ('load_state', 'host_network'): self.assertIn(f'middleware/agreement/{module}.py', make_freeze.OBJECTS)


class Listing(unittest.TestCase):
    def test_list_prints_each_round_s_counts_and_names_and_no_words_of_a_page(self):
        records = {'b.f1.json': record(mark('pageLoadTimedOut', NO_EVENT)), 'a.f1.json': record(mark('pageLoaded')), 'a.f2.json': record()}
        packed = {name: ls.json.dumps(value).encode() for name, value in records.items()}
        printed = io.StringIO()
        with unittest.mock.patch.object(round2_records, 'records_in', lambda round_dir: packed), contextlib.redirect_stdout(printed): ls.main(['list', 'r1', 'r2'])
        self.assertEqual(printed.getvalue().splitlines(), [line for name in ('r1', 'r2') for line in (f'{name}: 3 records: did not end 1, ended 1, not known 1', '  b.f1.json')])


if __name__ == '__main__': unittest.main()
