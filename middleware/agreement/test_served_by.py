"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-941: a saved page records what served it on each side, and the comparison names a page whose two sides were served by different code instead of counting it as a miss. The servers here are real, on 127.0.0.1; the planted
difference is an edit of the served code in one of them."""
import datetime, json, os, signal, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'emu'))
from paths import DOWNLOADS
import frozen_pages as fp
import measure
import served_by
import test_frozen_pages as fixtures
import test_measure

PLANTED = "old = fp.clock_script\nfp.clock_script = lambda clock: old(clock) + '<script>/*planted*/</script>'"
HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()


class Snapshot(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        archive = self.path('page.har'); fp.write_json(archive, fixtures.har())
        self.directory = self.path('home', 'snapshots', 'page-000')
        fp.build(archive, self.directory, fixtures.PAGE)

    def path(self, *parts): return os.path.join(self.root, *parts)

    def hash(self): return fp.served_hash(self.directory, *fp.loaded_snapshot(self.directory))

    def serve(self, patch='', home='home'):
        """(process, {port, path, url, served}) of a server of the snapshot, its frozen_pages.py changed by `patch`."""
        os.makedirs(self.path(home), exist_ok=True)
        out = self.path(home, 'serve.json')
        code = f'import sys; sys.path.insert(0, {HERE!r}); import frozen_pages as fp\n{patch}\nfp.serve({self.path("home", "snapshots")!r}, "127.0.0.1", 0, {out!r})'
        process = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(lambda: (process.kill(), process.wait(), process.stdout.close()))
        self.assertTrue(process.stdout.readline().startswith('ready '))
        return process, fp.load(out)['pages'][0]

    def stop(self, process):
        process.send_signal(signal.SIGTERM); process.wait(20)


class Hash(Snapshot):
    def test_two_starts_of_the_same_code_give_the_same_hash_and_say_what_code_it_was(self):
        first, page = self.serve(); server = fp.load(self.path('home', 'serve.json'))['server']; self.stop(first)
        second, again = self.serve()
        self.assertEqual(page['served'], again['served'])
        self.assertEqual(page['served'], self.hash())
        with open(os.path.join(HERE, 'frozen_pages.py'), 'rb') as f: blob = served_by.blob_hash(f.read())
        self.assertEqual(server['files']['middleware/agreement/frozen_pages.py'], blob)
        self.assertEqual(blob, served_by.git(HERE, 'hash-object', 'frozen_pages.py'))
        self.assertEqual(server['commit'], served_by.git(HERE, 'rev-parse', 'HEAD'))

    def test_a_changed_injected_script_changes_the_hash(self):
        before = self.hash()
        with mock.patch.object(fp, 'clock_script', lambda clock: '<script>other</script>'): self.assertNotEqual(self.hash(), before)

    def test_a_repair_changes_the_hash(self):
        before = self.hash()
        address = fp.load(os.path.join(self.directory, 'index.json'))['address']
        with mock.patch.dict(fp.ONE_STATE_PAGES, {address: {'script_edits': {}, 'timers': 'frozen'}}): self.assertNotEqual(self.hash(), before)

    def test_a_change_that_alters_no_answer_of_the_page_keeps_the_hash(self):
        before = self.hash()
        with mock.patch.dict(fp.CONSENT_MANAGEMENT, {'hosts': (*fp.CONSENT_MANAGEMENT['hosts'], 'not-recorded.example')}): self.assertEqual(self.hash(), before)

    def test_the_server_logs_its_start_and_its_clean_stop(self):
        process, page = self.serve(); self.stop(process)
        start, stop = served_by.read_log(self.path('home', served_by.LOG))
        self.assertEqual((start['event'], start['pages'][str(page['port'])]), ('start', {'path': page['path'], 'served': page['served']}))
        self.assertEqual((stop['event'], stop['startedAt']), ('stop', start['startedAt']))


def at(minutes): return (datetime.datetime(2026, 12, 24, tzinfo=datetime.timezone.utc) + datetime.timedelta(minutes=minutes)).isoformat()


def start(minutes, commit, served): return {'event': 'start', 'commit': commit, 'startedAt': at(minutes), 'pid': minutes, 'pages': {'18100': {'path': '/', 'served': served}}}


class ServedAt(unittest.TestCase):
    """Which server was up when a box captured, from the log."""
    LOG = [start(0, 'one', 'a'), start(60, 'two', 'a'), start(120, 'three', 'b'), {'event': 'stop', 'startedAt': at(120), 'pid': 120, 'at': at(180)}]

    def served(self, minutes, port=18100, path='/'): return served_by.served_at(self.LOG, port, path, at(minutes))

    def test_the_server_up_at_the_capture(self):
        self.assertEqual(self.served(30), {'commit': 'one', 'served': 'a'})
        self.assertEqual(self.served(150), {'commit': 'three', 'served': 'b'})

    def test_a_restart_near_the_capture_that_kept_the_page_keeps_its_hash(self):
        self.assertEqual(self.served(62), {'commit': 'two', 'served': 'a'})

    def test_a_change_of_the_page_within_five_minutes_of_the_capture_is_unknown(self):
        for minutes in (117, 123): self.assertEqual(self.served(minutes)['served'], served_by.UNKNOWN, minutes)

    def test_nothing_is_said_before_the_log_after_the_stop_or_of_another_page(self):
        self.assertEqual([self.served(-10), self.served(200), self.served(30, port=18101), self.served(30, path='/other')], [None] * 4)


class Sides(unittest.TestCase):
    ONE, TWO = {'commit': 'aaaa', 'served': 'a'}, {'commit': 'bbbb', 'served': 'b'}

    def state(self, captures, reading, equal=()): return served_by.compare_sides(captures, reading, set(equal))

    def test_what_two_sides_say(self):
        self.assertEqual(self.state([self.ONE, self.ONE], self.ONE), ('same', []))
        self.assertEqual(self.state([self.ONE, self.TWO], self.ONE), ('different', ['bbbb']))
        self.assertEqual(self.state([self.ONE, self.ONE], self.TWO, [frozenset('ab')]), ('judged equal', []))
        for captures, reading in (([None, None], self.ONE), ([self.ONE, None], self.ONE), ([self.ONE], None), ([{'commit': 'c', 'served': served_by.UNKNOWN}], self.ONE)):
            self.assertEqual(self.state(captures, reading), ('unrecorded', []), (captures, reading))

    def test_a_later_job_that_recorded_nothing_replaces_an_earlier_identity(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'fleet-job.json')
            fp.write_json(path, {'jobs': [{'names': {'p': {'1': 'x', '2': 'y'}}, 'servedBy': {'p': {'1': self.ONE, '2': self.ONE}}}, {'names': {'p': {'1': 'x'}}}]})
            self.assertEqual(served_by.captured_identities(path), {'p': {'1': None, '2': self.ONE}})


class Planted(Snapshot):
    """A capture collected from a server with an edit planted in what it serves, and a reading of the server without it."""
    def sides(self):
        planted, page = self.serve(patch=PLANTED)
        address = f'http://capture-host:{page["port"]}{page["path"]}'
        captured = datetime.datetime.now(datetime.timezone.utc).isoformat()
        captures = []
        for k in (1, 2):
            fp.write_json(self.path('job', f'p{k}.json'), {**test_measure.fleet_record(), 'capturedAt': captured, 'worker': f'a11y-worker-{k}'})
            captures.append({'page': f'http://127.0.0.1:{page["port"]}{page["path"]}', 'pass': k, 'box': f'a11y-worker-{k}', 'status': 'done', 'file': f'p{k}.json'})
        fp.write_json(self.path('job', 'manifest.json'), {'job': 'fj-planted', 'label': 'A11-941', 'pages': [c['page'] for c in captures[:1]], 'captures': captures, 'submittedAt': captured, 'agreement': {'consistent': True, 'mismatches': []}})
        fp.collect(self.path('job'), self.path('records'), self.path('home', served_by.LOG))
        self.stop(planted)
        records = [fp.load(self.path('records', name)) for name in fp.records.names_of(address)]
        for k, record in enumerate(records, 1): self.assertNotIn('served', json.dumps(record), f'the record of pass {k} is the box\'s own')
        job = fp.load(self.path('records', '.fleet-jobs', 'fj-planted.json'))
        fp.write_json(self.path('fleet-job.json'), {'jobs': [job]})
        # the reading: the unedited server, on the same port as the capture was made on
        os.makedirs(self.path('reading'))
        fp.write_json(self.path('reading', 'serve.json'), {'bind': '127.0.0.1', 'pages': []})
        out = self.path('reading', 'serve.json')
        code = f'import sys; sys.path.insert(0, {HERE!r}); import frozen_pages as fp\nfp.serve({self.path("home", "snapshots")!r}, "127.0.0.1", {page["port"]}, {out!r})'
        reading = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(lambda: (reading.kill(), reading.wait(), reading.stdout.close()))
        self.assertTrue(reading.stdout.readline().startswith('ready '))
        served = {'captured': served_by.captured_identities(self.path('fleet-job.json')), 'reading': served_by.identity([out]), 'equal': set()}
        return address, records, served

    def measured(self, address, records, served):
        return measure.measure([address], {measure.slug(address): records}, [{address: test_measure.prediction(stops=('Other, link',))}] * 2, include_unstable=True, served=served)

    def test_the_page_is_named_with_both_commits_and_gives_no_unit_and_no_miss(self):
        address, records, served = self.sides()
        rows, status = self.measured(address, records, served)
        self.assertEqual(rows, [])
        self.assertEqual(status[address]['status'], 'served by different code')
        commit = served_by.git(HERE, 'rev-parse', 'HEAD')
        self.assertEqual((status[address]['servedBy']['captures'], status[address]['servedBy']['reading']), ([commit, commit], commit))
        self.assertIn(f'served by different code: {address}: the fleet was served by {commit[:8]} and the reading by {commit[:8]}: no unit compared', measure.report(rows, status))

    @unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source")
    def test_a_judged_pair_is_compared_and_counted(self):
        address, records, served = self.sides()
        served['equal'] = {frozenset((served['captured'][address]['1']['served'], served['reading'][address]['served']))}
        rows, status = self.measured(address, records, served)
        self.assertEqual(status[address]['status'], 'comparable')
        self.assertTrue(any(r['kind'] == 'fleet-vs-passive' and not r['ok'] for r in rows))
        self.assertIn('1 saved page(s) compared as served the same by a judged pair', measure.report(rows, status))

    @unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source")
    def test_a_page_with_no_recorded_identity_is_compared_and_counted_as_unrecorded(self):
        address, records, _ = self.sides()
        rows, status = self.measured(address, records, {})
        self.assertEqual(status[address]['status'], 'comparable')
        self.assertIn('1 saved page(s) compared with no record of what served them', measure.report(rows, status))


if __name__ == '__main__': unittest.main()
