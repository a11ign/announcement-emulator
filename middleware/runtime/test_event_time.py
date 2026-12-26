"""A11-619: a page event whose time is not a number poisoned the runtime. The listener (page_script.py `LISTENER`) runs in the page, with the page's `Date.now` and `JSON.stringify`, and a page that patches either (a
`Number.prototype.toJSON` that returns a string) sends a `t` that is a string. One such event among the numbers of the others made every sort of the predictor's events raise, for every page the runtime served after it;
the drain was outside any `try`, so the runtime exited 1, with its pending sweeps and without a `sweep-skipped` record for any of them.

The predictor and the drain are tested on the stand-ins of `test_node_loss.py` (no NVDA); the process, and the recorded page, need the emulator's virtualenv and NVDA's source, and are skipped without them."""
import contextlib, gzip, io, json, os, subprocess, sys, unittest, urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp, main
from predictor import clock
from predictor.predictor import Predictor
from test_cdp import reader
from test_main import FIXTURES, HAVE, PYTHON, ask_to_quit, end, started_runtime
from paths import DOWNLOADS      # test_main puts the emulator's `emu` directory on the path
from test_lost_events import Predicting, key, focus, page_tree
from test_node_loss import StandInNvda


def told_by(c, payload, session='s'):
    """What the predictor is given when the page calls `__ae` with `payload`, as the page made it."""
    told = []; c.on_event = told.append; c.target_of = {'s': 't'}; c.url_of = {'t': 'http://x/'}
    c._handle({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'payload': json.dumps(payload)}})
    return told


NOW = 1700000000200      # the receipt, near the page times below


class TheTimeOfAnEventAtTheBoundary(unittest.TestCase):
    """cdp.py: the predictor sees numbers, whatever the page's `JSON.stringify` made of `Date.now()`."""
    def event(self, t, received=1234568):
        c = reader(); c.on_tree = lambda snap: None
        with mock.patch('cdp.time.time', return_value=received / 1000): return told_by(c, {'e': 'keydown', 't': t, 'key': 'a'})[0]

    def test_a_number_is_unchanged(self):
        self.assertEqual((self.event(1700000000123, NOW)['t'], 'clock' in self.event(1700000000123, NOW)), (1700000000123, False))
        self.assertEqual(self.event(1700000000123.5, NOW)['t'], 1700000000123.5)

    def test_a_string_that_reads_as_a_number_becomes_that_number(self):
        for text, number in (('1700000000123', 1700000000123), ('1700000000123.5', 1700000000123.5), (' 42 ', 42)):
            event = self.event(text, number)
            self.assertEqual((event['t'], type(event['t']), 'clock' in event), (number, type(number), False), text)

    def test_a_date_with_its_zone_becomes_its_milliseconds(self):
        """What `JSON.stringify` writes for a `Date.now` that returns a Date (cornell.edu's shim)."""
        for text, ms in (('2026-12-15T14:50:17.867Z', 1797346217867), ('2026-12-15T14:50:17Z', 1797346217000), ('2026-12-15T15:50:17.867+01:00', 1797346217867)):
            event = self.event(text, ms + 50)
            self.assertEqual((event['t'], type(event['t']), 'clock' in event), (ms, int, False), text)

    def test_a_time_far_from_the_receipt_is_a_moved_page_clock_and_is_dated_by_the_runtime(self):
        now = 1797346217867
        for t in (now + 3600000, now - 6 * 365 * 86400000, '2020-01-01T00:00:00Z', str(now + 3600000)):
            event = self.event(t, now)
            self.assertEqual((event['t'], event['clock']), (now, 'runtime'), repr(t))

    def test_the_tolerance_is_in_both_directions_and_a_millisecond_decides_it(self):
        now, tolerance = 1797346217867, cdp.PAGE_CLOCK_TOLERANCE_MS
        for t in (now + tolerance, now - tolerance): self.assertEqual((self.event(t, now)['t'], 'clock' in self.event(t, now)), (t, False))
        for t in (now + tolerance + 1, now - tolerance - 1): self.assertEqual((self.event(t, now)['t'], self.event(t, now)['clock']), (now, 'runtime'))

    def test_an_event_that_a_busy_runtime_received_seconds_late_keeps_the_time_the_page_gave_it(self):
        """A11-761: the Tabs of a burst that reached the runtime 1.2 s and 0.4 s late were dated, the first by the receipt and the second by the page, and the predictor sorted the second ahead of the first."""
        now = 1797346217867
        for lag in (1200, 400, 5000):
            event = self.event(now - lag, now)
            self.assertEqual((event['t'], 'clock' in event), (now - lag, False), lag)

    def test_what_cannot_be_read_is_dated_by_the_runtime_and_says_so(self):
        for t in ({}, [], None, True, 'now', '', 'NaN', 'Infinity', 'inf', '1e999', {'toString': 'x'}, '2026-12-15T14:50:17.867', '2026-12-15', 'Tue Dec 15 2026 14:50:51 GMT+0000'):
            event = self.event(t)
            self.assertEqual((event['t'], event['clock']), (1234568, 'runtime'), repr(t))

    def test_an_event_without_a_time_is_dated_by_the_runtime_too(self):
        c = reader(); c.on_tree = lambda snap: None
        with mock.patch('cdp.time.time', return_value=2.0): event = told_by(c, {'e': 'keydown', 'key': 'a'})[0]
        self.assertEqual((event['t'], event['clock']), (2000, 'runtime'))

    def test_the_rest_of_the_event_is_as_the_page_sent_it(self):
        self.assertEqual({k: v for k, v in self.event({}).items() if k not in ('t', 'clock')}, {'e': 'keydown', 'key': 'a', 'pageUrl': 'http://x/', 'page': 0})


class AnEventOfNoTimeNeverEntersTheList(Predicting):
    """predictor/page_events.py: the second layer, for a recording or any other way in. Before, the event was appended and then the sort raised, and the event stayed in the list for every sort after it."""
    def test_an_event_with_a_string_time_among_numbers_is_dropped_and_the_next_page_still_speaks(self):
        self.hear(key(10), key('20'), key(30))      # raised a TypeError at the second on main
        self.predictor.on_snapshot(page_tree(40))
        stats = self.predictor.finish()
        self.assertEqual(stats['keys'], 2)      # the two with a number
        self.assertEqual(self.lost(), [])

    def test_each_kind_of_time_that_is_no_number_is_dropped(self):
        for t in ('20', {}, [], None, True, float('nan'), float('inf')):
            self.records.clear(); self.predictor.events = []
            self.hear(key(10), key(t), focus(30))
            self.assertEqual([e['t'] for e in self.predictor.events], [10, 30], repr(t))

    def test_it_is_told_once_for_each_kind_of_event_and_address(self):
        self.hear(key(10), key('20'), key({}), key(None), focus('21'), key('22', url='http://y/'))
        told = [r for r in self.records if r['kind'] == 'error']
        self.assertEqual([r['where'] for r in told], ['page-event'] * 3)
        self.assertIn('keydown event of http://x/', told[0]['message']); self.assertIn("'20'", told[0]['message'])
        self.assertIn('focusin event of http://x/', told[1]['message']); self.assertIn('keydown event of http://y/', told[2]['message'])

    def test_a_time_that_is_a_huge_whole_number_is_a_time(self):
        self.assertTrue(clock.is_time(10 ** 400))      # `math.isfinite` raises for it
        self.hear(key(10 ** 400)); self.assertEqual(len(self.predictor.events), 1)

    def test_a_restart_that_fails_still_forgets_the_old_browsers_pages(self):
        self.predictor.on_snapshot(page_tree(1))
        def broken(*a, **k): raise TypeError('broke')
        self.predictor.report_lost = broken
        with self.assertRaises(TypeError): self.predictor.restart()
        self.assertEqual(self.predictor.pages, {})

    def test_the_sorts_after_it_do_not_raise(self):
        self.hear(key(10), key('20'))
        self.predictor.settle_events(1000)
        self.predictor.restart()
        self.assertEqual(self.predictor.finish()['lostEvents'], 1)      # the one with a number, that no tree was read for: told by `restart`, and the other is not one


class TheTimeOfARefusedEventIsThePagesAndNotTheWallClock(Predicting):
    """A11-625: the `error` record of a refused event was dated by the wall clock at replay time, so two replays of one recording differed in its `t` (the `transcripts` check, which compares the full bundle's replay with the lean one's byte for byte)."""
    def refused(self, wall, *steps):
        self.records.clear(); self.predictor = Predictor(self.records.append)
        with mock.patch('predictor.clock.time.time', return_value=wall):
            for step in steps: step()
        return [r for r in self.records if r['kind'] == 'error' and r['where'] == 'page-event']

    def test_it_is_dated_by_the_latest_time_the_page_gave_and_is_the_same_on_two_replays(self):
        steps = (lambda: self.predictor.on_snapshot(page_tree(40)), lambda: self.hear(key(50)), lambda: self.hear(key('x')))
        first, second = self.refused(1000.0, *steps), self.refused(2000.0, *steps)
        self.assertEqual([r['t'] for r in first], [50]); self.assertEqual(first, second)

    def test_it_is_not_made_earlier_by_an_event_or_a_tree_that_came_before_a_later_one(self):
        steps = (lambda: self.hear(key(70)), lambda: self.predictor.on_snapshot(page_tree(40)), lambda: self.hear(key('x')))
        self.assertEqual([r['t'] for r in self.refused(1000.0, *steps)], [70])

    def test_an_event_that_was_refused_does_not_date_the_next_one(self):
        steps = (lambda: self.hear(key(50)), lambda: self.hear(key('99')), lambda: self.hear(key(float('inf'), url='http://y/'), focus({})))      # three refusals, each of its own kind of event and address
        self.assertEqual([r['t'] for r in self.refused(1000.0, *steps)], [50, 50, 50])

    def test_a_tree_alone_dates_it(self):
        steps = (lambda: self.predictor.on_snapshot(page_tree(40)), lambda: self.hear(key('x')))
        self.assertEqual([r['t'] for r in self.refused(1000.0, *steps)], [40])

    def test_the_wall_clock_is_the_time_when_the_page_has_given_none(self):
        self.assertEqual([r['t'] for r in self.refused(1000.0, lambda: self.hear(key('x')))], [1000000])
        self.assertEqual([r['t'] for r in self.refused(2000.0, lambda: self.hear(key('x')))], [2000000])


class ADrainThatFailsStillAnswers(StandInNvda):
    """main.py: `predictor.finish()` was outside any `try`, so an exception in it ended the runtime without the `drained` that the middleware waits for."""
    def setUp(self):
        super().setUp()
        quiet = contextlib.redirect_stderr(io.StringIO()); quiet.__enter__(); self.addCleanup(quiet.__exit__, None, None, None)      # the traceback of what is told goes to stderr
        self.sent = []; self.records = []
        self.predictor = Predictor(self.records.append)

    def broken(self, message='the finish broke'):
        def finish(): raise TypeError(message)
        self.predictor.finish = finish

    def skipped(self): return [(r['trigger'], r['page'], r['reason']) for r in self.records if r['kind'] == 'sweep-skipped']

    def test_it_answers_with_the_totals_so_far_and_says_what_failed(self):
        self.predictor.on_snapshot(page_tree(1)); self.broken()
        stats = main.finished(self.predictor, self.sent.append)
        self.assertEqual((stats['snapshots'], stats['lostEvents']), (1, 0))
        self.assertEqual(self.sent, [{'type': 'record', 'rec': {'kind': 'error', 'where': 'finish', 'message': 'TypeError: the finish broke'}}])

    def test_a_load_that_was_never_swept_is_told_as_skipped_with_the_reason(self):
        self.predictor.on_snapshot(page_tree(1)); self.broken()
        main.finished(self.predictor, self.sent.append)
        self.assertEqual(self.skipped(), [('load', 1, 'the runtime failed before this state was swept: TypeError: the finish broke')])
        self.assertEqual([r['url'] for r in self.records if r['kind'] == 'sweep-skipped'], ['http://x/'])

    def test_a_walk_that_waits_for_the_sweeper_and_one_that_is_with_it_are_told_too(self):
        class Sweeper:
            def send(self, number, snap): return True
        self.predictor.sweeper = Sweeper()
        self.predictor.on_snapshot(page_tree(1, page=1, url='http://x/')); self.predictor.on_snapshot(page_tree(2, page=2, url='http://y/'))
        for page in self.predictor.pages.values(): self.predictor.end_state(page, 'quiet')
        self.assertTrue(self.predictor.run_sweep())      # the first is with the sweeper, the second waits
        self.assertEqual((len(self.predictor.sweeping), len(self.predictor.pending_sweeps)), (1, 1))
        self.broken()
        main.finished(self.predictor, self.sent.append)
        self.assertEqual(sorted(self.skipped()), [('load', 1, 'the runtime failed before this state was swept: TypeError: the finish broke'), ('load', 2, 'the runtime failed before this state was swept: TypeError: the finish broke')])
        self.assertEqual((self.predictor.sweeping, self.predictor.pending_sweeps), ({}, []))

    def test_what_was_not_swept_is_counted_as_failed(self):
        self.predictor.on_snapshot(page_tree(1)); self.broken()
        self.assertEqual(main.finished(self.predictor, self.sent.append)['failedSweeps'], 1)

    def test_a_run_without_sweeps_has_none_to_tell(self):
        self.predictor = Predictor(self.records.append, sweeps=False)
        self.predictor.on_snapshot(page_tree(1)); self.broken()
        stats = main.finished(self.predictor, self.sent.append)
        self.assertEqual((self.skipped(), stats['failedSweeps']), ([], 0))

    def test_a_state_whose_tree_has_a_walk_is_told_by_the_walk_and_not_twice(self):
        self.predictor.on_snapshot(page_tree(1))
        page = next(iter(self.predictor.pages.values()))
        self.predictor.schedule_sweep(page, page.state['snap'], 1, 'dialog')      # a walk of the very tree the load is of
        self.broken()
        main.finished(self.predictor, self.sent.append)
        self.assertEqual([trigger for trigger, *_ in self.skipped()], ['dialog'])

    def test_a_finish_that_works_is_as_it_was(self):
        self.predictor.on_snapshot(page_tree(1))
        stats = main.finished(self.predictor, self.sent.append)
        self.assertEqual(self.sent, [])
        self.assertEqual(sorted(r['kind'] for r in self.records if r['kind'].startswith('sweep')), ['sweep'])      # swept, as it is without a failure


class AnIdleMomentThatFailsDoesNotEndTheRun(unittest.TestCase):
    def setUp(self):
        quiet = contextlib.redirect_stderr(io.StringIO()); quiet.__enter__(); self.addCleanup(quiet.__exit__, None, None, None)

    def test_the_failure_is_told_once_in_a_row_and_the_run_goes_on(self):
        sent = []; told = {}
        def fail(): raise TypeError("'<' not supported between instances of 'str' and 'int'")
        for _ in range(3): main.guarded(sent.append, 'idle', fail, told)
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]['rec'], {'kind': 'error', 'where': 'idle', 'message': "TypeError: '<' not supported between instances of 'str' and 'int'"})
        main.guarded(sent.append, 'idle', lambda: None, told)      # a call that works does not ask to be told

    def test_the_same_failure_after_a_success_is_told_again(self):
        sent = []; told = {}
        def fail(): raise ValueError('a')
        main.guarded(sent.append, 'idle', fail, told); main.guarded(sent.append, 'idle', lambda: None, told); main.guarded(sent.append, 'idle', fail, told)
        self.assertEqual(len(sent), 2)

    def test_a_different_failure_is_told(self):
        sent = []; told = {}
        def fail_with(message):
            def fail(): raise ValueError(message)
            return fail
        for message in ('a', 'b', 'a'): main.guarded(sent.append, 'idle', fail_with(message), told)
        self.assertEqual([m['rec']['message'] for m in sent], ['ValueError: a', 'ValueError: b', 'ValueError: a'])


def through_the_runtime(rows):
    """`main.py` as the middleware starts it, told over its collector what `rows` hold, and asked to drain: what it wrote up to its answer (None for no answer, the process having ended), and how it ended."""
    child, port = started_runtime()
    try:
        for row in rows:
            urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/{row["k"]}', data=json.dumps(row['body']).encode(), method='POST'), timeout=10).read()
        child.stdin.write(json.dumps({'cmd': 'drain', 'id': 1}) + '\n'); child.stdin.flush()
        messages = []
        for line in child.stdout:
            messages.append(json.loads(line))
            if messages[-1]['type'] == 'drained': break
        else: messages.append(None)      # the process ended without answering
        returncode = None
        try: ask_to_quit(child); returncode = child.wait(10)
        except (OSError, ValueError, subprocess.TimeoutExpired): pass
        return messages, returncode
    finally: end(child)


REPLAY_WITH_A_CLOCK = (
    "import json, sys, time\n"
    "sys.path.insert(0, sys.argv[1]); real = time.time; offset = float(sys.argv[3]); time.time = lambda: real() + offset\n"      # a wall clock that is another one on each replay, and still goes forward
    "import replay\n"
    "print(json.dumps(replay.replay(sys.argv[2])[0]))\n")


def replayed_with_clock(path, offset):
    """The records of `replay.replay(path)` in a process whose wall clock is `offset` seconds ahead of the machine's (NVDA loads only in the emulator's virtualenv)."""
    out = subprocess.run([str(PYTHON), '-I', '-c', REPLAY_WITH_A_CLOCK, HERE, str(path), str(offset)], capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)}, timeout=300)
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout)


def received_when_told(body):
    """The page in the fixture ran on the real clock: it was received when its own time says (0 where that cannot be read)."""
    t = body.get('t')
    return (cdp.read_time(t) if isinstance(t, str) else t) or 0


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ThePageThatGivesDateNowADate(unittest.TestCase):
    """`fixtures/event-time/patched-date-now.html` (a made-up page: its script makes `Date.now` return a Date, as cornell.edu's does) as the runtime was told of it, with the DevTools port, Chromium 160.0.8195.19 and
    the runtime of the commit before the fix: nine Tab stops, each a `keydown` and a `focusin` whose `t` is `"2026-12-15T14:51:19.310Z"` and not a number. On that runtime the first of them was kept, the second raised in the sort
    of the list, and so did the next: every tree after it failed (`error` records of `snapshot`), and the process ended with `TypeError` in `settle_events` (exit 1), before the drain was answered."""
    @classmethod
    def setUpClass(cls):
        with gzip.open(FIXTURES / 'event-time' / 'patched-date-now.jsonl.gz', 'rt') as f: cls.rows = [json.loads(line) for line in f]
        cls.raw = through_the_runtime(cls.rows)      # as it is recorded: what a recording, or any way in that is not cdp.py, gives the predictor
        cls.stamped = through_the_runtime([dict(row, body=cdp.stamp_time(row['body'], received_when_told(row['body']))) if row['k'] == 'page' else row for row in cls.rows])      # as cdp.py gives it

    @staticmethod
    def records(run): return [m['rec'] for m in run[0] if m and m['type'] == 'record']

    def test_the_page_tells_its_times_as_dates_and_so_does_the_recording(self):
        times = [row['body']['t'] for row in self.rows if row['k'] == 'page' and row['body']['e'] in ('keydown', 'focusin')]
        self.assertEqual((len(times), {type(t) for t in times}), (18, {str}))

    def test_the_runtime_answers_the_drain_and_ends_when_asked_to(self):
        for run in (self.raw, self.stamped):
            self.assertIsNotNone(run[0][-1]); self.assertEqual((run[0][-1]['type'], run[1]), ('drained', 0))

    def test_no_tree_fails_to_be_read_and_every_stop_is_spoken(self):
        for run in (self.raw, self.stamped):
            records = self.records(run)
            self.assertEqual([r for r in records if r['kind'] == 'error' and r['where'] == 'snapshot'], [])
            self.assertEqual(sum(1 for r in records if r['kind'] == 'speech' and r['cause'] == 'focus'), 9 if run is self.raw else 8)      # the events cdp.py gives are told as NVDA's: its first Tab goes on from its caret, so the page's ninth stop is not one of the nine Tabs' (A11-797)
            self.assertEqual(sum(1 for r in records if r['kind'] == 'speech' and r['cause'] == 'load'), 1)

    def test_the_load_has_its_sweep_or_says_why_it_has_none(self):
        for run in (self.raw, self.stamped):
            self.assertEqual([r['trigger'] for r in self.records(run) if r['kind'] in ('sweep', 'sweep-skipped')], ['load'])

    def test_the_events_the_predictor_is_given_as_they_were_recorded_are_dropped_and_told(self):
        told = [r for r in self.records(self.raw) if r['kind'] == 'error']
        self.assertEqual([(r['where'], r['message'].split(' was dropped')[0]) for r in told], [('page-event', 'a keydown event of http://example.test/event-time'), ('page-event', 'a focusin event of http://example.test/event-time')])

    def test_the_events_that_cdp_gives_it_are_all_told(self):
        self.assertEqual([r for r in self.records(self.stamped) if r['kind'] in ('error', 'lost')], [])
        self.assertEqual(sum(1 for r in self.records(self.stamped) if r['kind'] == 'speech' and r['cause'] == 'focus'), 8)      # nine Tabs, and the first of them goes on from NVDA's caret and not from the page's focus: the first stop is not told, the second is told one Tab early (A11-797)

    def test_the_refusals_are_dated_by_a_tree_of_the_recording_and_two_replays_agree(self):
        """A11-625: `replay.py` gives the events as recorded, so the predictor refuses both. Each record was dated by the wall clock at replay time, and the `transcripts` check saw two replays differ in `t`."""
        path = FIXTURES / 'event-time' / 'patched-date-now.jsonl.gz'
        first, second = replayed_with_clock(path, 3600), replayed_with_clock(path, 86400)      # clocks an hour and a day ahead of the machine's
        told = [r for r in first if r['kind'] == 'error']
        self.assertEqual(len(told), 2)
        self.assertEqual(told, [r for r in second if r['kind'] == 'error'])
        timed = ('ms', 'speechMs', 'sweepMs')      # what `compare_bundles.py` leaves out: how long NVDA took
        self.assertEqual(*[[{k: v for k, v in r.items() if k not in timed} for r in run] for run in (first, second)])
        trees = {row['body']['t'] for row in self.rows if row['k'] == 'snap'}
        self.assertTrue(all(r['t'] in trees for r in told), [r['t'] for r in told])      # a time of the page's clock: not either of the replays'


if __name__ == '__main__': unittest.main()
