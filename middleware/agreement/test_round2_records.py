"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

round2_records.py on records, figures and runs made up for the purpose, and, once round 2's results are committed, on those."""
import base64, json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import round2_records as r2

ROUND = os.path.join(HERE, '..', 'results', 'agreement-round-2')
A, B = 'https://a.example/', 'https://b.example/'
JOB = 'fj-20261214T000000Z-abc123'


def record(**capture): return {'capturedAt': '2026-12-14T00:00:00.000Z', 'worker': 'a11y-worker-6', 'status': 200, 'capture': {'environment': {'browserVersion': '156.0.4314.42', 'windowsBuild': '26300.9711'}, **capture}}


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.root = d.name
        self.records, self.round = os.path.join(d.name, 'records'), os.path.join(d.name, 'round')
        os.makedirs(os.path.join(self.records, r2.PENDING)); os.makedirs(self.round)
        self.write(os.path.join(self.round, r2.PAGES), {'sample': [{'url': A}, {'url': B}]})
        for address in (A, B):
            for name in r2.names_of(address): self.write(os.path.join(self.records, name), record())
        names = {address: {str(k + 1): name for k, name in enumerate(r2.names_of(address))} for address in (A, B)}
        self.write(os.path.join(self.records, r2.PENDING, JOB + '.json'), {'job': JOB, 'label': 'A11-584', 'submittedAt': '2026-12-14T00:00:00Z', 'names': names})

    def write(self, path, value):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as f: json.dump(value, f)

    def bytes_of(self, name):
        with open(os.path.join(self.round, name), 'rb') as f: return f.read()


class Pack(Base):
    def test_two_packs_of_the_same_records_are_the_same_bytes(self):
        r2.pack(self.records, self.round)
        first = self.bytes_of(r2.ARCHIVE)
        os.utime(os.path.join(self.records, r2.names_of(A)[0]), (1, 1))
        r2.pack(self.records, self.round)
        self.assertEqual(self.bytes_of(r2.ARCHIVE), first)

    def test_only_the_records_of_the_rounds_pages_are_packed_with_the_job_that_wrote_them(self):
        self.write(os.path.join(self.records, 'other-page.f1.json'), record())
        r2.pack(self.records, self.round)
        names = [line.split()[1] for line in self.bytes_of(r2.MANIFEST).decode().splitlines()]
        self.assertEqual(names, [*sorted([*r2.names_of(A), *r2.names_of(B)]), r2.ARCHIVE])
        self.assertEqual([job['job'] for job in json.loads(self.bytes_of(r2.JOBS))['jobs']], [JOB])

    def test_an_unpack_passes_sha256sum_and_gives_the_records_back(self):
        r2.pack(self.records, self.round)
        out = os.path.join(self.root, 'out')
        r2.unpack(self.round, out)
        done = subprocess.run(['sha256sum', '-c', os.path.abspath(os.path.join(self.round, r2.MANIFEST))], cwd=out, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for name in r2.names_of(A):
            with open(os.path.join(out, name), 'rb') as got, open(os.path.join(self.records, name), 'rb') as was: self.assertEqual(got.read(), was.read())

    def test_an_archive_that_is_not_the_manifests_is_not_unpacked(self):
        r2.pack(self.records, self.round)
        with open(os.path.join(self.round, r2.ARCHIVE), 'ab') as f: f.write(b'x')
        with self.assertRaisesRegex(SystemExit, 'not the one'): r2.unpack(self.round, os.path.join(self.root, 'out'))
        self.assertFalse(os.path.exists(os.path.join(self.root, 'out')))

    def refused(self, **capture):
        self.write(os.path.join(self.records, r2.names_of(B)[1]), record(**capture))
        with self.assertRaises(SystemExit) as raised: r2.pack(self.records, self.round)
        self.assertFalse(os.path.exists(os.path.join(self.round, r2.ARCHIVE)))
        return str(raised.exception)

    def test_a_record_with_an_address_is_refused_and_named(self):
        said = self.refused(log=['served from 192.168.1.172.'])
        self.assertIn(r2.names_of(B)[1], said); self.assertIn('IPv4', said)

    def test_a_record_with_a_users_folder_is_refused(self):
        self.assertIn("user's folder", self.refused(log=['C:\\Users\\someone\\AppData']))

    def test_a_record_with_a_key_named_like_a_secret_is_refused(self):
        self.assertIn('githubToken', self.refused(environment={'githubToken': 'x'}))

    def test_a_browser_version_and_a_windows_build_are_not_addresses(self):
        self.assertEqual(r2.refusals('r', json.dumps(record(log=['Edge 156.0.4314.42 on 10.0.26300.9711, NVDA 2026.1.1']))), [])


def told(state): return {'state': state, 'how': 'speech', 'evidence': state}


class Banner(Base):
    def figure(self, reading, fleet, passive):
        self.write(os.path.join(self.round, 'held-out', '160.0.0.0', reading, 'misses.json'), {'status': {A: {'status': 'comparable', 'bannerState': {'fleet': fleet, 'passive': passive}}}, 'misses': []})

    def test_every_fleet_record_and_passive_run_has_a_row_with_the_records_left_open(self):
        self.write(os.path.join(self.records, r2.names_of(A)[0]), record(observed={'focusOrder': {'leftOpen': ['Menu, button, expanded']}}))
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', [told('none'), told('none')], [told('none'), told('open')])
        self.figure('devtools-macos', [told('dismissed'), told('none')], [told('none'), None])
        r2.banner(self.round)
        rows = [(r['reading'], r['run'], r['state'], r.get('leftOpen')) for r in json.loads(self.bytes_of(r2.BANNERS))['rows'] if r['address'] == A]
        self.assertEqual(rows, [('fleet', 1, 'dismissed', ['Menu, button, expanded']), ('fleet', 2, 'none', None), ('devtools-linux', 1, 'none', None), ('devtools-linux', 2, 'open', None), ('devtools-macos', 1, 'none', None)])


def predicted(lost=(), stops=0, lists=None, sweep='load'):
    speech = [{'cause': 'focus', 'text': f'stop {i}, link'} for i in range(stops)]
    sweeps = [{'trigger': sweep, 'census': {'link': 1}, 'lists': lists or {}}] if sweep else []
    return {'predictedSpeech': speech, 'sweeps': sweeps, 'lostEvents': list(lost)}


def spec(address, prediction, status='passed'):
    body = base64.b64encode(json.dumps(prediction).encode()).decode()
    return {'title': f'keyboard walk of {address}', 'tests': [{'results': [{'status': status, 'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}


class Runs(Base):
    def entry(self, *specs, workers=({},), **run):
        folder = os.path.join(self.root, 'linux', 'held-out', '160.0.0.0', 'devtools-1')
        self.write(os.path.join(folder, 'report.json'), {'config': {'version': '1.66.0'}, 'suites': [{'specs': list(specs)}]})
        self.write(os.path.join(folder, 'run.json'), {'tests': len(specs), 'wallMs': 5, **run, 'workers': [{'startup': {'chromium': '160.0.0.0', 'treeSource': 'devtools', 'agreement': 'not measured'}, **w} for w in workers]})
        self.write(os.path.join(folder, 'times.json'), {'reading': 'devtools-linux', 'set': 'held-out', 'chromium': '160.0.0.0', 'run': 1, 'startedAt': 's', 'finishedAt': 'f'})
        r2.runs(self.round, [('linux', os.path.join(self.root, 'linux'))])
        return json.loads(self.bytes_of(r2.RUNS))['linux/held-out/160.0.0.0/devtools-1']

    def test_a_run_says_what_it_lost_by_cause_and_by_page(self):
        got = self.entry(spec(A, predicted(lost=[{'cause': 'no-tree', 'count': 2}, {'cause': 'no-node', 'count': 1}])), lostEvents=4)
        self.assertEqual(got['lostEvents'], {'total': 4, 'byCause': {'no-tree': 2, 'no-node': 1}, 'pages': {A: 3}})
        self.assertEqual((got['playwright'], got['where'], got['workers'][0]['chromium']), ('1.66.0', 'linux', '160.0.0.0'))

    def test_a_run_says_which_pages_have_no_load_sweep_or_an_empty_one(self):
        c, d = 'https://c.example/', 'https://d.example/'
        got = self.entry(spec(A, predicted(sweep=None)), spec(B, predicted(lists={'links': []})), spec(c, predicted(lists={'links': ['Home, link']})), spec(d, predicted(sweep='dialog', lists={'links': ['Close, link']})),
                         workers=({'skippedSweeps': 2}, {'skippedSweeps': 1}))
        self.assertEqual(got['sweeps'], {'skipped': 3, 'noSweep': [A, d], 'emptyLoad': [B]})      # measure.py reads the load sweep and no other

    def test_a_run_says_how_long_each_walk_was_and_which_tests_did_not_finish(self):
        got = self.entry(spec(A, predicted(stops=2)), spec(B, predicted(stops=1), status='timedOut'))
        self.assertEqual((got['stops'], got['unfinished']), ({A: 2, B: 1}, [B]))


def miss(address, channel, i, cause='no counterpart'): return {'address': address, 'channel': channel, 'i': i, 'cause': cause, 'expected': f'{channel} {i}', 'predicted': None}


class Causes(Base):
    def test_the_misses_are_grouped_by_what_the_run_did_on_the_page_and_page_state_is_left_apart(self):
        c = 'https://c.example/'
        for address in (A, B): self.write(os.path.join(self.records, r2.names_of(address)[0]), record(structure={}, interaction={'focusOrder': ['a stop'] * 6}))
        r2.pack(self.records, self.round)
        misses = [miss(A, 'links', 0), miss(A, 'headings', 1), miss(B, 'links', 0), miss(c, 'links', 0), miss(c, 'links', 9, 'page state'),
                  miss(A, 'stops', 3), miss(A, 'stops', 5),      # the fleet's stop 4 was matched: only 5 is past the end
                  miss(B, 'stops', 4, 'unexplained'), miss(B, 'stops', 5)]
        for reading in ('devtools-linux', 'devtools-ubuntu-ci'):
            self.write(os.path.join(self.round, 'held-out', '160.0.0.0', reading, 'misses.json'), {'status': {}, 'misses': misses})
        self.write(os.path.join(self.round, r2.RUNS), {'linux/held-out/160.0.0.0/devtools-1': {'reading': 'devtools-linux', 'chromium': '160.0.0.0', 'run': 1,
                   'sweeps': {'skipped': 1, 'noSweep': [A], 'emptyLoad': [B]}, 'stops': {A: 3, B: 3}, 'unfinished': [B]}})
        got = r2.causes(self.round)
        self.assertEqual({g['group']: g['count'] for g in got['groups']},
                         {r2.NO_SWEEP: 2, r2.EMPTY_SWEEP: 1, r2.PAST_FINISHED: 1, r2.PAST_UNFINISHED: 1, 'no counterpart, links': 1, 'no counterpart, stops': 1, 'unexplained, stops': 1})
        self.assertEqual(got['groups'][0]['group'], r2.NO_SWEEP)      # the largest first
        self.assertEqual((got['misses'], got['pageState']), (8, 1))      # the control (ubuntu-ci) is not a listed reading
        self.assertEqual(got['groups'][0]['pages'], {A: 2})
        self.assertIn(f'    2  25.0%  {r2.NO_SWEEP}', r2.causes_text(got))

    def causes_of_a_walk(self, walk, missed, passive_stops, page=None):
        """The groups of `missed` stops (indexes) of page A, whose first capture walked `walk`, and whose first run predicted `passive_stops` stops. `page` is A's status in the figure."""
        self.write(os.path.join(self.records, r2.names_of(A)[0]), record(structure={}, interaction={'focusOrder': walk}))
        r2.pack(self.records, self.round)
        self.write(os.path.join(self.round, 'held-out', '160.0.0.0', 'devtools-linux', 'misses.json'), {'status': {A: page or {}}, 'misses': [miss(A, 'stops', i) for i in missed]})
        self.write(os.path.join(self.round, r2.RUNS), {'linux/held-out/160.0.0.0/devtools-1': {'reading': 'devtools-linux', 'chromium': '160.0.0.0', 'run': 1,
                   'sweeps': {'skipped': 0, 'noSweep': [], 'emptyLoad': []}, 'stops': {A: passive_stops}, 'unfinished': []}})
        return {g['group']: g['count'] for g in r2.causes(self.round)['groups']}

    LAP_RULE = {'outOfFigure': {'outside-page': 0, 'second-lap': 3}}      # what measure.py writes for a page whose walk it cut
    WENT_ROUND = ['s0', 's1', 's2', 's3', 's4', 's0', 's1', 's2']

    def test_the_end_of_a_walk_that_went_round_is_past_the_predicted_walk_and_its_second_lap_was_never_a_miss(self):
        # A11-610: the figure scored the first lap (stops 0 to 4); the three stops after it are not misses, so the run of missed stops ends at the lap's last
        self.assertEqual(self.causes_of_a_walk(self.WENT_ROUND, [3, 4], passive_stops=3, page=self.LAP_RULE), {r2.PAST_FINISHED: 2})

    def test_a_figure_that_scored_the_second_lap_counts_its_misses_as_past_the_end_as_it_did(self):
        self.assertEqual(self.causes_of_a_walk(self.WENT_ROUND, [3, 4, 5, 6, 7], passive_stops=3), {r2.PAST_FINISHED: 5})

    def test_a_figure_that_scored_the_second_lap_and_matched_its_end_has_no_stop_past_the_predicted_walk(self):
        # round two's rule: the last stops matched, so a run of misses in the first lap does not reach the end
        self.assertEqual(self.causes_of_a_walk(self.WENT_ROUND, [3, 4], passive_stops=3), {'no counterpart, stops': 2})

    def test_a_stop_is_counted_among_the_stops_scored_and_not_the_browsers(self):
        # stops 2 to 4 are Edge's toolbar: page stop number 2 is the record's 5, and the walk predicted 3 stops
        walk = ['s0', 's1', 'Search tabs, button, focused, collapsed', 'New Tab, button, focused, New tab (Ctrl plus T), Ctrl plus, T', 'Settings and more (Alt plus F), button, focused', 's2', 's3', 's0', 's1', 's2']
        page = {'outOfFigure': {'outside-page': 3, 'second-lap': 3}}
        self.assertEqual(self.causes_of_a_walk(walk, [5], passive_stops=3, page=page), {'no counterpart, stops': 1})
        self.assertEqual(self.causes_of_a_walk(walk, [5, 6], passive_stops=2, page=page), {r2.PAST_FINISHED: 2})

    def test_a_stop_not_reached_is_not_counted_among_the_stops_scored(self):
        # A11-608: the test did not finish. Its prediction reached stops 0 to 2 of the lap (0 to 4), whose last two were never scored
        page = {'outOfFigure': {'outside-page': 0, 'second-lap': 3, 'not-reached': 2}, 'finished': False, 'notReachedFrom': 3}
        self.assertEqual(self.causes_of_a_walk(self.WENT_ROUND, [1, 2], passive_stops=2, page=page), {'no counterpart, stops': 1, r2.PAST_FINISHED: 1})
        # the same page with no stop cut (only its field and typed units were not reached) is grouped as a finished figure of the lap is: the lap's last stop is where the run of misses ends
        self.assertEqual(self.causes_of_a_walk(self.WENT_ROUND, [1, 2], passive_stops=2, page={**page, 'notReachedFrom': None}), {'no counterpart, stops': 2})

    def test_a_miss_of_a_stop_the_record_does_not_have_is_grouped_by_its_number(self):
        self.assertEqual(self.causes_of_a_walk(['a, link'] * 4, [7], passive_stops=2), {r2.PAST_FINISHED: 1})
        self.assertEqual(self.causes_of_a_walk(['a, link'] * 4, [7], passive_stops=2, page=self.LAP_RULE), {r2.PAST_FINISHED: 1})


@unittest.skipUnless(os.path.exists(os.path.join(ROUND, 'round.json')), "round 2's results are not committed yet")
class Committed(unittest.TestCase):
    def test_every_page_round_2_compared_has_both_records_in_the_archive_and_the_manifest_names_them_all(self):
        records = r2.records_in(ROUND)      # refuses an archive or a record that is not the manifest's
        compared = {address for _, _, status in r2.statuses_of(ROUND) for address, page in status.items() if page['status'] in ('comparable', 'other page state')}
        self.assertTrue(compared)
        self.assertEqual([name for address in sorted(compared) for name in r2.names_of(address) if name not in records], [])
        for name, data in records.items(): self.assertEqual(r2.refusals(name, data.decode('utf-8')), [])


if __name__ == '__main__': unittest.main()
