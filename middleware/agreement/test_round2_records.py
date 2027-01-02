"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

round2_records.py on records, figures and runs made up for the purpose, and, once round 2's results are committed, on those."""
import base64, contextlib, io, json, os, shutil, subprocess, sys, tempfile, unittest, unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import round2_records as r2
import capture_viewport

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


class HostRecords(Base):
    """A record captured again and kept on the host (A11-961)."""
    def setUp(self):
        super().setUp()
        r2.pack(self.records, self.round)
        self.name = r2.names_of(A)[0]
        self.new = record(structure={'links': ['link, new']}, structureSteps=1)
        self.write(os.path.join(self.records, self.name), self.new)
        patch = unittest.mock.patch.object(r2, 'HOST_ROOT', os.path.join(self.root, 'host'))
        patch.start(); self.addCleanup(patch.stop)
        environment = unittest.mock.patch.dict(os.environ); environment.start(); self.addCleanup(environment.stop)
        os.environ.pop(r2.COMMITTED_ONLY, None)

    def hold(self): r2.hold(self.records, self.round, 'a11-961/round', [self.name])

    def read(self, records): return json.loads(records[self.name])

    def test_the_hosts_record_is_used(self):
        self.hold()
        self.assertEqual(self.read(r2.records_in(self.round)), self.new)

    def test_committed_only_reads_the_archive_alone(self):
        self.hold(); os.remove(r2.host_path('a11-961/round', self.name))
        self.assertEqual(self.read(r2.records_in(self.round, committed_only=True)), record())

    def test_the_environment_reads_the_archive_alone(self):
        self.hold(); os.remove(r2.host_path('a11-961/round', self.name))
        os.environ[r2.COMMITTED_ONLY] = '1'
        said = io.StringIO()
        with contextlib.redirect_stderr(said): found = r2.records_in(self.round)
        self.assertEqual(self.read(found), record())
        self.assertIn(r2.COMMITTED_ONLY + ' is set', said.getvalue())

    def test_a_round_without_the_file_is_unchanged(self):
        self.assertEqual(self.read(r2.records_in(self.round)), record())

    def test_a_missing_file_ends_the_run_and_is_named(self):
        self.hold(); os.remove(r2.host_path('a11-961/round', self.name))
        with self.assertRaisesRegex(SystemExit, self.name): r2.records_in(self.round)

    def test_a_file_that_is_another_one_ends_the_run_and_is_named(self):
        self.hold(); self.write(r2.host_path('a11-961/round', self.name), record())
        with self.assertRaisesRegex(SystemExit, self.name + ' is not the record'): r2.records_in(self.round)

    def test_an_unpack_gives_the_hosts_record_and_passes_sha256sum(self):
        self.hold()
        out = os.path.join(self.root, 'out')
        r2.unpack(self.round, out)
        with open(os.path.join(out, self.name)) as f: self.assertEqual(json.load(f), self.new)
        done = subprocess.run(['sha256sum', '-c', r2.MANIFEST], cwd=out, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_the_viewports_and_step_plans_are_made_from_the_hosts_record(self):
        self.hold()
        held = capture_viewport.records_in_round(self.round)({'url': A})
        self.assertEqual(held[0], self.new)


def committed_host_records(results):
    """The hashes that a round of the results folder keeps on the host and that some round's archive holds all the same."""
    rounds = [os.path.join(results, name) for name in sorted(os.listdir(results))]
    held = {digest for folder in rounds if os.path.exists(os.path.join(folder, r2.HOST_RECORDS)) for digest in r2.load(os.path.join(folder, r2.HOST_RECORDS))['records'].values()}
    return held & {digest for folder in rounds if os.path.exists(os.path.join(folder, r2.MANIFEST)) for digest in r2.manifest_of(folder).values()}


class NoHostRecordIsCommitted(unittest.TestCase):
    """A record kept on the host may not be committed (A11-961): no round's archive holds one, under any name."""
    def test_no_archive_holds_a_record_that_a_round_keeps_on_the_host(self):
        self.assertEqual(committed_host_records(os.path.join(HERE, '..', 'results')), set())

    def test_a_held_record_that_is_committed_is_found(self):
        """No round need keep a record on the host (none does since A11-1198), so the check above is tried on a results folder where one is committed."""
        with tempfile.TemporaryDirectory() as results:
            folder = os.path.join(results, 'round')
            os.makedirs(folder)
            r2.write_json(os.path.join(folder, r2.HOST_RECORDS), {'folder': 'f', 'records': {'a.json': 'aaaa', 'b.json': 'bbbb'}})
            with open(os.path.join(folder, r2.MANIFEST), 'w') as f: f.write(f'aaaa  a.json\nffff  {r2.ARCHIVE}\n')
            self.assertEqual(committed_host_records(results), {'aaaa'})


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

    def packed_for_the_host(self, **capture):
        name = r2.names_of(B)[1]
        self.write(os.path.join(self.records, name), record(**capture))
        r2.pack(self.records, self.round, host_only=True)
        r2.unpack(self.round, os.path.join(self.root, 'out'))
        with open(os.path.join(self.root, 'out', name)) as f: self.assertEqual(json.load(f), record(**capture))

    def test_an_archive_that_stays_on_the_host_holds_a_record_with_an_address(self):
        self.packed_for_the_host(log=['served from 192.0.2.1.'])

    def test_an_archive_that_stays_on_the_host_holds_a_record_with_a_users_folder(self):
        self.packed_for_the_host(log=['C:\\Users\\someone\\AppData'])

    def test_an_archive_that_stays_on_the_host_holds_a_record_with_a_key_named_like_a_secret(self):
        self.packed_for_the_host(environment={'githubToken': 'x'})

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

    def test_the_walks_own_start_span_is_no_lost_move_of_the_page(self):
        span = {'cause': 'ignored', 'count': 1, 'atMs': 3000, 'reasons': ['notRendered'], 'elements': ['`span`']}
        later = {**span, 'atMs': 9000}      # a second bare span the page itself had focused: the walk made one, and one only
        c = 'https://c.example/'
        got = self.entry(spec(A, predicted(lost=[span])), spec(B, predicted(lost=[later, span, {'cause': 'no-node', 'count': 1, 'atMs': 5000}])), spec(c, predicted(lost=[{'cause': 'no-node', 'count': 1, 'atMs': 1000}, span])), lostEvents=6)
        self.assertEqual(got['lostEvents']['pages'], {B: 2, c: 2})      # C's span is not its first record: the walk made none there, and it is the page's
        self.assertEqual(got['lostEvents']['byCause'], {'ignored': 2, 'no-node': 2})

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

    def test_the_units_the_fleet_disagrees_on_are_counted_apart_and_are_no_class(self):
        r2.pack(self.records, self.round)
        for reading, differs in (('devtools-linux', 7), ('devtools-macos', 5), ('devtools-ubuntu-ci', 100)):      # the control is not a listed reading
            folder = os.path.join(self.round, 'held-out', '160.0.0.0', reading)
            self.write(os.path.join(folder, 'rates.json'), {'headline': {'agreed': 1, 'units': 2}, 'pages': 1, 'fleetDiffers': {'agreed': 0, 'units': differs, 'pages': 1}})
            self.write(os.path.join(folder, 'misses.json'), {'status': {}, 'misses': [miss(A, 'links', 0)]})
        self.write(os.path.join(self.round, r2.RUNS), {f'x/held-out/160.0.0.0/{n}-1': {'reading': f'devtools-{n}', 'chromium': '160.0.0.0', 'run': 1, 'sweeps': {'skipped': 0, 'noSweep': [], 'emptyLoad': []}, 'stops': {}, 'unfinished': []} for n in ('linux', 'macos')})
        got = r2.causes(self.round)
        self.assertEqual((got['misses'], got['pageState'], got['fleetDiffers']), (2, 0, 12))
        self.assertEqual({g['group']: g['count'] for g in got['groups']}, {'no counterpart, links': 2})
        self.assertIn('12 units are `fleet-differs`, no miss, and outside them', r2.causes_text(got))

    def test_a_round_with_no_rates_of_the_rule_has_none_of_them(self):
        r2.pack(self.records, self.round)
        self.write(os.path.join(self.round, 'held-out', '160.0.0.0', 'devtools-linux', 'misses.json'), {'status': {}, 'misses': []})
        self.write(os.path.join(self.round, 'held-out', '160.0.0.0', 'devtools-macos', 'rates.json'), {'headline': {'agreed': 1, 'units': 2}, 'pages': 1})
        self.write(os.path.join(self.round, r2.RUNS), {})
        got = r2.causes(self.round)
        self.assertIsNone(got['fleetDiffers'])      # it says nothing of them: a round made before the rule did not apply it
        self.assertNotIn('fleet-differs', r2.causes_text(got))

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


def figure_text(agreed, units):
    return f'tree source: devtools\nall channels: {agreed} of {units} units agreed = {100 * agreed / units:.1f}%\n'


class Bars(Base):
    """A11-612: the owner's bars read off a round's figures: 90% of units, no class above 2% of them, 20 pages, and a spread of at most 2 points between the two runs."""
    CHROMIUM = '160.0.0.0'

    def figure(self, reading, agreed, units, second, pages=20, misses=(), build=None, fleet_differs=None, pressed_open=None):
        """The figure of one listed reading: `agreed` of `units` (the second run's `second` of `second_units`, a pair), `misses` the listed readings' misses, `fleet_differs` the (agreed, units) of the units the figure leaves out
        because the fleet's two captures disagree on them (A11-621); a round made before that rule has none."""
        build = build or self.CHROMIUM
        folder = os.path.join(self.round, 'held-out', build, reading)
        differs = {} if fleet_differs is None else {'fleetDiffers': {'agreed': fleet_differs[0], 'units': fleet_differs[1], 'pages': 1}, 'headlineWithFleetDiffers': {'agreed': agreed + fleet_differs[0], 'units': units + fleet_differs[1]}}
        pressed = {} if pressed_open is None else {'pressedOpen': {'agreed': pressed_open[0], 'units': pressed_open[1], 'pages': 1}, 'headlineWithPressedOpen': {'agreed': agreed + pressed_open[0], 'units': units + pressed_open[1]}}
        self.write(os.path.join(folder, 'rates.json'), {'headline': {'agreed': agreed, 'units': units}, 'pages': pages, **differs, **pressed})
        self.write(os.path.join(folder, 'misses.json'), {'status': {}, 'misses': list(misses)})
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, r2.SECOND), 'w') as f: f.write(figure_text(*second))
        self.write(os.path.join(self.round, r2.RUNS), {f'linux/held-out/{build}/devtools-1': {'reading': 'devtools-linux', 'chromium': build, 'run': 1, 'sweeps': {'skipped': 0, 'noSweep': [], 'emptyLoad': []}, 'stops': {}, 'unfinished': []},
                                                        f'macos/held-out/{build}/devtools-1': {'reading': 'devtools-macos', 'chromium': build, 'run': 1, 'sweeps': {'skipped': 0, 'noSweep': [], 'emptyLoad': []}, 'stops': {}, 'unfinished': []}})

    def bars(self, **figure):
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', **figure)
        return r2.bars(self.round)[0]

    def test_the_bar_is_read_on_the_figure_without_the_units_the_fleet_disagrees_on_and_the_figure_with_them_is_told_beside_it(self):
        got = self.bars(agreed=900, units=1000, second=(900, 1000), fleet_differs=(10, 100))
        self.assertTrue(got['figureMet'])      # 900 of 1000; with the 100 units it would be 910 of 1100 = 82.7%, which is not the figure
        self.assertEqual(got['withFleetDiffers'], {'agreed': 910, 'units': 1100})
        lines = r2.reading_lines(got)
        self.assertEqual(lines[1], '  figure: 900 of 1000 units = 90.0% against 90%: met')
        self.assertEqual(lines[2], "  figure with the 100 units the fleet's two captures disagree on counted too: 910 of 1100 = 82.7% (the figure above is without them; the bar is read on it)")

    def test_the_figure_with_the_units_a_press_set_aside_is_told_beside_it_and_the_bar_is_read_without_them(self):
        """A11-620, the owner's condition: the units are counted for the reading and the figure is given with and without them."""
        got = self.bars(agreed=900, units=1000, second=(900, 1000), fleet_differs=(10, 100), pressed_open=(30, 50))
        self.assertTrue(got['figureMet'])
        self.assertEqual((got['withPressedOpen'], got['pressedOpen']), ({'agreed': 930, 'units': 1050}, {'agreed': 30, 'units': 50, 'pages': 1}))
        lines = r2.reading_lines(got)
        self.assertEqual(lines[3], "  figure with the 50 units set aside for controls the fleet's probe pressed open counted too: 930 of 1050 = 88.6% (the figure above is without them; the bar is read on it)")

    def test_a_reading_with_no_unit_a_press_set_aside_tells_no_such_figure(self):
        got = self.bars(agreed=900, units=1000, second=(900, 1000), pressed_open=(0, 0))
        self.assertNotIn('pressed open', r2.bars_text([got]))
        got = self.bars(agreed=900, units=1000, second=(900, 1000))
        self.assertIsNone(got['withPressedOpen']); self.assertNotIn('pressed open', r2.bars_text([got]))

    def test_a_round_made_before_the_rule_tells_no_second_figure(self):
        got = self.bars(agreed=900, units=1000, second=(900, 1000))
        self.assertIsNone(got['withFleetDiffers'])
        self.assertNotIn('counted too', r2.bars_text([got]))

    def test_the_figure_is_met_at_ninety_percent_of_its_units_and_not_below_it(self):
        self.assertTrue(self.bars(agreed=900, units=1000, second=(900, 1000))['figureMet'])
        # 8996 of 10000 prints as 90.0% and is under the bar
        self.assertFalse(self.bars(agreed=8996, units=10000, second=(8996, 10000))['figureMet'])

    def test_a_class_is_over_the_bar_above_two_percent_of_the_readings_units_and_not_at_it(self):
        twenty = [miss(A, 'links', i) for i in range(20)]
        at = self.bars(agreed=950, units=1000, second=(950, 1000), misses=twenty)
        self.assertEqual((at['classMet'], at['over']), (True, []))
        over = self.bars(agreed=950, units=1000, second=(950, 1000), misses=[*twenty, miss(B, 'links', 0)])
        self.assertFalse(over['classMet'])
        self.assertEqual([(c['group'], c['count'], c['pages']) for c in over['over']], [('no counterpart, links', 21, {A: 20, B: 1})])

    def test_a_class_is_counted_in_its_own_reading_and_divided_by_that_readings_units(self):
        # 15 misses in the Linux reading and 15 in the macOS one of the same class: neither is over 2% of 1000, and their sum would be
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', 950, 1000, (950, 1000), misses=[miss(A, 'links', i) for i in range(15)])
        self.write(os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-macos', 'misses.json'), {'status': {}, 'misses': [miss(B, 'links', i) for i in range(15)]})
        self.write(os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-macos', 'rates.json'), {'headline': {'agreed': 950, 'units': 1000}, 'pages': 20})
        with open(os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-macos', r2.SECOND), 'w') as f: f.write(figure_text(950, 1000))
        got = r2.bars(self.round)
        self.assertEqual([(b['reading'], [c['count'] for c in b['classes']], b['classMet']) for b in got], [('devtools-linux', [15], True), ('devtools-macos', [15], True)])

    def test_a_page_state_miss_is_outside_the_figure_and_is_not_a_class(self):
        got = self.bars(agreed=950, units=1000, second=(950, 1000), misses=[miss(A, 'links', i, 'page state') for i in range(30)])
        self.assertEqual((got['classes'], got['classMet']), ([], True))

    def test_the_spread_is_met_up_to_two_points_between_the_first_and_the_second_run(self):
        self.assertEqual((self.bars(agreed=900, units=1000, second=(880, 1000))['spread'], self.bars(agreed=900, units=1000, second=(880, 1000))['spreadMet']), (2.0, True))
        got = self.bars(agreed=900, units=1000, second=(879, 1000))
        self.assertEqual((round(got['spread'], 1), got['spreadMet']), (2.1, False))
        got = self.bars(agreed=800, units=1000, second=(9000, 10000))      # the second run's figure may be over other units; only the rates are compared, both ways
        self.assertEqual((round(got['spread'], 1), got['spreadMet']), (10.0, False))

    def test_twenty_pages_are_met_and_nineteen_are_not(self):
        self.assertTrue(self.bars(agreed=900, units=1000, second=(900, 1000), pages=20)['pagesMet'])
        self.assertFalse(self.bars(agreed=900, units=1000, second=(900, 1000), pages=19)['pagesMet'])

    def test_every_line_of_a_bar_ends_met_or_not_met_and_a_spread_over_two_points_is_a_finding(self):
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', 800, 1000, (900, 1000), pages=19, misses=[miss(A, 'links', i) for i in range(30)])
        text = r2.bars_text(r2.bars(self.round))
        lines = text.splitlines()
        for kind in ('  figure:', '  class:', '  pages:', '  spread:'): self.assertRegex(next(line for line in lines if line.startswith(kind)), r': (met|not met)$')
        self.assertIn('  figure: 800 of 1000 units = 80.0% against 90%: not met', lines)
        self.assertIn('  pages: 19 compared against 20: not met', lines)
        self.assertIn('  spread: first run 80.0%, second run 90.0% (900 of 1000) (the two page sets were not compared): 10.0 points against 2: not met', lines)
        self.assertIn('  finding: the figure moved by 10.0 points between the two runs of the same build, more than 2', lines)
        self.assertIn('  class: 1 classes above 2% of 1000 units; largest class `no counterpart, links`, 30 units = 3.0% of the units, on ' + A + ' (30); against 2%: not met', lines)

    def test_a_reading_with_no_second_figure_is_not_met_on_its_spread_and_the_others_are_still_told(self):
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', 950, 1000, (950, 1000))
        os.remove(os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-linux', r2.SECOND))
        text = r2.bars_text(r2.bars(self.round))
        self.assertIn('  figure: 950 of 1000 units = 95.0% against 90%: met', text.splitlines())
        self.assertIn('  spread: first run 95.0%, second run n/a (0 of 0): no second run to compare it with: not met', text.splitlines())
        with open(os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-linux', r2.SECOND), 'w') as f: f.write('tree source: devtools\n')      # no headline line
        self.assertFalse(r2.bars(self.round)[0]['spreadMet'])

    def test_a_round_with_no_figure_of_a_listed_reading_meets_no_bar(self):
        r2.pack(self.records, self.round)
        self.write(os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-ubuntu-ci', 'misses.json'), {'status': {}, 'misses': []})      # the control is not a listed reading
        with self.assertRaisesRegex(SystemExit, 'no bar is met'): r2.bars(self.round)

    def test_a_reading_that_meets_every_bar_says_so_and_has_no_finding(self):
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', 950, 1000, (948, 1000), pages=22, misses=[miss(A, 'links', i) for i in range(10)])
        text = r2.bars_text(r2.bars(self.round))
        self.assertNotIn('finding:', text)
        self.assertTrue(text.endswith('90% figure bar: met (met on 1 of 1 readings); 2% class bar: met (met on 1 of 1); 20 pages: met (met on 1 of 1); spread within 2 points: met (met on 1 of 1)'), text)


@unittest.skipUnless(os.path.exists(os.path.join(ROUND, 'round.json')), "round 2's results are not committed yet")
class Committed(unittest.TestCase):
    def test_every_page_round_2_compared_has_both_records_in_the_archive_and_the_manifest_names_them_all(self):
        records = r2.records_in(ROUND)      # refuses an archive or a record that is not the manifest's
        compared = {address for _, _, status in r2.statuses_of(ROUND) for address, page in status.items() if page['status'] in ('comparable', 'other page state')}
        self.assertTrue(compared)
        self.assertEqual([name for address in sorted(compared) for name in r2.names_of(address) if name not in records], [])
        for name, data in records.items(): self.assertEqual(r2.refusals(name, data.decode('utf-8')), [])


if __name__ == '__main__': unittest.main()


class UnfinishedSweepsBars(Bars):
    """A11-712: the figure with the units of the lists the fleet's sweep did not finish counted too is told beside the figure, and the bar is read without them."""

    def with_sweeps(self, agreed, units, aside):
        """`bars` for a reading whose rates carry the units of unfinished sweeps, as round.py's `rates_of` writes them."""
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', agreed=agreed, units=units, second=(agreed, units))
        path = os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-linux', 'rates.json')
        with open(path) as f: rates = json.load(f)
        rates.update({'unfinishedSweeps': {'agreed': aside[0], 'units': aside[1], 'pages': 1}, 'headlineWithUnfinishedSweeps': {'agreed': agreed + aside[0], 'units': units + aside[1]}})
        with open(path, 'w') as f: json.dump(rates, f)
        return r2.bars(self.round)[0]

    def test_the_figure_with_them_is_told_beside_the_figure_and_the_bar_is_read_without_them(self):
        got = self.with_sweeps(900, 1000, (30, 100))
        self.assertTrue(got['figureMet'])
        self.assertEqual((got['withUnfinishedSweeps'], got['unfinishedSweeps']), ({'agreed': 930, 'units': 1100}, {'agreed': 30, 'units': 100, 'pages': 1}))
        self.assertIn("  figure with the 100 units of sweeps the fleet did not finish counted too: 930 of 1100 = 84.5% (the figure above is without them; the bar is read on it)", r2.reading_lines(got))

    def test_the_figure_with_the_units_of_failed_probes_is_told_too(self):
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', agreed=900, units=1000, second=(900, 1000))
        path = os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-linux', 'rates.json')
        with open(path) as f: rates = json.load(f)
        rates.update({'failedProbes': {'agreed': 30, 'units': 100, 'pages': 1}, 'headlineWithFailedProbes': {'agreed': 930, 'units': 1100}})
        with open(path, 'w') as f: json.dump(rates, f)
        self.assertIn('  figure with the 100 units of channels a probe of ours failed on counted too: 930 of 1100 = 84.5% (the figure above is without them; the bar is read on it)', r2.reading_lines(r2.bars(self.round)[0]))

    def test_a_reading_with_none_or_made_before_the_rule_tells_no_such_figure(self):
        self.assertNotIn('did not finish', r2.bars_text([self.with_sweeps(900, 1000, (0, 0))]))
        got = self.bars(agreed=900, units=1000, second=(900, 1000))
        self.assertIsNone(got['withUnfinishedSweeps']); self.assertNotIn('did not finish', r2.bars_text([got]))
