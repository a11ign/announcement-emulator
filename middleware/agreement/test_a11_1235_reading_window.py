"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1235_reading_window.py'   (from the repository root)

A11-1235: a box opens a page in one window and reads it in another, and the corpus walk resizes by the table in sample-suite/tests/corpus/as-captured.ts. A fleet record names the window the page was opened in, so
the window it was read in is shown here by the page's own boxes in the committed records: a Tab stop as wide as the window less the scrollbar, and a document as high as the window. A later recapture in another
window fails here, and is not read at a wrong size in silence."""
import json, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import round2_records  # noqa: E402
from capture_viewport import recorded_viewport  # noqa: E402

MIDDLEWARE = os.path.dirname(HERE)
SCROLLBAR = 15      # a box's Edge shows it (base.config.ts, A11-971)


def table():
    """{(opened width, height): (read width, height)}, as the walk has it."""
    with open(os.path.join(MIDDLEWARE, 'sample-suite', 'tests', 'corpus', 'as-captured.ts')) as f: source = f.read()
    rows = re.findall(r'\["(\d+)x(\d+)", \{ width: (\d+), height: (\d+) \}\]', source)
    return {(int(a), int(b)): (int(c), int(d)) for a, b, c, d in rows}


def primary_rounds():
    with open(os.path.join(MIDDLEWARE, 'results', 'dev-loop', 'rounds.txt')) as f: lines = [line.split() for line in f if line.strip() and not line.startswith('#')]
    return [words[0] for words in lines if 'secondary' not in words]


def records_of(folder):
    return [json.loads(data) for data in round2_records.records_in(os.path.join(MIDDLEWARE, folder), committed_only=True).values()]


def marks(record, event):
    return [mark for mark in ((record.get('capture') or {}).get('diagnostics') or []) if mark.get('event') == event]


def widths_at_the_left_edge(record):
    places = [place for mark in marks(record, 'focusOrder') for place in (mark.get('scrollSettle') or {}).get('places') or []]
    return {round(box['width']) for box in (place.get('box') for place in places) if box and box.get('left') == 0}


def document_heights(record):
    return {(mark.get(side) or {}).get('documentHeight') for mark in marks(record, 'sweepPageExtent') for side in ('before', 'after')}


def opened(record):
    size = recorded_viewport(record)
    return size and (size['width'], size['height'])


class ReadingWindow(unittest.TestCase):
    def test_the_table_has_the_two_launches_of_a_box(self):
        self.assertEqual(table(), {(1896, 988): (1912, 948), (1904, 1041): (1920, 1009)})

    def test_each_primary_round_was_read_in_the_window_the_table_gives(self):
        rounds = primary_rounds()
        self.assertTrue(rounds)
        for folder in rounds:
            with self.subTest(folder):
                records = records_of(folder)
                sizes = {opened(record) for record in records} - {None}
                self.assertTrue(sizes)
                widths = set().union(*map(widths_at_the_left_edge, records))
                for size in sizes:
                    self.assertIn(size, table())
                    self.assertIn(table()[size][0] - SCROLLBAR, widths)
                    self.assertNotIn(size[0] - SCROLLBAR, widths)

    def test_a_box_launched_on_the_page_read_it_in_the_window_the_table_gives(self):
        records = records_of('results/production-exam-6')
        self.assertEqual({opened(record) for record in records}, {(1904, 1041)})
        self.assertIn(table()[(1904, 1041)][1], set().union(*map(document_heights, records)))


if __name__ == '__main__': unittest.main()
