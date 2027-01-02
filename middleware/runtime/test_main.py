"""The runtime process, as the middleware starts it (main.py), with the DevTools port as its one tree source (A11-229, step 3): the records it writes for a browser that was reached, and that removing the extension changed
nothing it writes for the sequences recorded through the DevTools port.

Comparing what it writes needs the emulator's virtualenv and NVDA's source (`setup.sh`, or the bundle) in $EMU_DOWNLOADS; skipped without them."""
import contextlib, glob, gzip, json, os, pathlib, queue, socket, subprocess, sys, threading, unittest, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'emu'))
import main
from paths import DOWNLOADS
from test_pinned_nvda import have_pinned_nvda

PYTHON = next((p for p in (DOWNLOADS / 'q2' / 'venv' / 'bin' / 'python', DOWNLOADS / 'python' / 'bin' / 'python3') if p.exists()), None)
HAVE = PYTHON is not None and have_pinned_nvda(DOWNLOADS)
FIXTURES = HERE / 'fixtures'
GOLDEN = FIXTURES / 'devtools-main-records.json.gz'


class StartRecords(unittest.TestCase):
    def test_the_record_for_a_browser_that_was_reached_carries_its_build(self):
        self.assertEqual(main.start_record('attached', {'target': 't', 'browser': '156.0.8078.4'}, 12.5),
                         {'kind': 'start', 'what': 'devtools', 't': 12500, 'browser': '156.0.8078.4'})

    def test_a_browser_that_named_no_build_has_none_in_its_record(self):
        self.assertIsNone(main.start_record('attached', {'target': 't', 'browser': None}, 1.0)['browser'])

    def test_the_port_says_when_it_came_up_and_nothing_else_is_said_of_an_extension(self):
        self.assertEqual(main.start_record('ready', {'t': 5}, 0), {'kind': 'start', 'what': 'tree-source', 't': 5})
        self.assertEqual(main.start_record('ready', {'t': 5, 'source': 'devtools'}, 0), {'kind': 'start', 'what': 'tree-source', 't': 5})
        self.assertIsNone(main.start_record('hello', {'t': 5, 'automation': 'chrome.automation'}, 0))

    def test_what_is_no_start_has_no_record(self):
        self.assertIsNone(main.start_record('page', {}, 0))


class Sweeps(unittest.TestCase):
    def test_a_run_without_sweeps_starts_no_process_for_them(self):
        self.assertIsNone(main.start_sweeper(False, queue.Queue()))


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); return s.getsockname()[1]


def without_timings(x):
    """What a run makes of a recording, without how long it took (`ms`), which differs from one run to the next."""
    if isinstance(x, dict): return {k: without_timings(v) for k, v in x.items() if k != 'ms'}
    if isinstance(x, list): return [without_timings(v) for v in x]
    return x


def sweeps_apart(records):
    """The records of the runtime's own process in their order, and the sweeper's in theirs: a sweep comes back while speech is still being made (A11-598), so where it falls between the others is a matter of timing."""
    return [r for r in records if r['kind'] != 'sweep'], [r for r in records if r['kind'] == 'sweep']


def started_runtime():
    """A `main.py` that is ready, and the port its collector listens on."""
    port = free_port()
    child = subprocess.Popen([str(PYTHON), '-I', str(HERE / 'main.py'), '--port', str(port)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    while json.loads(child.stdout.readline())['type'] != 'ready': pass
    return child, port


def rows_of(name):
    with gzip.open(FIXTURES / f'{name}.jsonl.gz', 'rt') as f: return [json.loads(line) for line in f]


def tell(port, name):
    """What a recording holds, told to a runtime over its collector: the way the browser's side tells it."""
    for row in rows_of(name):
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/{row["k"]}', data=json.dumps(row['body']).encode(), method='POST'), timeout=10).read()


def end(child):
    """Asked to quit, and killed only if it does not: a runtime that is killed leaves NVDA's configuration directory behind (A11-279)."""
    try:
        ask_to_quit(child)
        child.wait(10)
    except (OSError, ValueError, subprocess.TimeoutExpired): child.kill(); child.wait()
    with contextlib.suppress(OSError): child.stdin.close()
    child.stdout.close()


def ask_to_quit(child):
    """Its input is left open, as the middleware leaves it: the end of it would end a runtime that hangs on the quit (A11-871)."""
    child.stdin.write(json.dumps({'cmd': 'quit'}) + '\n'); child.stdin.flush()


def run_through_the_runtime(name):
    """The records `main.py` writes when it is told, over its collector, what a recording holds, with no browser. The records are those of the whole process: its boot, the drain, the sweeps."""
    child, port = started_runtime()
    try:
        tell(port, name)
        child.stdin.write(json.dumps({'cmd': 'drain', 'id': 1}) + '\n'); child.stdin.flush()
        records = []
        while True:
            message = json.loads(child.stdout.readline())
            if message['type'] == 'record': records.append(message['rec'])
            if message['type'] == 'drained': break
        return without_timings(records)
    finally: end(child)


HELD_BY_THEIR_OWN_TESTS = {'misses/devtools-focus-invisible-159', 'misses/devtools-focus-invisible-160', 'misses/devtools-focus-state', 'misses/devtools-focus-within-menu'}      # recordings that `test_focus_invisible.py`, `test_focus_state.py` and `test_focus_tree.py` replay, with ticks and clocks that `tell` cannot send: they are no part of the golden


def all_devtools_recordings():
    return [os.path.relpath(p, FIXTURES)[:-len('.jsonl.gz')] for p in glob.glob(str(FIXTURES / '**' / 'devtools-*.jsonl.gz'), recursive=True)]


def devtools_recordings(): return sorted(name for name in all_devtools_recordings() if name not in HELD_BY_THEIR_OWN_TESTS)


OVERTAKEN_IN_CI = {'misses/devtools-frames': 11, 'misses/devtools-frames-scrolled-to': 1}      # the row of each recording that, taken after rows told later, gives the difference CI showed (A11-870)


class SlowToTake(queue.Queue):
    """An inbox that is slow to take one post, as a handler's thread that is not scheduled again at once is: its `put` waits for the next one, or half a second."""
    def __init__(self, slow):
        super().__init__(); self.slow = slow; self.reached = False; self.overtaken = threading.Event()

    def put(self, item, *how):
        if item[1] == self.slow: self.reached = True; self.overtaken.wait(0.5)
        elif self.reached: self.overtaken.set()
        super().put(item, *how)


class PostsInOrder(unittest.TestCase):
    """Needs no NVDA: the runtime's collector, told a recording, with nothing reading what it takes."""
    def test_a_recording_told_one_answered_post_after_another_is_taken_in_its_order(self):
        for name, row in OVERTAKEN_IN_CI.items():
            with self.subTest(name):
                bodies = [r['body'] for r in rows_of(name)]; inbox = SlowToTake(bodies[row])
                server = main.Collector(('127.0.0.1', 0), main.make_handler(inbox)); threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    tell(server.server_port, name)
                    self.assertEqual([inbox.get(timeout=10)[1] for _ in bodies], bodies)
                finally: server.shutdown(); server.server_close()


class RecordingsAndTheirRecords(unittest.TestCase):
    """Needs only the files, so it runs where `RecordedDevtoolsSequences` is skipped (A11-851)."""
    def test_every_recording_has_its_records_and_no_record_is_for_a_recording_that_is_gone(self):
        with gzip.open(GOLDEN, 'rt') as f: golden = json.load(f)
        self.assertEqual(sorted(golden), devtools_recordings())

    def test_every_recording_left_to_its_own_tests_exists(self):
        self.assertEqual(HELD_BY_THEIR_OWN_TESTS - set(all_devtools_recordings()), set())


SINCE_THE_GOLDEN = ('tree', 'fullest', 'last', 'trees', 'endedBy', 'retried', 'nearlyEmpty', 'treeAt')      # what a sweep's record says of the trees it was made from (A11-606), and when the tree it was made from was read (`treeAt`: a state is swept from the last tree before the test's first key, A11-740): the golden is of before, and what a sweep found in it is compared all the same
NOT_FOUND_BY_THE_SWEEP = ('keys', 'walks', 'readThrough')      # how many keys the sweeper pressed, how its reading of the page ended (A11-816), and (A11-738) how each leaf sweep walked, which the golden never held: since A11-627 it reads the page through before it sweeps, one key a line


CENSUS_SINCE_THE_GOLDEN = ('formField', 'list')      # the census counts form fields and lists too (A11-1236)


def as_before(sweep):
    kept = {k: v for k, v in sweep.items() if k not in SINCE_THE_GOLDEN + NOT_FOUND_BY_THE_SWEEP}
    if 'census' in kept: kept['census'] = {k: n for k, n in kept['census'].items() if k not in CENSUS_SINCE_THE_GOLDEN}
    return kept


MADE_SINCE = {'misses/devtools-tab-stop-words', 'misses/devtools-round3-tab-stops'}      # recorded after the extension was removed (A11-607, A11-622): the golden holds what `main.py` wrote when each was added, without the extension's two fields. Since A11-627 the one heading of the second is told without `main landmark,`: the sweep begins inside it, where the read-through ended

SWEPT_BEFORE_THE_KEY = {'misses/devtools-tab-stop-words'}      # A11-740: the last page of this recording is swept from the tree before the test's second key, where the golden's was swept from the tree after its last, with the focus in the page's last field: the caret begins at the top, and that field is told with its landmark (`main landmark, Show per page`), as the golden's other fields are


def without_the_landmark(sweep): return {**sweep, 'notDelivered': None, 'lists': {k: [item.removeprefix('main landmark, ') for item in v] for k, v in sweep['lists'].items()}}


SAID_TWICE = {'misses/devtools-same-page': ('Details, same page, link', 1792879918093)}      # A11-228: a tree read while the focus stood still had this control said whole again, as if the focus had come to it; NVDA says a state that changed, and none had


NOTED_SINCE = {'misses/devtools-frames': 1, 'misses/devtools-same-page': 1}      # A11-1084: the keys at which NVDA's Tab lands on another element than the browser's, noted in a record the golden was written without


SWEPT_SINCE = {'misses/devtools-same-page-route': ('route', 'http://127.0.0.1:4273/misses/same-page-route.html?step=2')}      # A11-640: this route's tree is the load's, and it was taken for swept


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class RecordedDevtoolsSequences(unittest.TestCase):
    """`fixtures/devtools-main-records.json.gz` is what `main.py` wrote for each recording through the DevTools port (`fixtures/**/devtools-*.jsonl.gz`) when the extension was still a tree source, the commit
    before it was removed (A11-229, step 3: e127a08, the merge of step 2, was the base). The extension's tree source, its fallback and the switch between them are gone, and the DevTools path writes the same records."""
    maxDiff = None      # a failure prints the whole difference: CI's log is all there is of one that does not happen again (A11-870)

    @classmethod
    def setUpClass(cls):
        with gzip.open(GOLDEN, 'rt') as f: cls.golden = json.load(f)
        cls.emptied = []
        for name, records in cls.golden.items():
            for r in records:
                if name not in MADE_SINCE and r['kind'] == 'start' and r['what'] == 'tree-source': cls.emptied.append((r.pop('desktopChildren'), r.pop('documents')))      # see test_the_one_difference...

    def test_the_one_difference_is_two_empty_fields_of_the_start_record_that_only_the_extension_filled(self):
        """The record that says the port came up carried `desktopChildren` and `documents`, which the extension's `ready` filled and which were `null` for the port. They are not written now, and nothing read them for the port:
        the golden is compared without them, and these were all empty."""
        self.assertTrue(self.emptied)
        self.assertEqual(set(self.emptied), {(None, None)})

    def test_the_records_are_those_written_before_the_extension_was_removed(self):
        for name in devtools_recordings():
            with self.subTest(name):
                records, sweeps = sweeps_apart(run_through_the_runtime(name)); golden, golden_sweeps = sweeps_apart(self.golden[name])
                if name in SWEPT_SINCE: sweeps = self.without_the_one_added(sweeps, *SWEPT_SINCE[name])
                if name in SWEPT_BEFORE_THE_KEY: sweeps = [without_the_landmark(as_before(sweep)) for sweep in sweeps]; golden_sweeps = [without_the_landmark(as_before(sweep)) for sweep in golden_sweeps]
                noted = [r for r in records if r['kind'] == 'tab-differs']
                self.assertEqual(len(noted), NOTED_SINCE.get(name, 0))
                records = [r for r in records if r not in noted]
                if name in SAID_TWICE: golden = self.without_the_one_said_again(golden, *SAID_TWICE[name])
                self.assertEqual(records, golden); self.assertEqual([as_before(sweep) for sweep in sweeps], [as_before(sweep) for sweep in golden_sweeps])

    def without_the_one_said_again(self, records, text, t):
        again = [r for r in records if (r['kind'], r.get('cause'), r.get('text'), r['t']) == ('speech', 'state', text, t)]
        self.assertEqual(len(again), 1)
        self.assertEqual([r['cause'] for r in records if r.get('text') == text and r not in again], ['focus'])      # it stays said once
        return [r for r in records if r not in again]

    def without_the_one_added(self, sweeps, trigger, url):
        added = [sweep for sweep in sweeps if (sweep['trigger'], sweep['url']) == (trigger, url)]
        self.assertEqual(len(added), 1)
        return [sweep for sweep in sweeps if sweep not in added]

    def test_there_are_sweeps_to_compare(self):
        self.assertTrue(any(r['kind'] == 'sweep' for records in self.golden.values() for r in records))

    def test_a_sweep_comes_back_and_is_recorded_while_the_run_goes_on(self):
        """No drain is asked for: the runtime sends a sweep when it is idle and records the result when the sweeper gives it (A11-598)."""
        child, port = started_runtime()
        deadline = threading.Timer(60, child.kill); deadline.start()      # a sweep that never comes fails the test, and does not hang it
        try:
            tell(port, next(name for name in devtools_recordings() if any(r['kind'] == 'sweep' for r in self.golden[name])))
            for line in child.stdout:
                if json.loads(line).get('rec', {}).get('kind') == 'sweep': return
            self.fail('no sweep was recorded')
        finally: deadline.cancel(); end(child)

    def test_there_is_speech_to_compare(self):
        self.assertTrue(all(any(r['kind'] == 'speech' for r in records) for records in self.golden.values()))
        self.assertTrue(all(any(r['kind'] == 'start' and r['what'] == 'tree-source' for r in records) for records in self.golden.values()))


if __name__ == '__main__': unittest.main()
