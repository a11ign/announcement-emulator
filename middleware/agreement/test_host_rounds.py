"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_host_rounds.py'   (from the repository root)

A11-1238: the rounds whose files stay on the host, over generated rounds under a HOME of the test's own."""
import contextlib, hashlib, io, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import check_pages
import dev_loop as dl
import host_rounds
import replay_pass as rp
import round2_records as records
import snapshot_homes
import tidy_keeps
from two_readers import page_code, records as reader_records

COMMITTED_ROUNDS = os.path.join(HERE, '..', 'results', 'dev-loop', 'rounds.txt')
ROUNDS = ('results/saved\n'
          'results/live secondary\n'
          'results/exam secondary snapshots=exam kept=exam/scored-results\n'
          'results/wide-a secondary asked snapshots=wide/a kept=wide/a/results\n'
          'results/wide-b secondary asked snapshots=wide/b kept=wide/b/results\n')
PORTS = {'saved': 18100, 'exam': 19040, 'wide-a': 19200, 'wide-b': 19400}


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(value if isinstance(value, str) else json.dumps(value))
    return path


def url_of(port): return f'http://capture-host:{port}/'


def pages(port): return {'sample': [{'url': url_of(port), 'address': url_of(port), 'live': f'https://page-{port}.example.test/'}]}


def manifest(archive): return f'{hashlib.sha256(archive).hexdigest()}  {records.ARCHIVE}\n'


class Made(unittest.TestCase):
    """A middleware folder and a HOME: a committed saved round, a live one, a kept round with a committed pages file (exam) and two with their home's (wide-a, wide-b)."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.middleware, self.home, self.out = (os.path.join(d.name, name) for name in ('middleware', 'home', 'out'))
        self.rounds_file = write(os.path.join(self.middleware, 'results', 'dev-loop', 'rounds.txt'), ROUNDS)
        environment = mock.patch.dict(os.environ, {'HOME': self.home})
        environment.start(); self.addCleanup(environment.stop)
        os.environ.pop(records.COMMITTED_ONLY, None)
        for name in ('saved', 'exam'): write(self.committed(name, 'frozen-pages.json'), pages(PORTS[name]))
        self.keep('exam/scored-results')
        write(self.committed('exam', records.MANIFEST), manifest(b'exam/scored-results'))
        write(self.committed('exam', records.JOBS), {'jobs': ['committed']})
        for batch in ('a', 'b'):
            self.keep(f'wide/{batch}/results')
            for name in ('frozen-pages.json', 'accepted.json'): write(self.shared('wide', batch, name), pages(PORTS[f'wide-{batch}']))
        self.said = io.StringIO()

    def committed(self, round_name, name): return os.path.join(self.middleware, 'results', round_name, name)

    def shared(self, *parts): return os.path.join(self.home, '.local', 'share', 'a11ign', *parts)

    def keep(self, folder):
        write(self.shared(folder, records.ARCHIVE), folder)
        write(self.shared(folder, records.MANIFEST), manifest(folder.encode()))
        write(self.shared(folder, records.JOBS), {'jobs': []})

    def round(self, name): return next(r for r in snapshot_homes.rounds(self.rounds_file) if host_rounds.name_of(r) == name)

    def chosen(self, **how):
        with contextlib.redirect_stderr(self.said):
            return [host_rounds.name_of(r) for r in host_rounds.choose(self.middleware, snapshot_homes.rounds(self.rounds_file), **how)]


class Lines(unittest.TestCase):
    def test_a_line_gives_its_words_and_folders(self):
        self.assertEqual(snapshot_homes.round_of('results/w secondary asked snapshots=wide/a kept=wide/a/results\n'), ('results/w', True, True, 'wide/a', 'wide/a/results'))

    def test_a_folder_that_leaves_the_shared_one_or_is_too_deep_is_refused(self):
        for word in ('snapshots=a/b/c', 'snapshots=/a', 'snapshots=a//b', 'snapshots=a/.', 'kept=a/../b', 'kept=a/b/c/d', 'kept=', 'kept=/a'):
            with self.assertRaises(ValueError, msg=word): snapshot_homes.round_of(f'results/x {word}')


class Folders(Made):
    def made(self, name):
        folder = os.path.join(self.out, name)
        host_rounds.make(self.middleware, self.round(name), folder)
        return {file: os.path.realpath(os.path.join(folder, file)) for file in os.listdir(folder)}

    def test_a_round_with_committed_files_takes_them_and_the_hosts_archive(self):
        self.assertEqual(self.made('exam'), {'frozen-pages.json': os.path.realpath(self.committed('exam', 'frozen-pages.json')), records.MANIFEST: os.path.realpath(self.committed('exam', records.MANIFEST)),
                                             records.JOBS: os.path.realpath(self.committed('exam', records.JOBS)), records.ARCHIVE: os.path.realpath(self.shared('exam/scored-results', records.ARCHIVE))})

    def test_a_round_with_none_takes_its_homes_pages_and_the_kept_folders_files(self):
        self.assertEqual(self.made('wide-a'), {'frozen-pages.json': os.path.realpath(self.shared('wide/a/frozen-pages.json')),
                                               **{name: os.path.realpath(self.shared('wide/a/results', name)) for name in (records.ARCHIVE, records.MANIFEST, records.JOBS)}})

    def refused(self, name, why):
        with self.assertRaisesRegex(host_rounds.Refused, why): self.made(name)

    def test_accepted_json_names_the_server_by_its_own_address_and_in_another_order(self):
        two = {'sample': [*pages(PORTS['wide-a'])['sample'], *pages(PORTS['wide-a'] + 1)['sample']]}
        write(self.shared('wide/a/frozen-pages.json'), two)
        write(self.shared('wide/a/accepted.json'), {'sample': [{**page, 'url': page['url'].replace('capture-host', '192.0.2.7')} for page in reversed(two['sample'])]})
        self.assertIn('frozen-pages.json', self.made('wide-a'))

    def test_a_missing_file_is_refused_by_round_and_file(self):
        os.remove(self.shared('wide/a/results', records.JOBS))
        self.refused('wide-a', f'wide-a: there is no .*wide/a/results/{records.JOBS}')

    def test_an_archive_the_manifest_does_not_name_is_refused(self):
        write(self.shared('exam/scored-results', records.ARCHIVE), 'another')
        self.refused('exam', 'exam: .* is not the archive')

    def test_a_homes_pages_file_that_differs_from_accepted_is_refused(self):
        write(self.shared('wide/a/accepted.json'), pages(PORTS['wide-b']))
        self.refused('wide-a', 'wide-a: .* does not list the pages and ports')


class Chosen(Made):
    def test_a_full_pass_reads_every_round_but_the_asked_ones(self):
        self.assertEqual(self.chosen(), ['saved', 'live', 'exam'])

    def test_primary_only_reads_the_primary_rounds_and_a_named_set(self):
        self.assertEqual(self.chosen(primary_only=True), ['saved'])
        self.assertEqual(self.chosen(primary_only=True, also=['wide']), ['saved', 'wide-a', 'wide-b'])
        self.assertEqual(self.chosen(primary_only=True, also=['exam']), ['saved', 'exam'])

    def test_also_adds_the_sets_rounds_and_an_unknown_set_is_refused(self):
        self.assertEqual(self.chosen(also=['wide']), ['saved', 'live', 'exam', 'wide-a', 'wide-b'])
        with self.assertRaisesRegex(host_rounds.Refused, 'no set wid'): self.chosen(also=['wid'])

    def test_only_takes_a_kept_round_where_one_of_its_pages_is_asked_for(self):
        self.assertEqual(self.chosen(only=[PORTS['saved']]), ['saved', 'live'])
        self.assertEqual(self.chosen(only=[PORTS['saved'], PORTS['wide-b']]), ['saved', 'live', 'wide-b'])

    def test_only_ends_where_a_port_may_be_of_a_home_that_is_not_there(self):
        os.remove(self.shared('wide/a/frozen-pages.json'))
        self.assertEqual(self.chosen(only=[PORTS['exam']]), ['saved', 'live', 'exam'])
        with self.assertRaisesRegex(host_rounds.Refused, 'wide-a: there is no'): self.chosen(only=[PORTS['wide-a']])

    def test_a_missing_file_ends_the_pass_and_says_the_way_round(self):
        os.remove(self.shared('exam/scored-results', records.ARCHIVE))
        with self.assertRaisesRegex(host_rounds.Refused, r'exam: there is no .*--primary-only reads without it'): self.chosen()
        self.assertEqual(self.chosen(primary_only=True), ['saved'])

    def test_where_only_committed_records_are_read_a_kept_round_is_left_out_and_said(self):
        with mock.patch.dict(os.environ, {records.COMMITTED_ONLY: '1'}): self.assertEqual(self.chosen(also=['wide']), ['saved', 'live'])
        self.assertIn('wide-a is left out', self.said.getvalue())

    def test_readings_made_elsewhere_hold_no_saved_round(self):
        self.assertEqual(self.chosen(elsewhere=True), ['live'])

    def test_a_pass_that_only_scores_takes_a_kept_round_where_the_readings_hold_its_page(self):
        write(os.path.join(self.out, 'b', 'report.json'), {'suites': [{'specs': [{'title': rp.WALK + url_of(PORTS['wide-a'])}]}]})
        self.assertEqual(self.chosen(held=host_rounds.addresses_held(self.out)), ['saved', 'live', 'wide-a'])

    def test_the_command_gives_a_line_a_round_and_makes_the_kept_folders(self):
        with contextlib.redirect_stdout(io.StringIO()) as out: code = host_rounds.main(['choose', self.rounds_file, '--out', self.out, '--also', 'wide'], self.middleware)
        lines = [line.split() for line in out.getvalue().splitlines()]
        self.assertEqual((code, [line[1:] for line in lines]), (0, [['primary', '-', '-'], ['secondary', '-', '-'], ['secondary', 'exam', 'exam'], ['secondary', 'wide', 'wide/a'], ['secondary', 'wide', 'wide/b']]))
        self.assertEqual(host_rounds.main(['make', self.rounds_file, *(line[0] for line in lines)], self.middleware), 0)
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, 'rounds'))), ['exam', 'wide-a', 'wide-b'])
        os.remove(self.shared('exam/scored-results', records.ARCHIVE))
        with contextlib.redirect_stderr(self.said): self.assertEqual(host_rounds.main(['choose', self.rounds_file, '--out', self.out], self.middleware), 2)


class OtherReaders(Made):
    def test_the_standing_server_and_the_check_of_its_pages_leave_asked_rounds_alone(self):
        write(os.path.join(self.shared('frozen-pages'), 'x'), '')
        self.assertEqual(snapshot_homes.extra_homes(self.rounds_file, self.shared('frozen-pages')), [self.shared('exam')])
        self.assertEqual([port for port, _, _ in check_pages.development_pages(self.rounds_file)], [PORTS['saved'], PORTS['exam']])

    def test_tidy_keeps_the_snapshots_the_pages_files_and_the_kept_folder_of_every_line(self):
        with mock.patch.object(tidy_keeps, 'ROUNDS', self.rounds_file): keeps = tidy_keeps.Keeps()
        for part in ('wide/a/snapshots', 'wide/a/serve.json', 'wide/a/frozen-pages.json', 'wide/a/accepted.json', 'wide/a/results', 'exam/scored-results'):
            self.assertEqual(keeps.of(self.shared(part)), ['named by rounds.txt'], part)
        self.assertEqual(keeps.of(self.shared('wide/a/bundle')), [])

    def test_two_readers_reads_the_lines_and_leaves_the_kept_rounds_alone(self):
        with mock.patch.object(reader_records.round2_records, 'records_in', side_effect=lambda folder, committed_only: {os.path.basename(folder): b''}) as read: reader_records.current(self.rounds_file, committed_only=True)
        self.assertEqual([os.path.basename(call.args[0]) for call in read.call_args_list], ['saved'])      # exam has a committed pages file and no committed archive
        self.assertEqual([port for port, _, _ in check_pages.development_pages(self.rounds_file, kept=False)], [PORTS['saved']])
        with mock.patch.object(check_pages, 'ROUNDS', self.rounds_file): homes = page_code.known_homes()
        self.assertEqual(homes, [self.shared('frozen-pages')])

    def test_a_replay_and_a_pass_replace_the_made_round_folders_whole(self):
        for script in ('dev_loop.sh', 'replay_pass.sh'):
            with open(os.path.join(HERE, script), encoding='utf-8') as f: replaced = [line.split('--replace', 1)[1].split() for line in f if 'pass_scope.py" promote' in line and '--replace' in line]
            self.assertTrue(replaced, script)
            for names in replaced: self.assertIn('rounds', names, script)

    def test_a_secondary_round_leaves_the_primary_figure_as_it_was(self):
        bar = {'build': '1', 'reading': 'devtools-linux', 'agreed': 9, 'units': 10, 'pages': 1, 'classes': [], 'fleetDiffers': None}
        alone = dl.figures_of([('saved', [bar])])[0]
        beside = dl.figures_of([('saved', [bar]), ('exam', [{**bar, 'agreed': 1}])], ['exam'], {'exam': 'exam'})[0]
        self.assertEqual((json.dumps([{**row, 'sets': None} for row in beside]), dl.met(beside)), (json.dumps([{**row, 'sets': None} for row in alone]), dl.met(alone)))


class Committed(unittest.TestCase):
    def test_exam_8_and_the_wide_set_are_secondary_and_only_the_wide_set_is_asked_for(self):
        found = {r.dir.removeprefix('results/'): r for r in snapshot_homes.rounds(COMMITTED_ROUNDS)}
        self.assertEqual((found['production-exam-8'].secondary, found['production-exam-8'].asked), (True, False))
        self.assertEqual({(r.secondary, r.asked, r.snapshots, r.kept) for name, r in found.items() if name.startswith('wide-set-1')},
                         {(True, True, f'wide-set-1/{batch}', f'wide-set-1/{batch}/results') for batch in 'abcd'})

    def test_the_standing_servers_homes_are_exams_4_5_and_8(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {'HOME': d}):
            homes = snapshot_homes.extra_homes(COMMITTED_ROUNDS, os.path.join(snapshot_homes.shared_folder(), 'frozen-pages'))
        self.assertEqual([os.path.basename(home) for home in homes], ['production-exam-4-a11-765', 'production-exam-5', 'production-exam-8'])

    def test_the_replay_fingerprint_is_made_with_the_wide_rounds_listed(self):
        files = rp.capture_files()
        self.assertIn(os.path.join('results', 'production-exam-8', 'frozen-pages.json'), files)
        self.assertFalse([path for path in files if 'wide-set-1' in path])


class Script(unittest.TestCase):
    def test_also_is_for_a_full_pass(self):
        done = subprocess.run(['sh', os.path.join(HERE, 'dev_loop.sh'), 'out', '--only', '18527', '--also', 'wide-set-1'], capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 2)
        self.assertIn('--also is for --full', done.stderr)


if __name__ == '__main__': unittest.main()
