"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_time_stops.py'   (from the repository root)

A11-816: the counter of walks that the clock ended, over a report and over a worker's records built by hand."""
import base64, contextlib, io, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time_stops as ts


def url(port): return f'http://capture-host:{port}/'


def record(port, ms=1000, ends='exhausted', reading=None, **more):
    return {'kind': 'sweep', 'url': url(port), 'ms': ms, 'stops': {'link': ['exhausted', ends]}, **({'readThrough': {'stop': reading, 'steps': 9}} if reading else {}), **more}


def row(port, ms=1000, cut=None, **more):
    return {'url': url(port), 'runtimeMs': ms, 'lists': {'links': ['a third party speaks']}, **({'cutShort': [{'reason': cut, 'kinds': ['links']}]} if cut else {}), **more}


def report(sweeps, not_made=()):
    body = base64.b64encode(json.dumps({'sweeps': sweeps, 'sweepsNotMade': list(not_made)}).encode()).decode()
    result = {'attachments': [{'name': 'other.json', 'body': 'bm90IGpzb24='}, {'name': ts.ATTACHMENT, 'body': body}]}
    return {'suites': [{'specs': [], 'suites': [{'specs': [{'tests': [{'results': [result]}]}]}]}]}


GIVEN_UP = {'kind': 'sweep-skipped', 'url': url(18103), 'reason': 'the sweeper gave no result within 960 s'}


class TheCounts(unittest.TestCase):
    def test_of_a_workers_records(self):
        found = ts.counts_of([record(18101, ends='deadline', reading='maxSteps'), record(18102, reading='deadline'), record(18104, ms=70000), record(18105, ms=59999),
                              record(18106, ms=70000, reading='wrap'), GIVEN_UP, {'kind': 'sweep-skipped', 'url': url(18107), 'reason': 'the sweep failed: boom'}, {'kind': 'speech'}])
        self.assertEqual(found, {'sweeps': 5, 'longest': 70.0, 'list on deadline': (1, [18101]), 'reading on deadline': (1, [18102]), 'old and long': (1, [18104]), 'given up': (1, [18103])})

    def test_of_a_report(self):
        found = ts.counts_of(report([row(18101, cut=ts.RAN_OUT), row(18102, cut='a key of the sweep failed'), row(18104, ms=60000), row(18105, readThrough={'stop': 'deadline', 'steps': 1})], [GIVEN_UP]))
        self.assertEqual(found, {'sweeps': 4, 'longest': 60.0, 'list on deadline': (1, [18101]), 'reading on deadline': (1, [18105]), 'old and long': (1, [18104]), 'given up': (1, [18103])})

    def test_the_reading_of_a_planned_sweep_counts(self):
        found = ts.counts_of([record(18101, reading='maxSteps', planned={'readThrough': {'stop': 'deadline', 'steps': 1}})])
        self.assertEqual(found['reading on deadline'], (1, [18101]))

    def test_a_list_of_a_planned_sweep_that_the_clock_ended_counts(self):
        found = ts.counts_of([record(18101, reading='maxSteps', planned={'walks': {'link': {'prevStop': 'budget', 'nextStop': 'deadline'}}})])
        self.assertEqual(found['list on deadline'], (1, [18101]))

    def test_a_replays_output_is_read_as_its_records_and_any_other_file_is_refused(self):
        self.assertEqual(ts.counts_of({'records': [record(18101, ends='deadline')], 'stats': {}})['list on deadline'], (1, [18101]))
        with self.assertRaises(ValueError): ts.counts_of({'workers': []})


class TheCommand(unittest.TestCase):
    def test_it_prints_a_line_of_counts_and_page_numbers_and_no_words_of_a_page(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'report.json')
            with open(path, 'w') as f: json.dump(report([row(18101, cut=ts.RAN_OUT)]), f)
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(ts.main([path]), 0)
        self.assertEqual(out.getvalue(), f'{path}: 1 sweeps; longest 1.0 s; lists ended on `deadline`: 1 (pages 18101); readings ended on `deadline`: 0; given up on by the drain: 0; no `readThrough`, 60 s or more: 0\n')


if __name__ == '__main__': unittest.main()
