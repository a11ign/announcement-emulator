"""A11-1198: the three development sets are our own reader's captures, whole in their archives. Read from the repository alone. Counts and ports only (ADR 0047)."""
import json, os, pathlib, sys, tempfile, unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import round2_records

SETS = [HERE.parent / 'results' / f'{name}-nvda-2026-3-2' for name in ('frozen-pages-1920x1080', 'production-exam-4', 'production-exam-5')]


def read_json(path): return json.loads(path.read_text(encoding='utf-8'))


class TheThreeSets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {'HOME': home}):      # as on a host that holds no record of its own
            os.environ.pop(round2_records.COMMITTED_ONLY, None)
            cls.records = {folder: round2_records.records_in(folder) for folder in SETS}

    def test_no_record_is_read_from_the_host(self):
        for folder in SETS:
            with self.subTest(set=folder.name): self.assertFalse((folder / round2_records.HOST_RECORDS).exists())

    def test_there_are_two_records_of_every_page_and_the_job_file_names_each(self):
        for folder, records in self.records.items():
            with self.subTest(set=folder.name):
                pages = [page['url'] for page in read_json(folder / 'frozen-pages.json')['sample']]
                expected = {url: dict(zip('12', round2_records.names_of(url))) for url in pages}
                (job,) = read_json(folder / 'fleet-job.json')['jobs']
                self.assertEqual(job['names'], expected)
                self.assertEqual(sorted(records), sorted(name for names in expected.values() for name in names.values()))

    def test_every_record_is_of_the_reader_and_versions_the_job_file_names(self):
        for folder, records in self.records.items():
            (job,) = read_json(folder / 'fleet-job.json')['jobs']
            named = (job['screenReader']['backend'], job['screenReader']['nvdaVersion'], job['worker']['code'], job['worker']['captureProtocol'], job['browser'], job['windowsBuild'], job['windowSize'])
            self.assertEqual(named[0], 'own')
            for name, data in records.items():
                with self.subTest(set=folder.name, name=name):
                    said = json.loads(data)['capture']['environment']
                    self.assertEqual((said['screenReaderBackend'], said['screenReaderVersion'], said['workerCode'], said['captureProtocol'], f"{said['browser']} {said['browserVersion']}", said['windowsBuild'], said['windowSize']), named)

    def test_no_record_holds_what_may_not_be_committed(self):
        for folder, records in self.records.items():
            for name, data in records.items():
                with self.subTest(set=folder.name, name=name): self.assertEqual(round2_records.refusals(name, data.decode()), [])


if __name__ == '__main__':
    unittest.main()
