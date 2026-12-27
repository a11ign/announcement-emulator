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
    for round_name, pages in PAGES.items():
        folder = held(round_name)['folder']
        for port in pages:
            if any(os.path.exists(round2_records.host_path(folder, name)) for name in names_of(held(round_name)['records'], port)): return None
    return f"this is not the agents host: {round2_records.HOST_ROOT} holds none of them"


class TheReplacedRecordsAreNamed(unittest.TestCase):
    def test_both_passes_of_each_page(self):
        for round_name, pages in PAGES.items():
            for port in pages:
                with self.subTest(port=port):
                    self.assertEqual([name.rsplit('.', 2)[1] for name in names_of(held(round_name)['records'], port)], ['f1', 'f2'])


class TheReplacedRecordsOnTheHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reason = why_not_read()
        if reason: raise unittest.SkipTest(f"the host's records are not checked: {reason}")
        read = {round_name: round2_records.records_in(RESULTS / round_name) for round_name in PAGES}      # ends where a named file is missing or is not the one named
        cls.pages = {port: [json.loads(records[name]) for name in names_of(held(round_name)['records'], port)]
                     for round_name, records in read.items() for port in PAGES[round_name]}

    def each_record(self):
        for port, records in self.pages.items():
            for number, record in enumerate(records, 1):
                with self.subTest(port=port, record=number): yield record

    def test_nvdas_buffer_was_rebuilt(self):
        for record in self.each_record(): self.assertEqual(buffer_state.buffer_state(record), buffer_state.REBUILT)

    def test_the_load_ended(self):
        for record in self.each_record(): self.assertEqual(load_state.load_state(record), load_state.ENDED)

    def test_they_say_clickable_as_often_as_todays_nvda(self):
        for pages in PAGES.values():
            for port, counts in pages.items():
                with self.subTest(port=port):
                    self.assertEqual([sum('clickable' in said for said in strings(record)) for record in self.pages[port]], counts)


if __name__ == '__main__':
    unittest.main()
