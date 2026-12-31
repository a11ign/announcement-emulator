"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_times.py'   (from the repository root)

A11-1150: each page's last time, the expected end of a reading, its three slowest pages and `seed`. The back-test is over the times of a real reading, by port and seconds alone (fixtures/a11-1150)."""
import base64, contextlib, io, json, os, tempfile, unittest
from unittest import mock

import page_times as pt

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD, OTHER = '160.0.8195.19', '159.0.8154.6'


def address(port): return f'http://capture-host:{port}/'


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def read(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def spec(port, seconds, sweeps=()):
    """A corpus test of a Playwright report; `sweeps` are (trigger, started at s, ran for s)."""
    prediction = {'sweeps': [{'trigger': t, 'atMs': at * 1000, 'runtimeMs': ran * 1000} for t, at, ran in sweeps]}
    return {'title': f'keyboard walk of {address(port)}', 'tests': [{'results': [{'duration': seconds * 1000, 'attachments': [{'name': 'predicted-nvda-speech.json', 'body': base64.b64encode(json.dumps(prediction).encode()).decode()}]}]}]}


class Times(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.d = folder.name
        self.times = os.path.join(self.d, 'a', 'times.json')
        patched = mock.patch.object(pt, 'TIMES', self.times); patched.start(); self.addCleanup(patched.stop)

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): status = pt.main([str(a) for a in argv])
        return status, out.getvalue(), err.getvalue()

    def known(self, seconds, rest=None):
        write(self.times, {'builds': {BUILD: {address(port): s for port, s in seconds.items()}}, 'rest': rest or {}})


class Expected(Times):
    def test_the_pages_of_every_build_wait_together_and_an_unknown_one_counts_as_its_build_s_median(self):
        self.known({1: 100, 2: 60, 3: 50})
        found = pt.expected([address(p) for p in (1, 2, 3, 4)], [BUILD], 2, pt.load())
        self.assertEqual(found, (150, 1, 4))      # in turn 60 (the unknown), 100, 60, 50: one copy has 60 and 60, the other 100 and then 50
        self.assertEqual(pt.expected([address(p) for p in (1, 2, 3, 4)], [BUILD, OTHER], 2, pt.load()), (270, 2, 8))      # not 150 twice: no copy waits for a build to end

    def test_an_unknown_page_of_one_build_counts_as_that_build_s_median_and_not_the_other_s(self):
        write(self.times, {'builds': {BUILD: {address(1): 100}, OTHER: {address(1): 10}}, 'rest': {}})
        self.assertEqual(pt.expected([address(1)], [BUILD, OTHER], 1, pt.load()), (110, 0, 2))

    def test_with_no_time_of_any_page_there_is_none(self):
        self.assertIsNone(pt.expected([address(1)], [BUILD], 2, pt.load()))

    def test_the_line_adds_what_the_last_pass_took_beside_its_reading_and_keeps_the_seconds(self):
        self.known({1: 600, 2: 300}, rest={'full': 900, 'only': 60})
        pages, keep = os.path.join(self.d, 'pages.json'), os.path.join(self.d, 'expected')
        write(pages, {'sample': [{'address': address(p)} for p in (1, 2, 3)]})
        status, out, _ = self.run_main('say', 'full', '--pages', pages, '--copies', 2, '--keep', keep, BUILD)
        self.assertEqual(status, 0)
        self.assertIn('expected to take about 28 min', out)
        self.assertIn("(3 page reads on 2 copies, from each page's last time, 1 with none counted as the median; 15 min of it beside the reading)", out)
        with open(keep) as f: self.assertEqual(f.read(), '1650')

    def test_the_other_scope_s_rest_stands_in(self):
        self.assertEqual((pt.rest_of('only', {'rest': {'full': 7}}), pt.rest_of('full', {'rest': {}})), (7, 0))

    def test_with_no_page_timed_it_says_nothing_and_fails_so_that_the_time_a_page_is_said(self):
        pages = os.path.join(self.d, 'pages.json'); write(pages, [{'address': address(1)}])
        self.assertEqual(self.run_main('say', 'full', '--pages', pages, '--copies', 2, BUILD)[:2], (1, ''))


class BackTest(Times):
    """owner-17's Chromium 160 reading: 129 pages on 8 copies, which ran 71 minutes dealt by count."""
    def seconds(self):
        return read(os.path.join(HERE, 'fixtures', 'a11-1150', 'owner-17-160-page-seconds.json'))

    def test_from_a_queue_the_same_pages_take_52_minutes(self):
        times = self.seconds()
        self.known({int(port): s for port, s in times.items()})
        reading, unknown, reads = pt.expected([address(port) for port in times], [BUILD], 8, pt.load())
        self.assertEqual((unknown, reads), (0, 129))
        self.assertAlmostEqual(reading / 60, 52, delta=1)

    def test_dealt_by_count_as_they_were_the_slowest_copy_takes_the_70_minutes_that_were_seen(self):
        seconds = [self.seconds()[port] for port in sorted(self.seconds(), key=int)]      # the set's order
        start, longest = 0, 0
        for n in range(8):
            size = 129 // 8 + (n < 129 % 8)
            longest = max(longest, sum(seconds[start:start + size])); start += size
        self.assertAlmostEqual(longest / 60, 70, delta=1.5)


class Kept(Times):
    def queue(self, **pages):
        return {'copies': 2, 'firstStart': 100.0, 'lastEnd': 400.0, 'busy': 500.0,
                'pages': {name: {'address': address(port), 'state': state, 'seconds': s} for name, (port, state, s) in pages.items()}}

    def test_a_kept_reading_adds_the_times_of_the_pages_it_read_and_no_other(self):
        self.known({1: 5, 9: 9})
        pt.kept(self.queue(a=(1, 'kept', 70.0), b=(2, 'spoiled', None)), BUILD, True)
        self.assertEqual(read(self.times)['builds'][BUILD], {address(1): 70.0, address(9): 9})

    def test_a_reading_made_to_measure_copies_keeps_no_time(self):
        pt.kept(self.queue(a=(1, 'kept', 70.0)), BUILD, False)
        self.assertFalse(os.path.exists(self.times))

    def test_a_file_that_cannot_be_read_is_said_and_left(self):
        write(self.times, [1])
        err = io.StringIO()
        with contextlib.redirect_stderr(err): status = pt.kept(self.queue(a=(1, 'kept', 70.0)), BUILD, True)
        self.assertEqual((status, read(self.times)), (1, [1]))
        self.assertIn("this reading's times are not kept", err.getvalue())

    def test_the_rest_of_a_pass_is_its_time_less_its_queues_spans(self):
        queue, later = os.path.join(self.d, 'queue.json'), os.path.join(self.d, 'later.json')
        write(queue, self.queue()); write(later, {**self.queue(), 'firstStart': 400.0, 'lastEnd': 700.0})
        self.assertEqual(self.run_main('rest', 'only', '--seconds', 1000, queue, later)[0], 0)
        self.assertEqual(read(self.times)['rest'], {'only': 400})

    def test_the_rest_of_a_pass_counts_once_the_time_that_two_queues_were_read_over(self):
        first, second = os.path.join(self.d, 'queue-1.json'), os.path.join(self.d, 'queue-2.json')
        write(first, self.queue()); write(second, {**self.queue(), 'firstStart': 200.0, 'lastEnd': 600.0})
        self.assertEqual(self.run_main('rest', 'only', '--seconds', 1000, first, second)[0], 0)
        self.assertEqual(read(self.times)['rest'], {'only': 500})      # 100 s to 600 s were read over

    def test_pass_json_gets_what_was_expected_and_idle(self):
        saved = os.path.join(self.d, 'pass.json'); write(saved, {'wallSeconds': 5})
        self.run_main('note', saved, '--expected', 90, '--idle', f'{BUILD}=12.5')
        self.assertEqual(read(saved), {'wallSeconds': 5, 'expectedSeconds': 90, 'idleCopyMinutes': {BUILD: 12.5}})


class Slowest(Times):
    def test_the_three_slowest_by_port_with_each_sweep_s_own_time_and_the_rest_that_neither_covers(self):
        report = {'suites': [{'specs': [spec(1, 100, [('load', 2, 30), ('asked', 10, 50)]), spec(2, 500, [('load', 2, 100), ('asked', 150, 300)]), spec(3, 10), spec(4, 50)]}]}
        self.assertEqual(pt.slowest(report, BUILD), [
            f'slowest in {BUILD}:',
            "  2: 500 s: 2 s before the lists, 100 s the load's lists, 300 s the second reading of the lists, 98 s the rest (Tab walk, Escape, typing)",
            "  1: 100 s: 2 s before the lists, 30 s the load's lists, 50 s the second reading of the lists, 40 s the rest (Tab walk, Escape, typing)",
            "  4: 50 s: 0 s before the lists, 0 s the load's lists, 0 s the second reading of the lists, 50 s the rest (Tab walk, Escape, typing)"])


class Seed(Times):
    def test_a_kept_reading_gives_each_page_the_time_of_its_test_and_the_pass_what_it_took_beside_reading(self):
        readings = os.path.join(self.d, 'pass-7')
        write(os.path.join(readings, BUILD, 'report.json'), {'suites': [{'specs': [spec(1, 70), spec(2, 30)]}]})
        write(os.path.join(readings, BUILD, 'times.json'), {'startedAt': '2026-12-29T23:00:00Z', 'finishedAt': '2026-12-29T23:10:00Z'})
        saved = os.path.join(self.d, 'pass.json'); write(saved, {'wallSeconds': 1000})
        self.assertEqual(self.run_main('seed', readings, '--pass-json', saved)[0], 0)
        self.assertEqual(read(self.times), {'builds': {BUILD: {address(1): 70, address(2): 30}}, 'rest': {'full': 400}})

    def test_two_builds_read_side_by_side_take_the_time_they_cover(self):
        readings = os.path.join(self.d, 'pass-8')
        for build, ended in ((BUILD, '23:10:00'), (OTHER, '23:08:00')):
            write(os.path.join(readings, build, 'report.json'), {'suites': [{'specs': [spec(1, 70)]}]})
            write(os.path.join(readings, build, 'times.json'), {'startedAt': '2026-12-29T23:00:00Z', 'finishedAt': f'2026-12-29T{ended}Z'})
        saved = os.path.join(self.d, 'pass.json'); write(saved, {'wallSeconds': 1000})
        self.assertEqual(self.run_main('seed', readings, '--pass-json', saved)[0], 0)
        self.assertEqual(read(self.times)['rest'], {'full': 400})

    def test_a_folder_with_no_report_is_refused(self):
        self.assertEqual(self.run_main('seed', self.d)[0], 2)


if __name__ == '__main__': unittest.main()
