"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'   (from the repository root)

only_pages.py on rounds, fleet records and readings made up for the purpose, scored by the tooling a pass is scored with."""
import base64, contextlib, io, json, os, shutil, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import only_pages as op
import dev_loop as dl
import round2_records as r2

A, B = '160.0.8195.19', '159.0.8154.6'
ONE, TWO, GUARD = 18001, 18002, 18003
KEPT = 19200
HEADINGS = ['Welcome, heading, level 1', 'News, heading, level 2', 'Contact, heading, level 2']
JOB = 'fj-20261214T000000Z-abc123'


def address(port): return f'http://capture-host:{port}/'


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f: json.dump(value, f)


def read(path):
    with open(path, encoding='utf-8') as f: return f.read()


def record(headings):
    return {'capturedAt': '2026-12-14T00:00:00.000Z', 'worker': 'a11y-worker-6', 'status': 200, 'capture': {
        'environment': {}, 'structure': {**{channel: [] for channel in op.measure.LISTS}, 'headings': headings}, 'interaction': {'focusOrder': []},
        'diagnostics': [{'event': 'documentReady', 'title': 'Page'}, {'event': 'structureCensus', 'heading': len(headings), 'link': 0}]}}


def walk(port, headings):
    """The corpus test of one page in a Playwright report, whose prediction lists `headings`."""
    prediction = {'predictedSpeech': [{'cause': 'load', 'utterances': ['Page, document']}],
                  'sweeps': [{'trigger': 'load', 'lists': {'headings': headings}, 'census': {'heading': len(HEADINGS), 'link': 0}}]}
    body = base64.b64encode(json.dumps(prediction).encode()).decode()
    return {'title': f'keyboard walk of {address(port)}', 'tests': [{'results': [{'status': 'passed', 'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}


class Made(unittest.TestCase):
    """Two rounds of saved pages (18001 and 18002; 18003, the guard), with their fleet records, and a HOME of its own."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.root = d.name
        self.rounds = {'round-a': [ONE, TWO], 'round-b': [GUARD]}
        for name, ports in self.rounds.items(): self.make_round(name, ports)
        rounds_txt = os.path.join(self.root, 'rounds.txt')
        with open(rounds_txt, 'w') as f: f.write('# rounds\n' + ''.join(f'{os.path.join(self.root, name)}\n' for name in self.rounds))
        guard_txt = os.path.join(self.root, 'guard-pages.txt')
        with open(guard_txt, 'w') as f: f.write(f'# the guard\n{GUARD} a short page\n')
        downloads = os.path.join(self.root, 'downloads'); write_vocabularies(downloads)
        environment = {'HOME': os.path.join(self.root, 'home'), 'EMU_DOWNLOADS': downloads}
        for patch in (mock.patch.object(op, 'ROUNDS', rounds_txt), mock.patch.object(op, 'GUARD_PAGES', guard_txt), mock.patch.dict(os.environ, environment)):
            patch.start(); self.addCleanup(patch.stop)

    def make_round(self, name, ports):
        folder, records = os.path.join(self.root, name), os.path.join(self.root, f'records-{name}')
        write(os.path.join(folder, 'held-out-pages.json'), {'sample': [{'url': address(p), 'address': address(p), 'order': i} for i, p in enumerate(ports)]})
        names = {}
        for port in ports:
            names[address(port)] = dict(zip('12', r2.names_of(address(port))))
            for n in r2.names_of(address(port)): write(os.path.join(records, n), record(HEADINGS))
        write(os.path.join(records, r2.PENDING, JOB + '.json'), {'job': JOB, 'submittedAt': '2026-12-14T00:00:00Z', 'names': names})
        r2.pack(records, folder)

    def readings(self, name, predicted=None, builds=(A, B)):
        """A readings directory in which each page's headings are predicted as `predicted` says ({port: headings, or None for a page not read}), else as the fleet heard them."""
        folder = os.path.join(self.root, name)
        said = {**{port: HEADINGS for ports in self.rounds.values() for port in ports}, **(predicted or {})}
        for build in builds:
            write(os.path.join(folder, build, 'report.json'), {'config': {'version': '1.66.0'}, 'suites': [{'specs': [walk(port, headings) for port, headings in said.items() if headings is not None]}]})
            write(os.path.join(folder, build, 'run.json'), {'workers': [{'startup': {'chromium': build}}], 'tests': 3})
            write(os.path.join(folder, build, 'times.json'), {'reading': 'devtools-linux', 'set': 'held-out', 'chromium': build, 'run': 1})
        return folder

    def a_pass(self, name='before', told=None, figure=None, **readings):
        """An out dir as a full pass leaves it, with what `only_pages.py` reads of it."""
        out = os.path.join(self.root, name)
        write(os.path.join(out, 'pass.json'), {'pass': name, 'readings': self.readings(f'readings-{name}', **readings), **(told or {})})
        for round_name in self.rounds:
            os.makedirs(os.path.join(out, 'scored', round_name), exist_ok=True)
            shutil.copy(os.path.join(self.root, round_name, r2.MANIFEST), os.path.join(out, 'scored', round_name))
        if figure is not None: write(os.path.join(out, 'dev-figure.json'), figure)
        return out

    def score(self, only, before, after, out='out', **more):
        out = os.path.join(self.root, out)
        text = op.score(out, after, only, before, **more)
        return out, text, json.loads(read(os.path.join(out, 'only-pages.json')))

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): code = op.main(list(argv))
        return code, out.getvalue(), err.getvalue()


def write_vocabularies(downloads):
    """Stand-ins for the two NVDA source files the measure reads its role and state words from (q3/shapes.py), so that the scoring runs where NVDA's source is not (CI)."""
    folder = os.path.join(downloads, 'nvda-src', 'source', 'controlTypes'); os.makedirs(folder)
    for name, tables in (('role.py', ('_roleLabels',)), ('state.py', ('_stateLabels', '_negativeStateLabels'))):
        with open(os.path.join(folder, name), 'w') as f: f.write(''.join(f'{table} = {{\n\tRole.HEADING: _("heading"),\n}}\n' for table in tables))


def figure_with(classes, secondary=()):
    """A dev-figure.json of two builds, each with these classes: (group, {port: misses})."""
    listed = [{'group': group, 'pages': {address(port): n for port, n in pages.items()}} for group, pages in classes]
    return {'readings': [{'build': build, 'reading': 'devtools-linux', 'classes': listed} for build in (A, B)], 'secondary': list(secondary)}


class AKeptRound(Made):
    """A11-1238: a round whose files stay on the host: `--only` takes its port, and a BEFORE that never read it shows it as not compared."""
    def setUp(self):
        super().setUp()
        self.make_round('kept', [KEPT])
        shared = os.path.join(self.root, 'home', '.local', 'share', 'a11ign')
        for name in (r2.ARCHIVE, r2.MANIFEST, r2.JOBS):
            os.makedirs(os.path.join(shared, 'x', 'results'), exist_ok=True)
            shutil.move(os.path.join(self.root, 'kept', name), os.path.join(shared, 'x', 'results', name))
        for name in ('frozen-pages.json', 'accepted.json'):
            write(os.path.join(shared, 'x', name), {'sample': [{'url': address(KEPT), 'address': address(KEPT), 'live': 'https://kept.example.test/'}]})
        shutil.rmtree(os.path.join(self.root, 'kept'))
        with open(op.ROUNDS, 'a') as f: f.write(f"{os.path.join(self.root, 'kept')} secondary asked snapshots=x kept=x/results\n")

    def test_its_page_is_scored_after_and_is_not_compared_where_the_pass_before_never_read_it(self):
        before = self.a_pass()
        self.rounds['kept'] = [KEPT]
        with mock.patch.dict(os.environ):
            os.environ.pop(r2.COMMITTED_ONLY, None)
            _, _, result = self.score(str(KEPT), before, self.readings('after'))
        found = result['asked'][0]['builds'][A]
        self.assertEqual((found['before'], found['after']['units']), ({'not': 'not read'}, 4))
        self.assertEqual(op.pages_on([ONE, KEPT])[KEPT], address(KEPT))
        self.assertEqual({op.port_of(page['address']) for page in op.primary_pages()['sample']} & {ONE, KEPT}, {ONE})      # a guard is not chosen from it


class BeforeAndAfter(Made):
    def test_each_page_and_build_has_both_sides_counts_and_the_misses_gained_and_lost(self):
        before = self.a_pass(predicted={ONE: ['Welcome, heading, level 1', 'Gone', HEADINGS[2]]})
        _, text, result = self.score(str(ONE), before, self.readings('after', {ONE: [HEADINGS[0], HEADINGS[1], 'Wrong']}))
        for build in (A, B):
            found = result['asked'][0]['builds'][build]
            self.assertEqual([(found[side]['agreed'], found[side]['units']) for side in ('before', 'after')], [(3, 4), (3, 4)])      # the title and three headings
            self.assertEqual([(m['channel'], m['i'], m['expected']) for m in found['gained']], [('headings', 2, HEADINGS[2])])
            self.assertEqual([(m['channel'], m['i'], m['predicted']) for m in found['lost']], [('headings', 1, 'Gone')])
            self.assertEqual(sum(found['before']['causes'].values()), 1)
        self.assertIn(f'{A}: before 3 of 4 units; after 3 of 4 units', text)
        self.assertIn('misses gained:', text); self.assertIn("predicted 'Gone'", text)

    def test_a_unit_that_left_the_figure_is_listed_apart_and_is_not_a_miss_lost(self):
        def side(units, misses=()): return {'units': set(units), 'misses': {key: {'channel': key[0], 'i': key[1], 'cause': 'c', 'expected': 'e', 'predicted': 'p'} for key in misses}}
        title, heading = ('title', 0), ('headings', 0)
        found = op.compared(side([title, heading], [heading]), side([title]))
        self.assertEqual((found['lost'], [m['i'] for m in found['left']]), ([], [0]))
        self.assertIn('    units that left the figure (not fixed):', op.build_lines(A, found))
        self.assertEqual([m['channel'] for m in op.compared(side([title]), side([title, heading]))['entered']], ['headings'])

    def test_two_pages_scored_alone_have_the_numbers_they_have_in_a_score_of_the_whole_set(self):
        said = {ONE: [HEADINGS[0]], TWO: ['Wrong', *HEADINGS[1:]], GUARD: HEADINGS[:2]}
        before, after = self.a_pass(), self.readings('after', said)
        _, _, whole = self.score(f'{ONE},{TWO},{GUARD}', before, after, out='whole')
        _, _, alone = self.score(f'{ONE},{GUARD}', before, after, out='alone')
        self.assertEqual(alone['asked'], [whole['asked'][0], whole['asked'][2]])
        self.assertEqual([p['builds'][A]['after']['agreed'] for p in alone['asked']], [2, 3])

    def test_the_report_is_headed_these_pages_only_and_writes_no_figure_no_scored_folder_and_no_summed_rate(self):
        out, text, result = self.score(f'{ONE},{TWO}', self.a_pass(), self.readings('after'))
        self.assertEqual(text.splitlines()[0], 'These pages only, not the figure')
        self.assertEqual(read(os.path.join(out, 'only-pages.txt')), text + '\n')
        self.assertEqual(sorted(os.listdir(out)), ['only', 'only-pages.json', 'only-pages.txt', 'pass.json'])
        self.assertEqual(json.loads(read(os.path.join(out, 'pass.json')))['only'], f'{ONE},{TWO}')
        self.assertNotIn('%', text); self.assertNotIn('8 of 8', text); self.assertNotIn('12 of 12', text)

    def test_a_report_written_apart_names_the_readings_where_they_will_be(self):
        before, final = self.a_pass(), os.path.join(self.root, 'final')
        out = os.path.join(self.root, 'final.unfinished'); replayed = self.readings(os.path.join('final.unfinished', 'replayed'))
        code, _, err = self.cli('score', out, '--readings', replayed, '--only', str(ONE), '--before', before, '--final', final)
        self.assertEqual(code, 0, err)
        for name in ('only-pages.txt', 'only-pages.json', 'pass.json'): self.assertNotIn('.unfinished', read(os.path.join(out, name)), name)
        self.assertEqual(json.loads(read(os.path.join(out, 'pass.json')))['readings'], os.path.join(final, 'replayed'))

    def test_an_out_dir_that_holds_a_pass_is_refused_and_left_as_it_was(self):
        before = self.a_pass(figure=figure_with([]))
        with self.assertRaisesRegex(op.Refused, 'holds a pass with a figure'): op.score(before, self.readings('after'), str(ONE), before)
        self.assertEqual(sorted(os.listdir(before)), ['dev-figure.json', 'pass.json', 'scored'])

    def test_a_guard_page_that_is_as_it_was_is_one_line_and_one_that_is_not_is_shown_in_full(self):
        before = self.a_pass()
        _, text, result = self.score(str(ONE), before, self.readings('after'))
        self.assertIn(f'Guard pages ({GUARD}): no miss gained', text)
        _, text, result = self.score(str(ONE), before, self.readings('broken', {GUARD: HEADINGS[:2]}), out='broken-out')
        self.assertNotIn('no miss gained', text); self.assertIn(f'{GUARD} {address(GUARD)}', text)
        self.assertEqual([m['i'] for m in result['guard'][0]['builds'][A]['gained']], [2])

    def test_a_guard_page_that_was_not_read_is_said_so(self):
        _, text, result = self.score(str(ONE), self.a_pass(), self.readings('after', {GUARD: None}))
        self.assertEqual((result['guard'], result['guardNotRead']), ([], [GUARD]))
        self.assertIn(f'Guard pages not read, so not checked: {GUARD}', text)

    def test_a_guard_page_whose_test_failed_and_left_no_prediction_is_shown_not_left_as_unread(self):
        after = self.readings('after')
        for build in (A, B):
            path = os.path.join(after, build, 'report.json')
            report = json.loads(read(path))
            report['suites'][0]['specs'][-1]['tests'][0]['results'][0] = {'status': 'failed', 'attachments': []}      # 18003, the last page
            write(path, report)
        _, text, result = self.score(str(ONE), self.a_pass(), after)
        self.assertEqual((result['guardNotRead'], result['guard'][0]['builds'][A]['after']), ([], {'not': 'no passive reading'}))
        self.assertNotIn('no miss gained', text)

    def test_a_guard_page_that_is_also_asked_for_is_reported_once_as_asked(self):
        _, _, result = self.score(str(GUARD), self.a_pass(), self.readings('after'))
        self.assertEqual(([p['port'] for p in result['asked']], result['guard']), ([GUARD], []))


class WhatIsNotOverwritten(Made):
    def test_the_before_out_dir_is_refused_as_the_out_dir_and_keeps_its_files(self):
        out, _, _ = self.score(str(ONE), self.a_pass(), self.readings('after'))
        report = read(os.path.join(out, 'only-pages.json'))
        with self.assertRaisesRegex(op.Refused, 'is the BEFORE pass itself'): op.score(out, self.readings('again'), str(ONE), out)
        self.assertEqual(read(os.path.join(out, 'only-pages.json')), report)

    def test_the_before_out_dir_is_refused_as_the_working_folder_of_the_out_dir(self):
        out, _, _ = self.score(str(ONE), self.a_pass(), self.readings('after'))
        report = read(os.path.join(out, 'only-pages.json'))
        working = out + '.unfinished'; os.makedirs(working)
        with self.assertRaisesRegex(op.Refused, 'is the BEFORE pass itself'): op.refuse_out_dir(out, {'out': working})
        self.assertEqual(read(os.path.join(out, 'only-pages.json')), report)

    def test_a_run_that_is_refused_leaves_no_earlier_report_behind(self):
        before = self.a_pass()
        out, _, _ = self.score(str(ONE), before, self.readings('after'))
        spoiled = self.readings('spoiled')
        write(os.path.join(spoiled, A, 'run.json'), {'workers': [{'failure': 'killed', 'startup': {'chromium': A}}]})
        with self.assertRaisesRegex(op.Refused, 'is spoiled'): op.score(out, spoiled, str(ONE), before)
        self.assertEqual([n for n in os.listdir(out) if n.startswith('only-pages')], [])

    def test_the_linux_readings_of_the_callers_shell_are_not_scored_beside(self):
        stray = os.path.join(self.root, 'stray')
        write(os.path.join(stray, 'times.json'), {})
        with mock.patch.dict(os.environ, {'LINUX_READINGS': stray}): _, _, result = self.score(str(ONE), self.a_pass(), self.readings('after'))
        self.assertEqual(result['asked'][0]['builds'][A]['after']['agreed'], 4)


class AMessageAndNoTraceback(Made):
    def refused(self, *more, out='out', after=None):
        code, _, err = self.cli('score', os.path.join(self.root, out), '--readings', after or self.readings('after'), '--only', str(ONE), '--before', self.a_pass(), *more)
        self.assertEqual(code, 2)
        return err

    def test_a_report_that_is_cut_short(self):
        after = self.readings('after')
        with open(os.path.join(after, A, 'report.json'), 'w') as f: f.write('{"suites": [')
        self.assertIn('only_pages.py: ', self.refused(after=after))

    def test_an_out_dir_that_is_a_file(self):
        write(os.path.join(self.root, 'file'), {})
        self.assertIn('is not a directory', self.refused(out='file'))


class Selectors(Made):
    FIGURE = figure_with([('unexplained, stops', {TWO: 3, GUARD: 1}), ('unexplained, links', {ONE: 2}), ('no counterpart, links', {GUARD: 2})],
                         secondary=[{'reading': 'devtools-linux', 'classes': [{'group': 'unexplained, stops', 'pages': {address(ONE): 100}}]}])

    def asked(self, selector): return op.selection(selector, self.a_pass(figure=self.FIGURE))[1]

    def test_worst_takes_the_pages_with_the_most_misses_over_the_primary_rounds_and_a_tie_goes_to_the_lower_port(self):
        self.assertEqual(self.asked('worst:1'), [TWO])      # 6 misses; 18003 has 6 too
        self.assertEqual(self.asked('worst:3'), [TWO, GUARD, ONE])

    def test_cause_takes_a_whole_group_or_the_part_before_its_comma(self):
        self.assertEqual(self.asked('cause:unexplained, stops'), [TWO, GUARD])
        self.assertEqual(self.asked('cause:unexplained'), [ONE, TWO, GUARD])

    def test_a_selector_that_chooses_no_page_is_refused(self):
        with self.assertRaisesRegex(op.Refused, 'chooses no page'): op.selection('worst:2', self.a_pass(figure=figure_with([])))

    def test_an_unknown_cause_is_refused_with_the_passs_causes(self):
        with self.assertRaisesRegex(op.Refused, "cause 'order'; its causes are: no counterpart, links; unexplained, links; unexplained, stops"): self.asked('cause:order')

    def test_a_before_with_no_figure_leaves_worst_to_the_last_full_pass(self):
        full = self.a_pass('full', figure=self.FIGURE)
        write(op.last_full_file(), {'out': full})
        self.assertEqual(op.selection('worst:1', self.a_pass('short'))[1], [TWO])

    def test_select_prints_the_before_pass_the_ports_asked_for_and_the_guard_ports(self):
        before = self.a_pass()
        code, out, _ = self.cli('select', f'{ONE},{TWO}', '--before', before)
        self.assertEqual((code, out.splitlines()), (0, [before, f'{ONE},{TWO}', str(GUARD)]))

    def test_a_port_no_page_of_the_set_is_served_on_is_refused(self):
        code, _, err = self.cli('select', '18999', '--before', self.a_pass())
        self.assertEqual(code, 2); self.assertIn('no page of the set is served on port 18999', err)


class WhatCannotBeCompared(Made):
    def test_a_page_not_compared_on_one_side_says_so_and_shows_no_counts_for_it(self):
        _, text, result = self.score(str(ONE), self.a_pass(), self.readings('after', {ONE: None}))
        found = result['asked'][0]['builds'][A]
        self.assertEqual((found['after'], found['before']['units'], found['gained'], found['left']), ({'not': 'no passive reading'}, 4, [], []))
        self.assertIn('after not compared: no passive reading', text)

    def test_a_page_whose_fleet_record_changed_is_not_compared_before(self):
        before = self.a_pass()
        manifest = os.path.join(before, 'scored', 'round-a', r2.MANIFEST)
        name = r2.names_of(address(ONE))[0]
        with open(manifest) as f: lines = f.read().splitlines()
        with open(manifest, 'w') as f: f.write(''.join(('0' * 64 + f'  {name}' if line.endswith(name) else line) + '\n' for line in lines))
        _, _, result = self.score(f'{ONE},{TWO}', before, self.readings('after'))
        self.assertEqual(result['asked'][0]['builds'][A]['before'], {'not': 'not comparable, the fleet record changed'})
        self.assertEqual(result['asked'][1]['builds'][A]['before']['agreed'], 4)

    def test_a_build_read_on_one_side_only_is_compared_on_neither(self):
        _, text, result = self.score(str(ONE), self.a_pass(), self.readings('after', builds=(A,)))
        self.assertEqual((result['builds'], list(result['asked'][0]['builds'])), ([A], [A]))
        self.assertIn(f'warning: {B} was read on one side only', text)

    def test_a_before_whose_readings_are_gone_is_refused(self):
        before = self.a_pass()
        shutil.rmtree(os.path.join(self.root, 'readings-before'))
        code, _, err = self.cli('select', str(ONE), '--before', before)
        self.assertEqual(code, 2); self.assertIn('are gone', err)

    def test_with_no_before_named_and_no_last_full_pass_both_ways_out_are_named(self):
        code, _, err = self.cli('score', os.path.join(self.root, 'out'), '--readings', self.readings('after'), '--only', str(ONE))
        self.assertEqual(code, 2)
        self.assertIn('--before <out dir>', err); self.assertIn('only_pages.py remember <out dir>', err)
        self.assertFalse(os.path.exists(os.path.join(self.root, 'out')))

    def test_the_report_says_that_before_is_no_ancestor_of_head_or_had_uncommitted_changes(self):
        _, text, _ = self.score(str(ONE), self.a_pass(told={'commit': '0' * 40 + '+changes'}), self.readings('after'))
        self.assertIn('warning: BEFORE was read at 0000000000, which is not an ancestor of HEAD', text)
        self.assertIn('warning: BEFORE was read with uncommitted changes', text)


class TheReaderIsNamed(Made):
    OWN = {'screenReaderBackend': 'own', 'guidepupVersion': 'none', 'screenReaderVersion': '2026.3.2', 'workerCode': 'f7b06d4e'}
    OLD = {'guidepupVersion': '0.24.0', 'screenReaderVersion': '2025.1', 'workerCode': '5936b675'}

    def read_with(self, by_port):
        """Packs each round's records again, those of a port of `by_port` with that environment."""
        for name, ports in self.rounds.items():
            records = os.path.join(self.root, f'records-{name}')
            for port in ports:
                made = record(HEADINGS); made['capture']['environment'] = by_port.get(port, {})
                for n in r2.names_of(address(port)): write(os.path.join(records, n), made)
            r2.pack(records, os.path.join(self.root, name))

    def named(self, by_port, only=str(ONE)):
        self.read_with(by_port)
        _, text, result = self.score(only, self.a_pass(), self.readings('after'))
        return [line for line in text.splitlines() if line.startswith('FLEET RECORDS:')], result['fleetRecords']

    def test_our_own_reader_by_the_backend_the_record_says(self):
        lines, field = self.named({ONE: self.OWN, GUARD: self.OWN})
        self.assertEqual(lines, ['FLEET RECORDS: own reader, NVDA 2026.3.2, worker code f7b06d4e (4 records)'])
        self.assertEqual(field, [{'reader': 'own', 'nvda': '2026.3.2', 'workerCode': 'f7b06d4e', 'records': 4}])

    def test_an_old_record_that_names_only_its_guidepup(self):
        self.assertEqual(self.named({ONE: self.OLD, GUARD: self.OLD})[0], ['FLEET RECORDS: guidepup reader, NVDA 2025.1, worker code 5936b675 (4 records)'])

    def test_a_record_that_says_neither(self):
        self.assertEqual(self.named({ONE: {'guidepupVersion': 'none'}, GUARD: {'guidepupVersion': 'none'}})[0], ['FLEET RECORDS: reader not said, NVDA not said, worker code not said (4 records)'])

    def test_a_mix_is_one_line_that_lists_each_the_kind_with_the_most_records_first(self):
        lines = self.named({ONE: self.OWN, TWO: self.OWN, GUARD: self.OLD}, f'{ONE},{TWO}')[0]
        self.assertEqual(lines, ['FLEET RECORDS: own reader, NVDA 2026.3.2, worker code f7b06d4e (4 records); guidepup reader, NVDA 2025.1, worker code 5936b675 (2 records)'])

    def test_no_page_that_was_not_scored_is_counted(self):
        field = self.named({ONE: self.OWN, TWO: {}, GUARD: self.OWN})[1]      # TWO is neither asked for nor the guard
        self.assertEqual([kind['records'] for kind in field], [4])


class Remember(Made):
    def test_a_remembered_full_pass_is_the_default_before(self):
        full = self.a_pass('full', figure=figure_with([]), told={'commit': 'abc', 'full': 'after a batch'})
        code, _, err = self.cli('remember', full)
        self.assertEqual((code, err), (0, ''))
        told = json.loads(read(op.last_full_file()))
        self.assertEqual((told['out'], told['pass'], told['commit'], told['reason']), (full, 'full', 'abc', 'after a batch'))
        self.assertEqual(op.before_of(None)['out'], full)

    def refused(self, out):
        code, _, err = self.cli('remember', out)
        self.assertEqual(code, 2); self.assertFalse(os.path.exists(op.last_full_file()))
        return err

    def test_an_only_run_a_replay_and_a_score_only_run_are_not_remembered(self):
        for name, told in (('only', {'only': '18001'}), ('replay', {'replay': True}), ('scored', {'scoreOnly': True})):
            self.assertIn('is not a full pass', self.refused(self.a_pass(name, figure=figure_with([]), told=told)))

    def test_a_pass_with_a_build_it_set_out_to_read_and_did_not_is_not_remembered(self):
        full = self.a_pass('full', figure={'readings': [{'build': A, 'reading': 'devtools-linux', 'classes': []}]}, builds=(A,))
        for build in (A, B):
            with open(os.path.join(full, f'read-{build}.log'), 'w') as f: f.write('')
        self.assertIn(f'no figure of {B}', self.refused(full))


class GuardSet(unittest.TestCase):
    def test_every_guard_page_is_a_page_of_a_primary_round(self):
        ports = op.guard_ports()
        self.assertEqual(len(ports), 6)
        dl.only_ports(op.set_pages(), ports)      # refuses a port that no page of a primary round is served on


if __name__ == '__main__': unittest.main()
