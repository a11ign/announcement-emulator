"""A11-1237: `production_exam.py pack` packs an exam's step 1 records into its home, and only what may be committed of them reaches the results folder."""
import contextlib, io, os, tempfile, unittest

import quiet_monitoring  # noqa: F401
import capture_fleet
import production_exam as pe
import round2_records as records
import tidy_exams

# an address a page prints, which `round2_records.py pack` refuses
PRINTED = '10.1.2.3'
ADDRESS = 'http://capture-host:19001/'
EDGE = '156.0.4314.42'
COMMITTED = ['fleet-job.json', 'fleet-readings.json', 'fleet-records.sha256']


def a_step_one(root, worker='a11y-worker-1'):
    """(records dir, results dir, exam home) of one page captured twice, whose page prints an IP address."""
    fleet, results, home = (os.path.join(root, name) for name in ('records', 'results', 'home'))
    names = {str(k): capture_fleet.file_name(ADDRESS, k) for k in range(1, capture_fleet.PASSES + 1)}
    for name in names.values():
        pe.write_json(os.path.join(fleet, name), {'worker': worker, 'status': 200, 'capture': {'transcript': [f'server {PRINTED}'], 'environment': {'browserVersion': EDGE}}})
    pe.write_json(os.path.join(fleet, records.PENDING, 'fj-1.json'), {'job': 'fj-1', 'submittedAt': '2026-12-27T00:00:00Z', 'names': {ADDRESS: names}})
    pe.write_json(os.path.join(results, records.PAGES), {'sample': [{'url': ADDRESS}]})
    return fleet, results, home


def bytes_of(path):
    with open(path, 'rb') as f: return f.read()


def pack(*argv):
    said = io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said): status = pe.main(['pack', *argv])
    return status, said.getvalue()


class Pack(unittest.TestCase):
    def test_the_archive_stays_in_the_home_and_three_files_of_it_reach_the_results(self):
        with tempfile.TemporaryDirectory() as root:
            fleet, results, home = a_step_one(root)
            status, said = pack(fleet, results, home)
            self.assertEqual(status, 0, said)
            kept = os.path.join(home, pe.EXAM_ARCHIVE)
            self.assertEqual(sorted(os.listdir(results)), sorted([*COMMITTED, records.PAGES]))
            for name in COMMITTED: self.assertEqual(bytes_of(os.path.join(results, name)), bytes_of(os.path.join(kept, name)), name)
            self.assertEqual(len(records.records_in(kept)), capture_fleet.PASSES)      # the archive is the one the committed manifest names
            self.assertEqual(records.manifest_of(results), records.manifest_of(kept))
            self.assertEqual([r['environment']['browserVersion'] for r in pe.load(os.path.join(results, 'fleet-readings.json'))], [EDGE] * capture_fleet.PASSES)

    def test_a_file_that_may_not_leave_the_host_stops_all_three(self):
        with tempfile.TemporaryDirectory() as root:
            fleet, results, home = a_step_one(root, worker=PRINTED)
            status, said = pack(fleet, results, home)
            self.assertEqual(status, 1)
            self.assertIn('fleet-readings.json: holds an IPv4 address', said)
            self.assertNotIn(PRINTED, said)
            self.assertEqual(os.listdir(results), [records.PAGES])

    def test_a_home_in_the_checkout_is_refused_before_anything_is_written(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory(dir=pe.HERE) as inside:
            fleet, results, _ = a_step_one(root)
            with self.assertRaises(SystemExit) as stopped: pack(fleet, results, inside)
            self.assertIn('is in the checkout', str(stopped.exception))
            self.assertEqual((os.listdir(inside), os.listdir(results)), ([], [records.PAGES]))

    def test_tidy_keeps_the_folder(self):
        self.assertTrue(tidy_exams.matches(pe.EXAM_ARCHIVE, tidy_exams.KEPT_UNSEARCHED))
        self.assertFalse(tidy_exams.matches(pe.EXAM_ARCHIVE, tidy_exams.REMOVED_FOLDERS))


if __name__ == '__main__': unittest.main()
