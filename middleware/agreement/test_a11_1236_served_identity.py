"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1236_served_identity.py'   (from the repository root)

A11-1236: a round's captures that say nothing of what served them are filled from the page servers' logs."""
import contextlib, io, json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import round2_records, served_by

RESULTS = os.path.join(HERE, '..', 'results')
PAGE, OTHER = 'http://capture-host:18100/', 'http://capture-host:18101/a?b=1'
UP, TAKEN, BEFORE = '2026-12-30T20:00:00+00:00', '2026-12-30T23:32:00.000Z', '2026-12-30T19:00:00.000Z'
THERE = {'commit': 'old', 'served': 'kept'}


def start(served='h1', port=18100, path='/', commit='c1', at=UP): return {'event': 'start', 'commit': commit, 'startedAt': at, 'pid': 1, 'pages': {str(port): {'path': path, 'served': served}}}


class Fill(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)
        self.round = self.dir.name
        records = {'a.f1.json': {'capturedAt': TAKEN}, 'a.f2.json': {'capturedAt': BEFORE}, 'b.f1.json': {'capturedAt': TAKEN}, 'b.f2.json': {'capturedAt': TAKEN}}
        records = {name: json.dumps(value).encode() for name, value in records.items()}
        archive = round2_records.archive_of(records)
        with open(os.path.join(self.round, round2_records.ARCHIVE), 'wb') as f: f.write(archive)
        with open(os.path.join(self.round, round2_records.MANIFEST), 'w') as f: f.writelines(f'{round2_records.sha256(data)}  {name}\n' for name, data in {**records, round2_records.ARCHIVE: archive}.items())
        self.jobs = os.path.join(self.round, round2_records.JOBS)
        round2_records.write_json(self.jobs, {'jobs': [{'job': 'fj-1', 'names': {PAGE: {'1': 'a.f1.json', '2': 'a.f2.json'}, OTHER: {'1': 'b.f1.json', '2': 'b.f2.json'}}, 'servedBy': {OTHER: {'2': THERE}}}]})

    def log(self, name, *events):
        path = os.path.join(self.round, name)
        with open(path, 'w') as f: f.writelines(json.dumps(e) + '\n' for e in events)
        return path

    def filled(self, *logs):
        counts = served_by.fill(self.round, list(logs))
        with open(self.jobs) as f: return counts, json.load(f)['jobs'][0]['servedBy']

    def test_a_covered_capture_is_filled_one_no_log_covers_is_not_and_an_identity_that_is_there_is_kept(self):
        counts, served = self.filled(self.log('one.jsonl', start()), self.log('two.jsonl', start('h2', 18101, '/a?b=1')))
        self.assertEqual(counts, (2, 1, 1))      # a.f2 was captured before any server was up
        self.assertEqual(served, {PAGE: {'1': {'commit': 'c1', 'served': 'h1'}}, OTHER: {'1': {'commit': 'c1', 'served': 'h2'}, '2': THERE}})
        self.assertEqual(served_by.captured_identities(self.jobs)[PAGE], {'1': {'commit': 'c1', 'served': 'h1'}, '2': None})

    def test_two_logs_that_differ_say_unknown(self):
        _, served = self.filled(self.log('one.jsonl', start()), self.log('two.jsonl', start('h9')))
        self.assertEqual(served[PAGE]['1'], {'commit': 'c1', 'served': served_by.UNKNOWN})

    def test_the_command_says_how_many_it_filled_and_how_many_no_log_covers(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said): served_by.main(['fill', self.round, self.log('one.jsonl', start())])
        self.assertEqual(said.getvalue(), 'served_by.py: 1 captures filled, 2 that no log covers, 1 that had an identity\n')

    def test_a_log_that_is_not_there_is_refused_and_nothing_is_written(self):
        with open(self.jobs) as f: before = f.read()
        with self.assertRaisesRegex(SystemExit, 'there is no'): served_by.fill(self.round, [os.path.join(self.round, 'gone.jsonl')])
        with open(self.jobs) as f: self.assertEqual(f.read(), before)


class TheCommittedSets(unittest.TestCase):
    def test_every_capture_of_the_three_development_sets_has_an_identity(self):
        for name, captures in (('frozen-pages-1920x1080', 128), ('production-exam-4', 54), ('production-exam-5', 76)):
            found = served_by.captured_identities(os.path.join(RESULTS, f'{name}-nvda-2026-3-2', round2_records.JOBS))
            identities = [identity for passes in found.values() for identity in passes.values()]
            self.assertEqual((len(identities), sum(bool(i) and i['served'] != served_by.UNKNOWN for i in identities)), (captures, captures), name)


if __name__ == '__main__': unittest.main()
