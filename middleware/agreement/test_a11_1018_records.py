"""A11-1018: 18706, 18663, 18157, 18114 and 18686 were recorded by a worker whose NVDA left out `clickable` of listeners a page adds as it loads. Later tickets replaced both passes of each with records of the agents host
(results/dev-loop/a11-1018/closing.md). Each round's `host-records.json` names them (checked everywhere), and the host's files are what was read (checked where they are). Counts and ports only (ADR 0047)."""
import json, os, pathlib, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import buffer_state
import load_state
import round2_records

RESULTS = HERE.parent / 'results'
EXAM_5, FROZEN = 'production-exam-5-nvda-2026-3-2', 'frozen-pages-1920x1080-nvda-2026-3-2'
# {round: {port: how many strings of each pass's record hold NVDA's `clickable`, pass 1 then pass 2}}
PAGES = {EXAM_5: {18663: [64, 64], 18686: [8, 8], 18706: [42, 42]}, FROZEN: {18114: [336, 336], 18157: [35, 35]}}


def held(round_name):
    with open(RESULTS / round_name / round2_records.HOST_RECORDS) as f: return json.load(f)


def names_of(records, port): return sorted(name for name in records if name.startswith(f'capture-host-{port}-'))


def strings(value):
    if isinstance(value, str): yield value
    elif isinstance(value, dict): yield from strings(list(value.values()))
    elif isinstance(value, list):
        for each in value: yield from strings(each)


def why_not_read():
    """Why the host's records cannot be checked here, or None. One of them there is enough to check: a single missing one then fails."""
    if os.environ.get(round2_records.COMMITTED_ONLY): return f'{round2_records.COMMITTED_ONLY} is set'
    named = {round_name: held(round_name) for round_name in PAGES}
    files = (round2_records.host_path(named[round_name]['folder'], name) for round_name, pages in PAGES.items() for port in pages for name in names_of(named[round_name]['records'], port))
    return None if any(map(os.path.exists, files)) else f'this is not the agents host: {round2_records.HOST_ROOT} holds none of them'


class TheReplacedRecordsAreNamed(unittest.TestCase):
    def test_both_passes_of_each_page(self):
        for round_name, pages in PAGES.items():
            for port in pages:
                with self.subTest(port=port):
                    self.assertEqual([name.rsplit('.', 2)[1] for name in names_of(held(round_name)['records'], port)], ['f1', 'f2'])


class TheReplacedRecordsAreNotTheArchives(unittest.TestCase):
    def test_each_named_hash_differs_from_the_archived_one(self):
        for round_name, pages in PAGES.items():
            archived, named = round2_records.manifest_of(RESULTS / round_name), held(round_name)['records']
            for port in pages:
                for name in names_of(named, port):
                    with self.subTest(name=name): self.assertNotEqual(named[name], archived[name])


class TheReplacedRecordsOnTheHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reason = why_not_read()
        if reason: raise unittest.SkipTest(f"the host's records are not checked: {reason}")
        try: read = {round_name: round2_records.records_in(RESULTS / round_name) for round_name in PAGES}
        except SystemExit as ended: raise AssertionError(str(ended)) from ended      # a named file missing or another one: unittest would end the whole run on the exit
        cls.pages = {port: [json.loads(records[name]) for name in names_of(held(round_name)['records'], port)]
                     for round_name, records in read.items() for port in PAGES[round_name]}

    def assert_each_record(self, state_of, expected):
        for port, records in self.pages.items():
            for number, record in enumerate(records, 1):
                with self.subTest(port=port, record=number): self.assertEqual(state_of(record), expected)

    def test_nvdas_buffer_was_rebuilt(self): self.assert_each_record(buffer_state.buffer_state, buffer_state.REBUILT)

    def test_the_load_ended(self): self.assert_each_record(load_state.load_state, load_state.ENDED)

    def test_they_say_clickable_as_often_as_todays_nvda(self):
        for pages in PAGES.values():
            for port, counts in pages.items():
                with self.subTest(port=port):
                    self.assertEqual([sum('clickable' in said for said in strings(record)) for record in self.pages[port]], counts)


if __name__ == '__main__':
    unittest.main()
