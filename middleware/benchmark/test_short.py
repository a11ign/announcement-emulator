"""A11-1231: the short comparison, over stand-in runs on a stand-in clock: no side is run, no browser is opened and no real time passes."""
import contextlib, io, json, lzma, os, pathlib, sys, tempfile, threading, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import browser, compare, judge, propose, replay_driver, report, short, sides      # noqa: E402

CASES = ('form-100', 'mixed-1000')
TABLE = {'form-100': {'quick': True, 'tests': 1, 'workers': 1, 'timeoutMs': 120000}, 'focus-500': {'quick': False, 'tests': 1, 'workers': 1, 'timeoutMs': 120000}, browser.REPORTING: {'quick': False}}


class Clock:
    def __init__(self): self.at = 0.0
    def __call__(self): return self.at


class Runs:
    """`sides.drive` over made figures. Each run takes `seconds` of the stand-in clock and is ended at its limit."""
    def __init__(self, seconds=1.0, cpu=lambda side, n: 1.0, peak=lambda side, n: 100, words=lambda side: 'a', calls=lambda side: 100):
        self.clock, self.cpu, self.peak, self.words, self.calls = Clock(), cpu, peak, words, calls
        self.seconds = seconds if callable(seconds) else lambda mode, side: seconds
        self.made, self.limits, self.under_way, self.most = [], [], 0, 0
        self.lock, self.beside = threading.Lock(), None

    def drive(self, mode, side, cases, inputs, limit=None):
        name = side.spec
        with self.lock:
            n = sum(made[:3] == (mode, name, cases[0]) for made in self.made)
            self.made.append((mode, name, cases[0])); self.limits.append(limit)
            self.under_way += 1; self.most = max(self.most, self.under_way)
        try:
            if self.beside and mode != 'count':
                with contextlib.suppress(threading.BrokenBarrierError): self.beside.wait()      # held until another run is under way beside it
            took = self.seconds(mode, name)
            with self.lock: self.clock.at += min(took, limit)
            if took > limit: raise sides.DidNotFinish(limit)
            answer = {'records': [{'kind': 'speech', 'text': self.words(name)}], 'stats': {}}
            if mode == 'count': return {'cases': {cases[0]: {'conversion': {'calls': self.calls(name), 'nodes': 10}, 'replay': {'calls': 100, 'parts': {}, 'answer': answer}}}}
            replay = {'cold': {'wall': [2.0], 'cpu': [self.cpu(name, n)], 'latency': [0.01] * 25}, 'answer': answer}
            return {'cases': {cases[0]: {'replay': replay}}, 'peakBytes': 999, 'peakAnonBytes': self.peak(name, n)}
        finally:
            with self.lock: self.under_way -= 1


class Stand(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.inputs, layout = os.path.join(self.folder, 'inputs'), os.path.join(self.folder, 'layout')
        os.makedirs(self.inputs); os.makedirs(layout)
        for case in CASES: self.put(os.path.join(self.inputs, f'{case}.raw.json.xz'), case)
        self.put(os.path.join(layout, 'bundle.json'), '{}')
        os.symlink('/nowhere', os.path.join(layout, 'dangling'))      # a full layout holds some
        self.both = {name: sides.Side(name, f'/{name}', {'middleware/runtime/replay.py': name}, None, layout) for name in ('base', 'candidate')}
        for name, kept in (('STORE', 'kept'), ('SELF_RUNS', 'self-runs.jsonl')):
            patch = mock.patch.object(short.kept_base, name, os.path.join(self.folder, kept)); patch.start(); self.addCleanup(patch.stop)

    def put(self, path, text): pathlib.Path(path).write_text(text)

    def compare(self, runs, *options, jobs='1', anonymous=True, cases=CASES, live=(), record=lambda case: None):
        args = compare.parser().parse_args(['base', 'candidate', *options])
        args.inputs = self.inputs
        compare.resolved(args)
        self.said, self.saved = [], []
        environ = {name: value for name, value in os.environ.items() if name != 'ATOMAUT_BUDGET_JOBS'}
        if jobs: environ['ATOMAUT_BUDGET_JOBS'] = jobs
        chosen = {'replay': list(cases), 'heavy': [], 'browser': list(live), 'table': TABLE}
        with mock.patch.dict(os.environ, environ, clear=True), mock.patch.object(sides, 'drive', runs.drive), mock.patch.object(sides, 'gives_anonymous', lambda: anonymous):
            clock = short.Clock(args.minutes, runs.clock)
            short.measure(args, self.both, chosen, lambda line: self.said.append((line, len(self.saved), len(runs.made))), lambda found: self.saved.append(json.loads(json.dumps(found))), clock, record, [], 'a processor')
        return self.saved[-1]

    def verdicts(self, found): return {each['figure']: each['verdict'] for each in found['figures']}


class TheClock(Stand):
    def test_it_ends_in_time_writes_what_it_has_and_names_what_is_missing(self):
        runs = Runs(seconds=50)
        found = self.compare(runs)
        self.assertLessEqual(runs.clock.at, 600 - short.WRITING)
        self.assertEqual(found['exit'], judge.UNDECIDED)
        self.assertIn('form-100 processor time', self.verdicts(found))
        self.assertTrue(any(line.startswith('mixed-1000 replay') for line in found['notMeasured']), found['notMeasured'])

    def test_no_pair_is_started_that_the_time_left_does_not_hold_with_a_fifth_more(self):
        runs = Runs(seconds=lambda mode, side: 1 if mode == 'count' else 100)
        self.compare(runs, '--minutes', '7', cases=CASES[:1])      # 415 s to spend: a pair is 200 s, and after one 213 s are left, under the 240 a second is held to
        self.assertEqual(sum(mode == 'once' for mode, _, _ in runs.made), 2)

    def test_every_run_is_limited_to_what_is_left(self):
        runs = Runs(seconds=10)
        self.compare(runs, cases=CASES[:1])
        self.assertEqual(runs.limits[:3], [595, 585, 575])

    def test_a_candidate_that_alone_does_not_finish_is_worse_and_one_that_was_only_out_of_time_is_not_measured(self):
        hung = self.compare(Runs(seconds=lambda mode, side: 10000 if (mode, side) == ('once', 'candidate') else 1), cases=CASES[:1])
        self.assertEqual((hung['exit'], len(hung['hung'])), (judge.SOMETHING_SLOWER, 1))
        late = self.compare(Runs(seconds=lambda mode, side: 250 if mode == 'once' else 1), '--fresh', cases=CASES[:1])
        self.assertEqual((late['exit'], late['hung']), (judge.UNDECIDED, []))

    def test_a_candidate_that_hangs_is_worse_also_where_the_base_is_kept(self):
        for options in ((), ('--only', 'memory')):
            self.compare(Runs(), *options, cases=CASES[:1])
            again = self.compare(Runs(seconds=lambda mode, side: 10000 if side == 'candidate' else 1), *options, cases=CASES[:1])
            self.assertEqual((again['exit'], len(again['hung'])), (judge.SOMETHING_SLOWER, 1), (options, again['notMeasured']))

    def test_a_result_saved_before_the_end_never_reads_as_a_pass(self):
        self.compare(Runs())
        unfinished = [each for each in self.saved if each['notMeasured']]
        self.assertGreater(len(unfinished), 3)
        self.assertEqual({each['exit'] for each in unfinished}, {judge.UNDECIDED})
        self.assertEqual(self.saved[-1]['exit'], judge.NOTHING_SLOWER)


class ThePairs(Stand):
    def test_each_pair_is_told_and_written_before_the_next_starts(self):
        runs = Runs()
        self.compare(runs, cases=CASES[:1])
        told = [(line, saved, made) for line, saved, made in self.said if 'pair ' in line and 'stopped' not in line]
        self.assertEqual([made for _, _, made in told], [4, 6, 8])      # two counts, then two runs a pair
        for n, (_, saved, _) in enumerate(told): self.assertEqual(self.saved[saved]['pairsRun'], {'form-100 replay': n + 1})

    def test_a_clear_case_stops_at_three_pairs_and_one_that_is_not_goes_to_the_most(self):
        slower, unsteady = lambda side, n: 1.2 if side == 'candidate' else 1.0, lambda side, n: 1.2 if side == 'candidate' and n % 2 else 1.0
        for options, cpu, jobs, pairs in (((), lambda side, n: 1.0, '1', 3), ((), slower, '2', 3), ((), slower, '1', 5), ((), unsteady, '2', 5), (('--pairs', '4'), unsteady, '2', 4)):
            found = self.compare(Runs(cpu=cpu), '--fresh', *options, jobs=jobs)
            self.assertEqual(found['pairsRun'], {'form-100 replay': pairs, 'mixed-1000 replay': pairs}, (options, jobs, pairs))

    def test_processor_time_needs_five_pairs_to_be_worse_where_the_halves_ran_one_after_the_other(self):
        slower = lambda side, n: 1.2 if side == 'candidate' else 1.0
        for jobs, pairs, verdict in (('2', '3', judge.WORSE), ('1', '4', judge.NO_DIFFERENCE), ('1', '5', judge.WORSE)):
            found = self.compare(Runs(cpu=slower), '--pairs', pairs, '--fresh', jobs=jobs, cases=CASES[:1])
            self.assertEqual(self.verdicts(found)['form-100 processor time'], verdict, (jobs, pairs))
            status = judge.SOMETHING_SLOWER if verdict == judge.WORSE else judge.UNDECIDED      # past the difference in too few pairs is no pass
            self.assertEqual(found['exit'], status, (jobs, pairs))

    def test_the_halves_of_a_pair_run_at_the_same_moment_only_with_two_jobs_and_anonymous_memory(self):
        for jobs, anonymous, most in (('2', True, 2), ('1', True, 1), (None, True, 1), ('2', False, 1)):      # only the timed runs are held at the barrier
            runs = Runs()
            runs.beside = threading.Barrier(2, timeout=0.2)
            self.compare(runs, '--fresh', jobs=jobs, anonymous=anonymous, cases=CASES[:1])
            self.assertEqual(runs.most, most, (jobs, anonymous))

    def test_with_one_job_the_side_that_goes_first_changes_from_pair_to_pair(self):
        runs = Runs()
        self.compare(runs, cases=CASES[:1])
        self.assertEqual([side for mode, side, _ in runs.made if mode == 'once'], ['base', 'candidate', 'candidate', 'base', 'base', 'candidate'])

    def test_memory_is_the_anonymous_share_where_the_kernel_gives_it(self):
        peak = lambda side, n: 120 if side == 'candidate' else 100
        self.assertEqual(self.verdicts(self.compare(Runs(peak=peak), cases=CASES[:1]))['form-100 peak memory'], judge.WORSE)
        self.assertEqual(self.verdicts(self.compare(Runs(peak=peak), anonymous=False, cases=CASES[:1]))['form-100 peak memory'], judge.NO_DIFFERENCE)

    def test_a_word_that_differs_is_told(self):
        found = self.compare(Runs(words=lambda side: side), cases=CASES[:1])
        self.assertEqual(found['sameAsBase'], 'no')
        self.assertTrue(any('records missing' in line for line in found['differences']))

    def test_a_count_over_its_limit_fails_and_a_worse_count_within_it_does_not(self):
        for calls, status in ((110, judge.NOTHING_SLOWER), (130, judge.SOMETHING_SLOWER)):
            found = self.compare(Runs(calls=lambda side: calls if side == 'candidate' else 100), '--fresh', cases=CASES[:1])
            self.assertEqual((self.verdicts(found)['form-100 conversion calls'], found['exit']), (judge.WORSE, status))

    def test_pairs_far_apart_on_both_sides_of_one_are_inconclusive(self):
        found = self.compare(Runs(cpu=lambda side, n: (1.2, 0.8)[n % 2] if side == 'candidate' else 1.0), cases=CASES[:1])
        self.assertEqual(found['exit'], judge.UNDECIDED)

    def test_a_stage_a_side_lacks_is_not_comparable(self):
        runs = Runs()
        drive = runs.drive
        def lacking(mode, side, *args):
            found = drive(mode, side, *args)
            if mode == 'once': found['cases'][args[0][0]]['replay'] = {'missing': 'AttributeError: gone'}
            return found
        runs.drive = lacking
        found = self.compare(runs, cases=CASES[:1])
        self.assertEqual(found['exit'], judge.UNDECIDED)
        self.assertTrue(any('not comparable' in line for line in found['incomparable']))


class TheKeptBase(Stand):
    def bases(self, runs): return [mode for mode, side, _ in runs.made if side == 'base']

    def test_the_counts_of_the_base_are_not_made_again_and_its_processor_time_always_is(self):
        self.compare(Runs(), cases=CASES[:1])
        again = Runs()
        found = self.compare(again, cases=CASES[:1])
        self.assertEqual(self.bases(again), ['once'] * 3)
        self.assertTrue(any('the counts of the base' in line for line in found['kept']), found['kept'])
        self.assertEqual(found['sameAsBase'], 'yes')

    def test_fresh_measures_the_base_again(self):
        self.compare(Runs(), cases=CASES[:1])
        again = Runs()
        found = self.compare(again, '--fresh', cases=CASES[:1])
        self.assertIn('count', self.bases(again))
        self.assertEqual(found['kept'], [])

    def test_memory_alone_runs_the_candidate_once_and_the_base_only_where_none_is_kept(self):
        first = Runs(peak=lambda side, n: 120 if side == 'candidate' else 100)
        found = self.compare(first, '--only', 'memory')
        self.assertEqual(sorted(first.made), sorted(('once', side, case) for side in ('base', 'candidate') for case in CASES))
        self.assertEqual(self.verdicts(found), {f'{case} peak memory': judge.WORSE for case in CASES})
        again = Runs(peak=lambda side, n: 103)
        found = self.compare(again, '--only', 'memory')
        self.assertEqual(sorted(again.made), [('once', 'candidate', case) for case in CASES])
        self.assertEqual((set(self.verdicts(found).values()), found['exit']), ({judge.NO_DIFFERENCE}, judge.NOTHING_SLOWER))

    def test_memory_alone_keeps_the_words_of_the_base(self):
        self.compare(Runs(), '--only', 'memory', cases=CASES[:1])
        self.assertEqual(self.compare(Runs(words=lambda side: 'b'), '--only', 'memory', cases=CASES[:1])['sameAsBase'], 'no')

    def test_memory_alone_runs_the_cases_side_by_side_up_to_the_jobs(self):
        for jobs, most in (('4', 4), ('1', 1)):
            runs = Runs()
            runs.beside = threading.Barrier(4, timeout=0.2)
            self.compare(runs, '--only', 'memory', '--fresh', jobs=jobs)
            self.assertEqual(runs.most, most)

    def test_a_memory_run_the_clock_ends_is_not_measured(self):
        found = self.compare(Runs(seconds=10000), '--only', 'memory', cases=CASES[:1])
        self.assertEqual(found['exit'], judge.UNDECIDED)
        self.assertTrue(any(line.startswith('form-100 memory: the time ran out') for line in found['notMeasured']), found['notMeasured'])


class OneCodeAgainstItself(Stand):
    SLOWER = staticmethod(lambda side, n: 1.2 if side == 'candidate' else 1.0)

    def one_code(self): self.both = {name: side._replace(hashes=self.both['base'].hashes) for name, side in self.both.items()}

    def processor(self, found): return next(each for each in found['figures'] if each['figure'] == 'form-100 processor time')

    def test_a_false_worse_of_one_code_raises_that_figure_for_the_calls_that_follow(self):
        self.one_code()
        first = self.compare(Runs(cpu=self.SLOWER), cases=CASES[:1])
        self.assertEqual((self.processor(first)['verdict'], first['raised']), (judge.WORSE, {}))
        second = self.compare(Runs(cpu=self.SLOWER), cases=CASES[:1])
        self.assertEqual((self.processor(second)['verdict'], self.processor(second)['least'], second['exit']), (judge.NO_DIFFERENCE, 0.2, judge.NOTHING_SLOWER))
        self.assertIn('form-100 processor time', second['raised'])
        beside = self.compare(Runs(cpu=self.SLOWER), jobs='2', cases=CASES[:1])      # what alternated pairs showed says nothing of pairs side by side
        self.assertEqual(self.processor(beside)['verdict'], judge.WORSE)

    def test_two_codes_raise_nothing(self):
        self.compare(Runs(cpu=self.SLOWER), cases=CASES[:1])
        again = self.compare(Runs(cpu=self.SLOWER), cases=CASES[:1])
        self.assertEqual((self.processor(again)['verdict'], again['raised']), (judge.WORSE, {}))
        self.assertFalse(os.path.exists(short.kept_base.SELF_RUNS))

    def test_every_figure_of_one_code_is_kept_also_where_nothing_was_told(self):
        self.one_code()
        self.compare(Runs(), cases=CASES[:1])
        self.compare(Runs(), '--only', 'memory', cases=CASES[:1])
        kept = [each['figure'] for each in short.kept_base.SelfRuns('a processor').read()]
        self.assertEqual((kept.count('form-100 processor time'), kept.count('form-100 peak memory')), (1, 2))
        self.assertEqual(short.kept_base.SelfRuns('another processor').read(), [])

    def test_the_browser_half_is_one_code_only_at_one_clean_commit(self):
        for commits, kept in ((('a', 'a'), True), (('a+changes', 'a+changes'), False), (('a', 'b'), False), ((None, None), False)):
            comparison = short.Comparison(compare.parser().parse_args(['base']), {name: side._replace(commit=commit) for (name, side), commit in zip(self.both.items(), commits)}, None, print, print, [], 'p')
            self.assertEqual(comparison.one_code(browser_half=True), kept, commits)


class TheMemoryReading(unittest.TestCase):
    def test_what_the_host_swapped_out_is_still_the_process_s_own(self):
        lines = {'Pss': 300, 'Pss_Anon': 200, 'SwapPss': 50}
        with mock.patch.object(sides, 'rollup', lambda pid, *names: [lines[name] for name in names]), mock.patch.object(sides, 'processes', lambda: ({}, None)):
            self.assertEqual(sides.held_by_tree(1), (300, 250))


class TheDriversOwnMemory(unittest.TestCase):
    """What the driver holds for itself is read as the side's memory, so a run of the replay holds no more of its inputs than it must."""
    def test_the_inputs_are_unpacked_a_piece_at_a_time_and_the_browser_s_answers_only_where_converted(self):
        pieces = []
        with tempfile.TemporaryDirectory() as inputs, tempfile.TemporaryDirectory() as work:
            with lzma.open(os.path.join(inputs, 'a.session.jsonl.xz'), 'wb') as f: f.write(b'x' * 3_000_000)
            read = lzma.LZMAFile.read
            with mock.patch.object(lzma.LZMAFile, 'read', lambda self, size=-1: pieces.append(size) or read(self, size)):
                case = replay_driver.Case(inputs, 'a', work)      # no raw answers there: they are not opened
            self.assertEqual(os.path.getsize(case.session), 3_000_000)
        self.assertTrue(pieces and all(0 < size < 3_000_000 for size in pieces), pieces)


class TheJobs(unittest.TestCase):
    def test_never_more_than_the_budget_gave_and_one_where_nothing_says(self):
        for asked, given, jobs in ((None, None, 1), (3, None, 3), (None, '4', 4), (8, '2', 2), (1, '4', 1)):
            self.assertEqual(short.jobs_of(asked, {'ATOMAUT_BUDGET_JOBS': given} if given else {}), jobs, (asked, given))


class TheForms(unittest.TestCase):
    def args(self, *options):
        args = compare.parser().parse_args(['base', *options])
        compare.resolved(args)
        return args

    def test_which_flag_gives_which_form(self):
        for options, short_form, pairs in (((), True, 5), (('--quick',), True, 5), (('--long',), False, 7), (('--full',), False, 7), (('--counts-only',), False, 7)):
            args = self.args(*options)
            self.assertEqual((compare.is_short(args), args.pairs), (short_form, pairs), options)
        self.assertEqual((self.args().minutes, self.args().form), (10, 'sweeps'))

    def test_an_option_of_the_short_form_is_refused_in_the_long_one(self):
        for option in (('--only', 'memory'), ('--form', 'nosweeps'), ('--minutes', '3'), ('--jobs', '2'), ('--fresh',)):
            with self.assertRaises(sides.Failed, msg=option): self.args('--long', *option)

    def chosen(self, *options):
        found = short.chosen_cases(self.args(*options), ['form-100', 'mixed-1000', 'mixed-2000'], ['nodes-10000'], TABLE)
        return found['replay'], found['heavy'], found['browser']

    def test_the_small_cases_alone_are_run_unless_others_are_named(self):
        self.assertEqual(self.chosen(), (['form-100', 'mixed-1000'], [], []))
        self.assertEqual(self.chosen('--case', 'nodes-10000', '--case', 'mixed-2000'), (['mixed-2000'], ['nodes-10000'], []))
        self.assertEqual(self.chosen('--half', 'browser'), ([], [], ['form-100']))
        self.assertEqual(self.chosen('--case', 'focus-500'), ([], [], ['focus-500']))
        self.assertEqual(self.chosen('--only', 'memory', '--case', 'mixed-2000'), (['mixed-2000'], [], []))
        for options in (('--case', 'focus-500', '--half', 'replay'), ('--only', 'memory', '--half', 'browser'), ('--only', 'memory', '--case', 'focus-500'), ('--case', 'none')):
            with self.assertRaises(sides.Failed, msg=options): self.chosen(*options)


def live_run(seconds, cpu, words='a'):
    return {'cpuPerAnnouncement': cpu, 'peakAnonBytes': 100, 'latency': {'cold': [0.1], 'warm': [0.1]}, 'wall': seconds, 'drain': 1.0, 'shutdown': 1.0, 'transferBytes': 10, 'nodes': 5, 'words': [['a test', words]],
            'losses': dict.fromkeys(browser.LOSSES, 0), 'failedTests': [], 'missing': []}


class TheBrowserHalf(Stand):
    def live(self, one_run, *options, case='form-100'):
        with mock.patch.object(browser, 'prepare', lambda side, into: side.spec), mock.patch.object(browser, 'one_run', one_run):
            return self.compare(Runs(), '--half', 'browser', *options, cases=(), live=[case])

    def test_a_pair_is_one_form_of_two_sides_with_no_control_and_no_two_runs_overlap(self):
        made, under_way = [], []
        def one_run(case, table, prepared, form, within):
            under_way.append(1); made.append((prepared, form, len(under_way))); under_way.pop()
            return live_run(5.0, 0.2 if prepared == 'candidate' else 0.1)
        found = self.live(one_run, '--form', 'nosweeps')
        self.assertEqual(made, [(side, 'nosweeps', 1) for side in ('base', 'candidate', 'candidate', 'base', 'base', 'candidate', 'candidate', 'base', 'base', 'candidate')])      # five pairs: one run at a time
        self.assertEqual(self.verdicts(found)['form-100 nosweeps CPU per announcement'], judge.WORSE)
        self.assertEqual((found['exit'], found['sameAsBase']), (judge.SOMETHING_SLOWER, 'yes'))

    def test_words_that_differ_and_a_run_the_clock_ends_are_told(self):
        found = self.live(lambda case, table, prepared, form, within: live_run(5.0, 0.1, prepared))
        self.assertEqual(found['sameAsBase'], 'no')

        def ended(case, table, prepared, form, within): raise sides.DidNotFinish(within)
        found = self.live(ended)
        self.assertEqual(found['exit'], judge.UNDECIDED)
        self.assertTrue(any('form-100 (browser)' in line for line in found['notMeasured']))

    def test_a_browser_test_that_reaches_its_own_limit_on_the_candidate_alone_did_not_finish(self):
        runs = []
        def one_run(case, table, prepared, form, within):
            runs.append(prepared)
            if prepared == 'candidate': raise sides.DidNotFinish(0.5)      # far sooner than the clock
            return live_run(5.0, 0.1)
        self.assertEqual(self.live(one_run)['exit'], judge.SOMETHING_SLOWER)

    def test_the_own_limit_counts_though_it_is_under_three_times_what_the_base_took(self):
        runs = Runs()
        def one_run(case, table, prepared, form, within):
            if prepared == 'candidate': raise sides.DidNotFinish(120)      # the base takes 100 s here
            runs.clock.at += 100
            return live_run(100.0, 0.1)
        with mock.patch.object(browser, 'prepare', lambda side, into: side.spec), mock.patch.object(browser, 'one_run', one_run):
            found = self.compare(runs, '--half', 'browser', cases=(), live=['form-100'])
        self.assertEqual(found['exit'], judge.SOMETHING_SLOWER)
        self.assertTrue(any('only the candidate did not finish' in line for line in found['hung']), found['hung'])

    def test_reports_without_their_predictions_are_no_pass_though_both_sides_lack_them(self):
        for reported in (900, None):
            found = self.live(lambda case, table, prepared, form, within: {'drain': 1.0, 'peakBytes': 100, 'reported': reported, 'missing': []}, case=browser.REPORTING)
            self.assertEqual((found['exit'], found['sameAsBase']), (judge.UNDECIDED, 'not measured'), reported)

    def test_the_reporting_case_has_its_own_figures(self):
        found = self.live(lambda case, table, prepared, form, within: {'drain': 1.0, 'peakBytes': 100, 'reported': 1000, 'missing': []}, case=browser.REPORTING)
        self.assertEqual(set(self.verdicts(found)), {'reporting-1000 end of run in the reporter', 'reporting-1000 peak memory of the reporter'})


class TheReport(Stand):
    def result(self, *options, **made):
        found = self.compare(Runs(**made), *options, cases=CASES[:1])
        return {'sides': {name: {'commit': name, 'hash': name} for name in ('base', 'candidate')}, 'machine': {'processor': 'p', 'cores': 1, 'memoryBytes': 1, 'load': [0]}, 'versions': {'python': '3', 'chromium': '1'},
                'agreementWithNvda': 'not measured', 'memoryMethod': 'm', 'settings': {'suite': 'quick', 'short': True, 'minutes': 10, 'only': None, 'half': None, 'pairs': 5, 'cases': ['form-100'], 'browserCases': {}, 'browserForm': 'sweeps'}, **found}

    def test_the_answer_says_in_words_which_form_ran_and_what_it_could_not_tell(self):
        for jobs, options, said in (('1', (), 'the short form, the halves of each pair one after the other. A change of processor time under 8%, or of peak memory under 2%, was not told'),
                                    ('2', (), 'the halves of each pair side by side. A change of processor time under 5%, or of peak memory under 2%, was not told'),
                                    ('1', ('--only', 'memory'), 'the short form, peak memory alone. A change of peak memory under 5% was not told')):
            found = self.compare(Runs(), *options, '--fresh', jobs=jobs, cases=CASES[:1])
            result = {'settings': {'only': 'memory' if options else None}, **found}
            self.assertIn(said, report.told_words(result))
            self.assertIn('does not mean "the same"', report.told_words(result))
        self.assertIn('This was the short form, the halves', report.markdown(self.result()))

    def test_it_says_each_verdict_with_its_spread_and_the_pairs(self):
        text = report.markdown(self.result(cpu=lambda side, n: 1.2 if side == 'candidate' else 1.0))
        self.assertIn('# Foresay comparison, short form: something worse', text)
        self.assertIn('| form-100 processor time | 5 | 1000.00 ms | 1200.00 ms | 1.200 | 1.200 to 1.200 | worse |', text)

    def test_a_result_from_before_the_short_form_is_repeated_by_the_long_one(self):
        made = self.result()
        made['settings'] = {'suite': 'quick', 'pairs': 7, 'cases': ['form-100'], 'browserCases': {}, 'half': None}
        self.assertIn('compare.py base candidate --long --pairs 7', propose.command_of(made))

    def test_a_proposal_from_a_short_result_repeats_the_same_measurement(self):
        text = propose.proposal(self.result())
        self.assertIn('compare.py base candidate --quick --minutes 10 --pairs 5 --case form-100', text)
        self.assertIn('lowest to highest', text)


if __name__ == '__main__': unittest.main()
