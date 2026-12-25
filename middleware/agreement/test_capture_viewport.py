"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-644: the viewport a page's fleet records say it was captured in, and where it is put."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_fleet
import capture_viewport as cv
import measure
import round2_records as records

PAGE = 'http://capture-host:18100/'


def record(width, height, status=200):
    return {'status': status, 'capture': {'environment': {'windowSize': '1920x1080', 'innerWidth': width, 'innerHeight': height, 'devicePixelRatio': 1}}}


class ViewportOf(unittest.TestCase):
    def test_the_viewport_two_records_agree_on(self):
        self.assertEqual(cv.viewport_of([record(1920, 1009), record(1920, 1009)]), {'width': 1920, 'height': 1009})

    def test_the_one_recorded_most_often_and_a_tie_goes_to_the_first_pass(self):
        self.assertEqual(cv.viewport_of([record(1000, 676), record(1008, 729), record(1008, 729)]), {'width': 1008, 'height': 729})
        self.assertEqual(cv.viewport_of([record(1000, 676), record(1008, 729)]), {'width': 1000, 'height': 676})
        self.assertEqual(cv.viewport_of([record(1008, 729), record(1000, 676)]), {'width': 1008, 'height': 729})

    def test_a_record_with_none_does_not_count_and_a_page_with_none_has_none(self):
        self.assertEqual(cv.viewport_of([{'status': 500, 'capture': {'error': 'no page'}}, record(1920, 1009)]), {'width': 1920, 'height': 1009})
        self.assertEqual(cv.viewport_of([{'status': 200, 'capture': {'environment': {}}}, {'status': 200}, {'capture': None}]), None)
        self.assertEqual(cv.viewport_of([]), None)

    def test_a_size_that_is_not_a_whole_number_above_0_is_not_a_viewport(self):
        for bad in ((0, 600), (800, 0), (-1, 5), (1.5, 2), ('1920', '1009'), (None, 7), (True, True)):
            self.assertEqual(cv.viewport_of([record(*bad)]), None, bad)


class Pages(unittest.TestCase):
    def test_a_page_is_given_its_records_viewport_and_one_with_none_is_left_as_it_is(self):
        pages = {'rule': 'x', 'sample': [{'address': 'a', 'round': 'one'}, {'address': 'b', 'viewport': {'width': 5, 'height': 6}}, {'address': 'c'}]}
        found = cv.with_box_state(pages, lambda p: {'a': [record(1920, 1009)], 'b': [], 'c': [record(1000, 676)]}[p['address']])
        self.assertEqual(found['sample'], [{'address': 'a', 'round': 'one', 'viewport': {'width': 1920, 'height': 1009}}, {'address': 'b', 'viewport': {'width': 5, 'height': 6}}, {'address': 'c', 'viewport': {'width': 1000, 'height': 676}}])
        self.assertEqual(found['rule'], 'x')
        self.assertNotIn('viewport', pages['sample'][0], 'the pages file given is not changed')


def walked(reloaded, scroll_y):
    marks = [{'event': 'sweepPageExtent', 'after': {'scrollY': scroll_y}}, {'event': 'walkStartReload', 'reloaded': reloaded}]
    return {'status': 200, 'capture': {'environment': {'innerWidth': 1904, 'innerHeight': 1041}, 'diagnostics': marks}}


class WalkStartOf(unittest.TestCase):
    """A11-971: where the box's Tab walk started from."""

    def test_a_page_both_passes_loaded_again_is_at_the_top(self):
        self.assertEqual(cv.walk_start_of([walked(True, 655), walked(True, 0)]), {'reloaded': True, 'scrollY': 0})

    def test_a_page_not_loaded_again_is_where_the_sweeps_left_it(self):
        self.assertEqual(cv.walk_start_of([walked(False, 7879), walked(False, 7879)]), {'reloaded': False, 'scrollY': 7879})

    def test_there_is_none_where_the_passes_differ_say_nothing_or_one_is_missing(self):
        for records_ in ([walked(False, 7879), walked(True, 7879)], [walked(False, 1), walked(False, 2)], [walked(True, 0), record(1904, 1041)],
                         [record(1904, 1041), record(1904, 1041)], [walked(True, 0)], [walked(False, None), walked(False, None)], []):
            self.assertIsNone(cv.walk_start_of(records_), records_)

    def test_it_is_put_on_the_page_beside_the_viewport(self):
        found = cv.with_box_state({'sample': [{'address': 'a'}, {'address': 'b'}]}, lambda p: [walked(True, 0), walked(True, 0)] if p['address'] == 'a' else [walked(True, 0), walked(False, 0)])
        viewport = {'width': 1904, 'height': 1041}
        self.assertEqual(found['sample'], [{'address': 'a', 'viewport': viewport, 'walkStart': {'reloaded': True, 'scrollY': 0}}, {'address': 'b', 'viewport': viewport}])


class ListsOfAPageLoadedAgain(unittest.TestCase):
    def test_the_lists_scored_are_those_of_the_first_load(self):
        def sweep(at_ms, link): return {'trigger': 'load', 'url': PAGE, 'atMs': at_ms, 'census': {'link': 1}, 'lists': {'link': link}}
        self.assertEqual(measure.chosen_sweep({'sweeps': [sweep(1, ['first load']), sweep(9, ['loaded again'])]})['lists'], {'link': ['first load']})


class Sources(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name

    def records_dir(self, name, sizes):
        folder = os.path.join(self.root, name); os.makedirs(os.path.join(folder, records.PENDING))
        names = capture_fleet_names(PAGE)
        for file, size in zip(names, sizes):
            with open(os.path.join(folder, file), 'w') as f: json.dump(record(*size), f)
        with open(os.path.join(folder, records.PENDING, 'fj-20261217T000000Z-abc123.json'), 'w') as f:
            json.dump({'job': 'fj-20261217T000000Z-abc123', 'submittedAt': '2026-12-17T00:00:00Z', 'names': {PAGE: dict(zip('12', names))}}, f)
        return folder

    def test_the_records_of_a_collected_job_are_read_by_the_page_s_address(self):
        folder = self.records_dir('records', [(1920, 1009), (1920, 1009)])
        self.assertEqual(cv.viewport_of(cv.records_in_dir(folder)({'url': PAGE, 'address': PAGE})), {'width': 1920, 'height': 1009})
        self.assertEqual(cv.records_in_dir(folder)({'address': 'http://capture-host:18199/'}), [])

    def test_the_records_of_a_committed_round_are_read_from_its_archive_and_a_round_with_none_gives_none(self):
        round_dir = os.path.join(self.root, 'round'); os.makedirs(round_dir)
        with open(os.path.join(round_dir, records.PAGES), 'w') as f: json.dump({'sample': [{'url': PAGE, 'address': PAGE}]}, f)
        self.assertEqual(cv.records_in_round(round_dir)({'address': PAGE}), [])
        records.pack(self.records_dir('records', [(1000, 676), (1000, 676)]), round_dir)
        self.assertEqual(cv.viewport_of(cv.records_in_round(round_dir)({'url': PAGE, 'address': PAGE})), {'width': 1000, 'height': 676})

    def test_the_command_writes_the_pages_file_with_the_viewports_and_says_how_many(self):
        folder = self.records_dir('records', [(1920, 1009), (1920, 1009)])
        pages = os.path.join(self.root, 'pages.json'); out = os.path.join(self.root, 'out', 'pages.json')
        with open(pages, 'w') as f: json.dump({'sample': [{'url': PAGE, 'address': PAGE}, {'url': 'http://capture-host:18199/', 'address': 'http://capture-host:18199/'}]}, f)
        done = subprocess.run([sys.executable, os.path.join(HERE, 'capture_viewport.py'), 'pages', pages, folder, out], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), '1 of 2 pages have a recorded viewport')
        with open(out) as f: self.assertEqual([p.get('viewport') for p in json.load(f)['sample']], [{'width': 1920, 'height': 1009}, None])


def capture_fleet_names(address): return records.names_of(address)


if __name__ == '__main__': unittest.main()
