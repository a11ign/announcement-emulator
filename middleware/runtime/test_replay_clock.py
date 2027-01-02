"""A11-646: a recording that keeps what drives the predictor between two events (`main.Recording`), and a replay of it that is the run again (`replay.py`).

The first classes need nothing but Python. The last needs the emulator's virtualenv and NVDA's source ($EMU_DOWNLOADS, `setup.sh` or the bundle), and is skipped without them: it replays two recordings that
`main.py` made, and finds in each the records the run sent. fixtures/replay-clock/README.md says how they were made, and `python3 test_replay_clock.py --make` makes them again."""
import gzip, json, os, pathlib, subprocess, sys, tempfile, types, unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import main, replay
from predictor import clock
from predictor.page_events import PageEvents
from predictor.page_states import PageStates
from predictor.predictor import Predictor
from predictor.sweeps import Sweeps
from test_replay import HAVE, PYTHON, DOWNLOADS, replay_file

FIXTURES = HERE / 'fixtures' / 'replay-clock'
def kept(name): return 'v2-' + name.removeprefix('devtools-')      # not named `devtools-*`: test_main replays each of those against a golden of its own


MADE_FROM = ('devtools-tab-order', 'devtools-basket-live')      # the recordings of before, of sample-suite pages: what the browser's side told, which `main.py` is told again through its collector
SETTLED_FOR = 8.0      # seconds the made recordings wait before the drain: more than STATE_QUIET and the time a sweep takes, so that the state of the page is swept, and the result taken, in idle moments of the run and not at its end


class FakePredictor:
    """What `main.Feed` calls, written down."""
    def __init__(self): self.calls = []; self.sweeping = {}
    def on_snapshot(self, snap, arrived=None): self.calls.append(('snapshot', snap['seq']))
    def on_page_event(self, event, arrived=None): self.calls.append(('page', event['e']))
    def restart(self): self.calls.append(('restart',))
    def settle_events(self, now): self.calls.append(('settle_events', now))
    def settle_states(self, now, reading=False): self.calls.append(('settle_states', now))
    def awaiting_tree(self, now): return False
    def run_sweep(self): self.calls.append(('run_sweep',))
    def collect_sweeps(self, wait=False): self.calls.append(('collect_sweeps',)); self.sweeping.pop(1, None)
    def finish(self): self.calls.append(('finish',)); return {'snapshots': 2}


def snap(seq): return {'kind': 'snap', 'seq': seq}


class Feed(unittest.TestCase):
    """The loop's own calls, which a replay makes again."""
    def feed(self, times):
        predictor, sent, clock = FakePredictor(), [], iter(times)
        return main.Feed(predictor, sent.append, lambda: next(clock)), predictor, sent

    def test_a_tick_reads_what_is_ready_then_asks_if_the_browser_is_busy_then_gives_the_idle_moment_the_time_it_has_then(self):
        feed, predictor, _ = self.feed([10.0, 10.2])
        asked = []
        feed.take('snap', snap(1), 5.0)      # waits for the tick
        feed.tick(lambda: asked.append(list(predictor.calls)) or False)
        self.assertEqual(asked, [[('snapshot', 1)]])      # in this order: a tree is in the inbox before the browser's side stops being busy
        self.assertIn(('settle_events', 10.2), predictor.calls)

    def test_a_snapshot_is_given_to_the_predictor_in_the_order_it_was_read(self):
        feed, predictor, _ = self.feed([1.0, 2.0, 3.0])
        feed.arrive('snap', snap(1), 0.0); feed.arrive('snap', snap(2), 0.0)
        self.assertEqual([c for c in predictor.calls if c[0] == 'snapshot'], [('snapshot', 1), ('snapshot', 2)])

    def test_while_a_drain_waits_a_snapshot_is_held_and_given_at_its_end(self):
        feed, predictor, _ = self.feed([1.0, 2.0])
        feed.take('snap', snap(1), 0.0)
        self.assertEqual(predictor.calls, [])
        self.assertEqual(feed.drained(), {'snapshots': 2, 'lostSnapshots': 0}); self.assertEqual(predictor.calls, [('snapshot', 1), ('finish',)])

    def test_the_browser_being_reached_again_ends_what_was_told_and_restarts_the_predictor(self):
        feed, predictor, sent = self.feed([1.0, 2.0])
        feed.arrive('snap', snap(1), 0.0); feed.arrive('ready', {'t': 7}, 0.0)
        self.assertIn(('restart',), predictor.calls); self.assertEqual(sent[-1]['rec'], {'kind': 'start', 'what': 'tree-source', 't': 7})

    def test_how_many_results_a_collect_took_is_what_a_replay_is_told_to_take(self):
        feed, predictor, _ = self.feed([])
        predictor.sweeping[1] = 'a walk'
        feed.arrive('swept', {}, 0.0); self.assertEqual(feed.taken, 1)
        feed.arrive('swept', {}, 0.0); self.assertEqual(feed.taken, 0)

    def test_what_the_browsers_side_reports_is_sent_as_the_runtime_sends_it(self):
        feed, _, sent = self.feed([])
        feed.arrive('error', {'where': 'x'}, 0.0); feed.arrive('facts', {'a': 1}, 0.0); feed.arrive('attached', {'target': 't', 'browser': '160'}, 1.5)
        self.assertEqual([m['rec']['kind'] for m in sent], ['error', 'page-facts', 'start'])


class Recording(unittest.TestCase):
    def recording(self, d, **meta): return main.Recording(os.path.join(d, 'r.jsonl'), **meta)

    def rows(self, d):
        with open(os.path.join(d, 'r.jsonl')) as f: return [json.loads(line) for line in f]

    def test_the_first_row_says_how_it_was_made(self):
        with tempfile.TemporaryDirectory() as d:
            self.recording(d, sweeps=True, commit='abc').close()
            self.assertEqual(self.rows(d), [{'k': 'meta', 'v': 2, 'sweeps': True, 'commit': 'abc'}])

    def test_a_row_has_what_the_runtime_read_from_the_clock_while_it_did_it_and_what_it_was_answered(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.recording(d)
            r.step('tick', arrived=1.0); r.clock(); r.predict_clock(); r.answered(busy=False); r.clock()
            r.step('swept', arrived=2.0); r.answered(taken=1)
            r.step('drained', id=3); r.close()
            rows = self.rows(d)[1:]
        self.assertEqual([(row['k'], len(row.get('clock', [])), len(row.get('predict', [])), row.get('busy'), row.get('taken')) for row in rows], [('tick', 2, 1, False, None), ('swept', 0, 0, None, 1), ('drained', 0, 0, None, None)])

    def test_the_body_is_written_as_it_came_whatever_is_done_to_it_after(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.recording(d); body = {'seq': 1, 'nodes': [{'ix': 0}]}
            r.step('snap', arrived=1.0, body=body); body['_pos'] = {0: body}; body['nodes'].append({'ix': 1}); r.close()
            self.assertEqual(self.rows(d)[1]['body'], {'seq': 1, 'nodes': [{'ix': 0}]})

    def test_a_row_is_written_when_the_next_begins_and_the_last_when_it_is_closed_or_flushed(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.recording(d); r.step('tick', arrived=1.0)
            self.assertEqual(len(self.rows(d)), 1)
            r.step('tick', arrived=2.0); self.assertEqual(len(self.rows(d)), 2)
            r.flush(); self.assertEqual(len(self.rows(d)), 3); r.close()

    def test_the_predictors_time_is_the_real_clock_read_through_the_recording(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.recording(d); shim = main.RecordedTime(r)
            r.step('snap', arrived=1.0, body={}); stamped = shim.time(); r.close()
            self.assertEqual(self.rows(d)[1]['predict'], [stamped])
            self.assertTrue(callable(shim.perf_counter))
        dated = []      # every part of the predictor that dates something reads `clock.time`, which a run that is recorded or replayed replaces (A11-1001)
        run = types.SimpleNamespace(arrived=None, page_time=None, refused_events=set(), emit=lambda record: dated.append(record['t']))
        def fails(): raise ValueError('x')
        with mock.patch.object(clock, 'time', types.SimpleNamespace(time=lambda: 42.0)):
            self.assertEqual(PageStates.seen_now(run), 42.0)
            PageEvents.refuse_event(run, {'e': 'keydown'}); Sweeps.sweeper_failed(run, 'gone'); Predictor.guarded(run, fails)
        self.assertEqual(dated, [42000, 42000, 42000])

    def test_a_name_that_ends_in_gz_is_packed_and_any_other_is_written_plain(self):
        with tempfile.TemporaryDirectory() as d:
            for name, start in (('r.jsonl.gz', b'\x1f\x8b'), ('r.jsonl', b'{"')):
                r = main.Recording(os.path.join(d, name)); r.close(); r.join(30)
                with open(os.path.join(d, name), 'rb') as f: self.assertEqual(f.read(2), start)

    def test_the_file_is_marked_after_the_row_of_a_closed_page_and_after_the_drain_s_and_no_other(self):
        with tempfile.TemporaryDirectory() as d:
            r = main.Recording(os.path.join(d, 'r.jsonl.gz')); told = []
            with mock.patch.object(r.file, 'write', lambda text: told.append(json.loads(text)['k'])), mock.patch.object(r.file, 'mark', lambda: told.append('mark')):
                r.step('page', arrived=1.0, body={'e': 'keydown'}); r.step('page', arrived=2.0, body={'e': 'closed'}); r.step('tick', arrived=3.0); r.step('drained', id=1); r.flush()
            r.close(); r.join(30)
        self.assertEqual(told, ['page', 'page', 'mark', 'tick', 'drained', 'mark'])

    def test_with_no_recording_asked_for_there_is_none(self):
        saved = os.environ.pop('AE_RECORD', None)
        try: self.assertIsNone(main.open_recording(type('Args', (), {'no_sweeps': False, 'report_focus': False})()))
        finally:
            if saved is not None: os.environ['AE_RECORD'] = saved

    def test_the_header_of_the_run_s_maker_is_kept_and_one_that_cannot_be_read_does_not_lose_the_recording(self):
        args = type('Args', (), {'no_sweeps': True, 'report_focus': True})()
        with tempfile.TemporaryDirectory() as d:
            for header, kept in (('{"commit":"abc","capture":"c"}', {'commit': 'abc', 'capture': 'c'}), ('{not json', {})):
                os.environ['AE_RECORD'] = os.path.join(d, 'r-%p.jsonl'); os.environ['AE_RECORD_META'] = header
                try: main.open_recording(args).close()
                finally: os.environ.pop('AE_RECORD'); os.environ.pop('AE_RECORD_META')
                with open(os.path.join(d, f'r-{os.getpid()}.jsonl')) as f: first = json.loads(f.readline())
                os.remove(os.path.join(d, f'r-{os.getpid()}.jsonl'))
                self.assertEqual(first, {'k': 'meta', 'v': 2, **kept, 'sweeps': False, 'reportFocus': True})


class ReplayClock(unittest.TestCase):
    def test_each_call_is_given_the_time_the_run_read_in_it_in_order(self):
        clock = replay.ReplayClock(); clock.give([5.0, 6.5])
        self.assertEqual((clock.time(), clock.time()), (5.0, 6.5))

    def test_a_call_the_run_did_not_make_is_told_the_last_time_it_gave_and_never_the_real_one(self):
        clock = replay.ReplayClock(); clock.give([5.0])
        self.assertEqual((clock.time(), clock.time(), clock.time()), (5.0, 5.0, 5.0))
        clock.give(None); self.assertEqual(clock.time(), 5.0)

    def test_the_times_of_a_row_are_those_of_the_row_and_not_the_one_before(self):
        clock = replay.ReplayClock(); clock.give([1.0, 2.0]); clock.time(); clock.give([9.0])
        self.assertEqual(clock.time(), 9.0)


def made(name, d):
    """What `main.py` makes of the recording `name` of before: its v2 recording, and the records and totals it sent, as the middleware reads them."""
    sys.path.insert(0, str(HERE)); import test_main as runtime
    path = os.path.join(d, 'made.jsonl'); os.environ.update(AE_RECORD=path, AE_RECORD_META=json.dumps({'commit': 'a fixture'}))
    try:
        child, port = runtime.started_runtime()
        try:
            import time
            runtime.tell(port, name); time.sleep(SETTLED_FOR)
            child.stdin.write(json.dumps({'cmd': 'drain', 'id': 1}) + '\n'); child.stdin.flush()
            sent = []
            while True:
                message = json.loads(child.stdout.readline())
                if message['type'] == 'record': sent.append(message['rec'])
                if message['type'] == 'drained': return path, {'records': sent, 'stats': message['stats']}
        finally: runtime.end(child)
    finally: os.environ.pop('AE_RECORD'); os.environ.pop('AE_RECORD_META')


def make_fixtures():
    for name in MADE_FROM:
        with tempfile.TemporaryDirectory() as d:
            path, sent = made(name, d)
            with open(path, 'rb') as f, open(FIXTURES / f'{kept(name)}.jsonl.gz', 'wb') as out, gzip.GzipFile(fileobj=out, mode='wb', mtime=0) as g: g.write(f.read())
            with gzip.open(FIXTURES / f'{kept(name)}.sent.json.gz', 'wt') as g: json.dump(sent, g)


def timed(x):
    """Without how long things took: `ms` of a record, and the totals that add them up. And without `heard` (A11-807), `readThrough` (A11-816) and the census's counts of form fields and lists (A11-1236), which what the runs
    sent, written before them, does not have."""
    if isinstance(x, dict): return {k: timed({kind: n for kind, n in v.items() if kind not in ('formField', 'list')} if k == 'census' else v) for k, v in x.items() if k not in ('ms', 'speechMs', 'sweepMs', 'bootMs', 'heard', 'readThrough')}
    if isinstance(x, list): return [timed(v) for v in x]
    return x


def sent_by_the_run(name):
    with gzip.open(FIXTURES / f'{kept(name)}.sent.json.gz', 'rt') as f: return json.load(f)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ReplayedAsTheRunMadeIt(unittest.TestCase):
    def test_what_the_replay_makes_is_what_the_run_sent_but_for_the_time_it_took(self):
        for name in MADE_FROM:
            with self.subTest(name):
                replayed, sent = replay_file(FIXTURES / f'{kept(name)}.jsonl.gz'), sent_by_the_run(name)
                self.assertEqual(timed(replayed['records']), timed(sent['records']))
                self.assertEqual(timed(replayed['stats']), timed(sent['stats']))

    def test_a_sweep_that_the_run_took_in_an_idle_moment_is_taken_there_and_in_no_other_place(self):
        """The records of the run are in the order it sent them: the sweep is among them where the loop took its result (the `swept` row), and the replay puts it there."""
        for name in MADE_FROM:
            with gzip.open(FIXTURES / f'{kept(name)}.jsonl.gz', 'rt') as f: rows = [json.loads(line) for line in f]
            self.assertTrue(any(r['k'] == 'swept' and not r.get('drain') for r in rows), name)      # the state of the page was swept while the run went on
            self.assertEqual([r['kind'] for r in replay_file(FIXTURES / f'{kept(name)}.jsonl.gz')['records']], [r['kind'] for r in sent_by_the_run(name)['records']])

    def test_a_recording_replays_to_the_same_records_every_time_and_whatever_the_machine_s_clock_says(self):
        path = FIXTURES / 'v2-tab-order.jsonl.gz'
        script = ("import json, sys, time\nreal = time.time; time.time = lambda: real() + float(sys.argv[3])\nsys.path.insert(0, sys.argv[1])\nimport replay\n"
                  "print(json.dumps(replay.replay(sys.argv[2])[0]))\n")
        def replayed(offset):
            out = subprocess.run([str(PYTHON), '-I', '-c', script, str(HERE), str(path), str(offset)], capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)}, timeout=300)
            self.assertEqual(out.returncode, 0, out.stderr[-2000:])
            return timed(json.loads(out.stdout))
        self.assertEqual(replayed(0), replayed(86400 * 400))

    def test_a_recording_that_ends_before_its_drain_is_not_replayed(self):
        with tempfile.TemporaryDirectory() as d:
            with gzip.open(FIXTURES / 'v2-tab-order.jsonl.gz', 'rt') as f: rows = f.read().splitlines()
            cut = os.path.join(d, 'cut.jsonl'); pathlib.Path(cut).write_text('\n'.join(rows[:-1]) + '\n')
            with self.assertRaisesRegex(RuntimeError, 'ends before its drain'): replay_file(cut)

    def test_a_recording_of_before_has_no_header_and_is_replayed_as_it_was(self):
        """The old way: what the browser's side told, with the clock of the machine. It tells what the page said, and the recording of the run that made it says the same."""
        old = replay_file(HERE / 'fixtures' / 'devtools-tab-order.jsonl.gz', '--no-sweeps')['records']
        new = replay_file(FIXTURES / 'v2-tab-order.jsonl.gz', '--no-sweeps')['records']
        said = lambda records: [(r['cause'], r['text']) for r in sorted(records, key=lambda r: r['t']) if r['kind'] == 'speech']
        self.assertEqual(said(old), said(new))


if __name__ == '__main__':
    if '--make' in sys.argv: make_fixtures()
    else: unittest.main()
