"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-644: the viewport a page's fleet records say it was captured in, and where it is put."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_fleet
import capture_viewport as cv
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
        found = cv.with_viewports(pages, lambda p: {'a': [record(1920, 1009)], 'b': [], 'c': [record(1000, 676)]}[p['address']])
        self.assertEqual(found['sample'], [{'address': 'a', 'round': 'one', 'viewport': {'width': 1920, 'height': 1009}}, {'address': 'b', 'viewport': {'width': 5, 'height': 6}}, {'address': 'c', 'viewport': {'width': 1000, 'height': 676}}])
        self.assertEqual(found['rule'], 'x')
        self.assertNotIn('viewport', pages['sample'][0], 'the pages file given is not changed')


def walked(reloaded, scroll_y):
    marks = [{'event': 'sweepPageExtent', 'after': {'scrollY': scroll_y}}, {'event': 'walkStartReload', 'reloaded': reloaded}]
    return {'status': 200, 'capture': {'environment': {'innerWidth': 1904, 'innerHeight': 1041}, 'diagnostics': marks}}


def timed(tabs=(11_000, 11_500, 12_100), reloaded=False, extra=()):
    """A record whose page loaded at 1,000 ms of its marks' clock, and again at 20,000 where the box loaded it again before Escape."""
    marks = [{'event': 'pageSettled', 'atMs': 1500, 'waitedMs': 500}, {'event': 'sweep', 'type': 'heading', 'atMs': 5030, 'prevMs': 20, 'nextMs': 10}, {'event': 'sweep', 'type': 'link', 'atMs': 9030, 'prevMs': 20, 'nextMs': 10},
             {'event': 'walkPresses', 'atMs': 13_000, 'walkEndedAtMs': 1_013_000, 'pressTimes': [t + 1_000_000 for t in tabs]}]
    if reloaded: marks.append({'event': 'pageSettled', 'atMs': 20_500, 'waitedMs': 500})
    marks += [{'event': 'keyboardReturn', 'atMs': 21_000, 'reload': {'reloaded': reloaded}}, {'event': 'dialogEscape', 'atMs': 23_000}, {'event': 'typingLanding', 'atMs': 24_000}, {'event': 'typedFeedback', 'atMs': 28_000},
              {'event': 'ownNvdaRecord', 'atMs': 29_000, 'steps': [{'key': 'escape', 'sentAtEpochMs': 1_021_900}, {'key': 'nvda+t', 'sentAtEpochMs': 1_025_000}, {'key': 'typed', 'sentAtEpochMs': 1_026_500}]}, *extra]
    return {'status': 200, 'capture': {'diagnostics': marks}}


class Moments(unittest.TestCase):
    """A11-1230: the page's age at each step of the box's walk."""

    def test_each_step_is_at_the_pages_age_since_its_latest_load(self):
        self.assertEqual(cv.recorded_moments(timed()), {'lists': 4000, 'tabs': [10_000, 10_500, 11_100], 'tabGap': 550, 'escape': 20_900, 'typing': 25_500})
        self.assertEqual(cv.recorded_moments(timed(reloaded=True)), {'lists': 4000, 'tabs': [10_000, 10_500, 11_100], 'tabGap': 550, 'escape': 1900, 'typing': 6500, 'reloadedBeforeEscape': True})

    def test_a_record_with_no_capture_has_none(self):
        self.assertEqual([cv.recorded_moments(r) for r in (None, {}, {'capture': {'error': 'no page'}})], [None, None, None])

    def test_the_pages_file_holds_the_first_captures(self):
        found = cv.with_viewports({'sample': [{'address': 'a'}]}, lambda p: [timed(), timed(tabs=(12_000, 12_500))])
        self.assertEqual(found['sample'][0]['moments']['tabs'], [10_000, 10_500, 11_100])

    def test_the_tabs_of_a_load_the_walk_here_does_not_make_are_left_out(self):
        loaded = timed(extra=[{'event': 'walkStartReload', 'atMs': 9500, 'reloaded': True}])
        kept = timed(extra=[{'event': 'walkStartReload', 'atMs': 9500, 'reloaded': False}])
        moments = lambda records: cv.with_viewports({'sample': [{'address': 'a'}]}, lambda p: records)['sample'][0]['moments']
        self.assertEqual(sorted(moments([loaded, kept])), ['escape', 'lists', 'typing'])
        self.assertIn('tabs', moments([loaded, loaded]))
        self.assertIn('tabs', moments([kept, loaded]))

    def test_a_step_with_no_time_gets_the_median_of_the_pages_that_loaded_alike(self):
        bare = {'status': 200, 'capture': {'diagnostics': [{'event': 'pageSettled', 'atMs': 1500, 'waitedMs': 500}]}}
        again = {'status': 200, 'capture': {'diagnostics': [{'event': 'pageSettled', 'atMs': 1500, 'waitedMs': 500}, {'event': 'keyboardReturn', 'atMs': 2000, 'reload': {'reloaded': True}}]}}
        of_page = {'kept': [timed()], 'again': [timed(tabs=(13_000, 13_100), reloaded=True)], 'bare': [bare], 'reloaded': [again], 'none': []}
        found = {p['address']: p.get('moments') for p in cv.with_viewports({'sample': [{'address': a} for a in of_page]}, lambda p: of_page[p['address']])['sample']}
        self.assertEqual(found['bare'], {'lists': 4000, 'tabs': [11_000], 'tabGap': 325, 'escape': 20_900, 'typing': 25_500})
        self.assertEqual(found['reloaded'], {'lists': 4000, 'tabs': [11_000], 'tabGap': 325, 'escape': 1900, 'typing': 6500, 'reloadedBeforeEscape': True})
        self.assertIsNone(found['none'])


class WalkStartOf(unittest.TestCase):
    """A11-971: where the box's Tab walk started from."""

    def test_a_page_one_pass_loaded_again_says_so_and_is_not_loaded_again(self):
        self.assertEqual(cv.walk_start_of([walked(False, 0), walked(True, 655)]), {'scrollY': 0, 'reloaded': True})
        self.assertEqual(cv.walk_start_of([walked(False, 0)] * 2), {'scrollY': 0})

    def test_a_page_both_passes_loaded_again_is_at_the_top_and_is_loaded_again_a_feed_or_not(self):
        self.assertEqual(cv.walk_start_of([walked(True, 655), walked(True, 0)]), {'scrollY': 0, 'reloaded': True, 'loadAgain': True})

    def test_a_page_not_loaded_again_is_where_the_sweeps_left_it(self):
        self.assertEqual(cv.walk_start_of([walked(False, 7879), walked(False, 7879)]), {'scrollY': 7879})

    def test_there_is_none_where_the_passes_differ_say_nothing_or_one_is_missing(self):
        for records_ in ([walked(False, 7879), walked(True, 7879)], [walked(False, 1), walked(False, 2)], [walked(True, 0), record(1904, 1041)],
                         [record(1904, 1041), record(1904, 1041)], [walked(True, 0)], [walked(False, None), walked(False, None)], []):
            self.assertIsNone(cv.walk_start_of(records_), records_)

    def test_it_is_put_on_the_page_beside_the_viewport(self):
        found = cv.with_viewports({'sample': [{'address': 'a'}, {'address': 'b'}]}, lambda p: [walked(False, 5), walked(False, 5)] if p['address'] == 'a' else [walked(False, 5), walked(False, 6)])
        viewport = {'width': 1904, 'height': 1041}
        self.assertEqual(found['sample'], [{'address': 'a', 'viewport': viewport, 'walkStart': {'scrollY': 5}}, {'address': 'b', 'viewport': viewport}])


def probed(context=None, reveal=None, after=False, reloaded=False, scroll_y=1409):
    """A record whose probes left these marks, before its walk, or `after` it."""
    probes = [mark for mark in ({'event': 'focusContext', **context} if context is not None else None, {'event': 'focusReveal', **reveal} if reveal is not None else None) if mark]
    walk = [{'event': 'focusOrder'}]
    marks = [{'event': 'sweepPageExtent', 'after': {'scrollY': scroll_y}}, *(walk + probes if after else probes + walk), {'event': 'walkStartReload', 'reloaded': reloaded}]
    return {'status': 200, 'capture': {'diagnostics': marks}}


class EarlierTabs(unittest.TestCase):
    """A11-1173: the box's probes pressed Tab between its sweeps and its walk."""

    def start(self, *records_): return cv.walk_start_of(list(records_ if len(records_) > 1 else records_ * 2))

    def test_probes_before_the_walk_give_their_counts_in_order(self):
        self.assertEqual(self.start(probed({'focused': True, 'stops': 8}, {'tabs': 3})), {'scrollY': 1409, 'earlierTabs': [8, 3]})

    def test_a_probe_that_broke_off_had_pressed_one_tab_more_than_its_stops(self):
        for stops, tabs in ((0, 1), (7, 8), (8, 8)):
            self.assertEqual(self.start(probed({'focused': True, 'stops': stops}))['earlierTabs'], [tabs], stops)

    def test_probes_after_the_walk_give_none(self):
        self.assertEqual(self.start(probed({'stops': 8}, {'tabs': 8}, after=True)), {'scrollY': 1409})

    def test_a_record_with_no_walk_gives_none(self):
        record_ = probed({'stops': 8}, {'tabs': 8})
        record_['capture']['diagnostics'] = [m for m in record_['capture']['diagnostics'] if m['event'] != 'focusOrder']
        self.assertEqual(self.start(record_), {'scrollY': 1409})

    def test_a_null_or_0_count_gives_none(self):
        self.assertEqual(self.start(probed({'skipped': 'deadline'}, {'tabs': 0})), {'scrollY': 1409})
        self.assertEqual(self.start(probed({'focused': False}, {'tabs': None})), {'scrollY': 1409})
        self.assertEqual(self.start(probed(reveal={'tabs': 8}))['earlierTabs'], [8])

    def test_a_reloaded_page_gives_none(self):
        self.assertEqual(self.start(probed({'stops': 8}, reloaded=True)), {'scrollY': 0, 'reloaded': True, 'loadAgain': True})
        self.assertEqual(self.start(probed({'stops': 8}, scroll_y=0), probed({'stops': 8}, scroll_y=0, reloaded=True)), {'scrollY': 0, 'reloaded': True})

    def test_passes_whose_counts_differ_keep_scroll_y_alone(self):
        self.assertEqual(self.start(probed({'stops': 8}, {'tabs': 8}), probed({'stops': 8}, {'tabs': 7})), {'scrollY': 1409})
        self.assertEqual(self.start(probed(), probed({'stops': 8})), {'scrollY': 1409})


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
