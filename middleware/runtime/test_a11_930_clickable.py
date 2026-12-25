"""A11-930: the misses on 18653 and 18538 were of the records, not of Foresay. Worker 0.26.0's NVDA said no `clickable` of listeners these pages add while loading (18653) and just after (18538); captured again, it says it.
So the rule stays (A11-909), and the two pages' records are the new ones. Counts and ports only (ADR 0047): the trees are the tests' own."""
import json, pathlib, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'agreement'))
import round2_records
from test_a11_883_clickable import CLICK, box, clicks, text, tree
from test_a11_909_loading_and_frames import loading


def cards(verb=None):
    """18653's shape: a few boxes (1, 4), each holding a small part of the page, beside the rest of it."""
    extra = {'verb': verb} if verb else {}
    return tree(box(text(2, 'a'), text(3, 'b'), **extra), box(text(5, 'c'), text(6, 'd'), uid=4, **extra), box(*[text(uid, 'e') for uid in range(8, 16)], uid=7))


class ListenersTheCardsGainWhileTheDocumentLoads(unittest.TestCase):
    def test_they_are_heard(self):
        self.assertEqual(clicks(loading(cards()), cards(verb=CLICK)), {1, 4})


def strings(value):
    if isinstance(value, str): yield value
    elif isinstance(value, dict): yield from strings(list(value.values()))
    elif isinstance(value, list):
        for each in value: yield from strings(each)


def clickable_counts(folder, port):
    """For each of the page's two records, how many of its strings hold NVDA's `clickable`."""
    records = round2_records.records_in(HERE.parent / 'results' / folder, committed_only=True)      # CI has no host records (A11-961)
    return [sum('clickable' in said for said in strings(json.loads(data))) for name, data in sorted(records.items()) if name.startswith(f'capture-host-{port}-')]


class TheReplacedRecords(unittest.TestCase):
    def test_18653_says_clickable(self):
        self.assertEqual(clickable_counts('production-exam-5-nvda-2026-3-2', 18653), [42, 42])      # the old records: 0

    def test_18538_says_clickable_of_its_added_listeners(self):
        self.assertEqual(clickable_counts('production-exam-4-nvda-2026-3-2', 18538), [38, 38])      # the old records: 23


if __name__ == '__main__':
    unittest.main()
