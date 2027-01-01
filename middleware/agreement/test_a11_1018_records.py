"""A11-1018: 18706, 18663, 18157, 18114 and 18686 were recorded by a worker whose NVDA left out `clickable` of listeners a page adds as it loads, and their records were replaced by ones of the agents host.
A11-1198 put our own reader's captures of the whole sets in the archives: no record is replaced from the host, so the checks of `host-records.json` are gone with it. So is the check that NVDA's buffer was rebuilt
before the sweeps: it is not true of these records (the worker starts a new window and waits for the buffer to be quiet, and asks for no NVDA+F5). What holds is held of the archives. Counts and ports only (ADR 0047)."""
import json, pathlib, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import load_state
import round2_records

RESULTS = HERE.parent / 'results'
EXAM_5, FROZEN = 'production-exam-5-nvda-2026-3-2', 'frozen-pages-1920x1080-nvda-2026-3-2'
# {round: {port: how many strings of each pass's record hold NVDA's `clickable`, pass 1 then pass 2}}
PAGES = {EXAM_5: {18663: [121, 118], 18686: [16, 16], 18706: [103, 103]}, FROZEN: {18114: [808, 808], 18157: [70, 70]}}


def strings(value):
    if isinstance(value, str): yield value
    elif isinstance(value, dict): yield from strings(list(value.values()))
    elif isinstance(value, list):
        for each in value: yield from strings(each)


class TheRecordsOfTheFivePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        for round_name, pages in PAGES.items():
            records = round2_records.records_in(RESULTS / round_name, committed_only=True)
            for port in pages: cls.pages[port] = [json.loads(data) for name, data in sorted(records.items()) if name.startswith(f'capture-host-{port}-')]

    def test_the_load_ended(self):
        for port, records in self.pages.items():
            with self.subTest(port=port): self.assertEqual([load_state.load_state(record) for record in records], [load_state.ENDED] * 2)

    def test_they_say_clickable_as_often_as_todays_nvda(self):
        for pages in PAGES.values():
            for port, counts in pages.items():
                with self.subTest(port=port):
                    self.assertEqual([sum('clickable' in said for said in strings(record)) for record in self.pages[port]], counts)


if __name__ == '__main__':
    unittest.main()
