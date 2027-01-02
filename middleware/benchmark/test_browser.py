"""A11-1202: what the browser half makes of its runs, over made summaries, a made layout and made probe files: no browser is started and no side is run."""
import contextlib, io, json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import browser, compare, judge, propose, report, sides      # noqa: E402

LOSSES = {name: 0 for name in browser.LOSSES}


def run(seconds=1.0, words=(('a test', ['Field 1']),), losses=None, **more):
    """A run with Foresay as `summary_of` gives it, every time of it `seconds`."""
    return {'wall': seconds, 'drain': seconds, 'shutdown': seconds, 'peakBytes': 100, 'browserPeakBytes': 100, 'words': [[title, list(said)] for title, said in words], 'failedTests': [],
            'latency': {'cold': [seconds] * 25, 'warm': [seconds] * 25}, 'cpuPerAnnouncement': seconds, 'transferBytes': 100, 'nodes': 7, 'nodesSent': 3, 'fallbacks': 0, 'queueDepth': 1, 'handlingDelay': [seconds],
            'parts': {part: seconds for part in browser.PARTS}, 'losses': {**LOSSES, **(losses or {})}, 'missing': [], **more}


def pairs(base, candidate, count=5):
    return {'form-100': [{browser.CONTROL: {'wall': 1.0}, **{form: [dict(base), dict(candidate)] for form in browser.FORMS}} for _ in range(count)]}


def by_name(figures): return {each['figure']: each for each in figures}


class Figures(unittest.TestCase):
    def test_a_slower_candidate_is_slower_in_every_judged_time_and_the_parts_are_not_judged(self):
        figures = by_name(browser.figures_of(pairs(run(1.0), run(2.0)))[0])
        for name in ('form-100 sweeps event to prediction, p95, warm', 'form-100 sweeps last test to finished reports', 'form-100 nosweeps CPU per announcement'):
            self.assertEqual(judge.verdict(figures[name], 0.05), judge.SLOWER, name)
        self.assertEqual(judge.verdict(figures['form-100 sweeps part: conversion'], 0.05), judge.NOT_JUDGED)
        self.assertEqual(figures['form-100 sweeps Playwright overhead of the candidate (against the control)']['ratio'], 2.0)

    def test_a_measure_one_side_does_not_give_is_not_comparable_and_no_figure(self):
        figures, missing = browser.figures_of(pairs(run(), run(cpuPerAnnouncement=None)))
        self.assertIn('form-100 sweeps CPU per announcement is not comparable', missing)
        self.assertNotIn('form-100 sweeps CPU per announcement', by_name(figures))

    def test_a_p95_is_given_only_from_twenty_samples(self):
        few = {'cold': [1.0] * 19, 'warm': [1.0] * 20}
        figures = by_name(browser.figures_of(pairs(run(latency=few), run(latency=few)))[0])
        self.assertNotIn('form-100 sweeps event to prediction, p95, cold', figures)
        self.assertIn('form-100 sweeps event to prediction, p95, warm', figures)

    def test_a_case_stops_early_only_where_every_judged_figure_is_past_the_floor(self):
        stop = browser.decided(0.05)
        self.assertTrue(stop('form-100', pairs(run(1.0), run(2.0, transferBytes=200, peakBytes=200), 3)['form-100']))
        self.assertFalse(stop('form-100', pairs(run(1.0), run(2.0), 3)['form-100']))      # the memory has not moved
        self.assertFalse(stop('form-100', pairs(run(1.0), run(2.0, transferBytes=200, peakBytes=200), 2)['form-100']))


class Words(unittest.TestCase):
    def test_a_changed_word_and_a_lost_event_are_differences(self):
        differences, undecided, _ = browser.words_between(pairs(run(), run()), pairs(run(), run(words=(('a test', ['Field 2']),), losses={'lostEvents': 3})))
        self.assertIn("form-100 sweeps: the predicted words, or the test they belong to, differ from the base's in ['a test'], in 5 of 5 runs", differences)
        self.assertIn('form-100 sweeps: lostEvents 0 -> 3', differences)
        self.assertEqual(undecided, [])

    def test_words_that_moved_to_another_test_are_a_difference(self):
        was = run(words=(('test 1', ['a']), ('test 2', [])))
        now = run(words=(('test 1', []), ('test 2', ['a'])))
        differences = browser.words_between(pairs(was, was), pairs(was, now))[0]
        self.assertTrue(differences and 'test 1' in differences[0], differences)

    def test_where_the_base_varies_by_itself_the_candidate_is_not_called_different(self):
        other = run(words=(('a test', ['Field 2']),))
        differences, undecided, varied = browser.words_between(pairs(run(), other), pairs(run(), run(words=(('a test', ['Field 3']),))))
        self.assertEqual(differences, [])
        self.assertIn('form-100 sweeps: the predictions vary from run to run', undecided[0])
        self.assertTrue(varied)


class Honest(unittest.TestCase):
    """What must never read as a pass."""

    def test_a_process_that_has_ended_and_is_not_reaped_keeps_its_kind_and_its_time(self):
        watch = browser.Watch.__new__(browser.Watch)
        watch.root, watch.bundle, watch.ticks, watch.seen = 1, '/made/bundle', {}, {}
        watch.note(7, '/made/bundle/python/bin/python3 -I page_reader.py', (50, 'start', 'R'))
        self.assertEqual(watch.note(7, '', (60, 'start', 'Z')), 'foresay')
        self.assertEqual(watch.ticks[7], ('foresay', 60, False))

    def test_a_word_one_run_of_the_candidate_loses_is_a_difference(self):
        timed = pairs(run(), run())
        timed['form-100'][2]['sweeps'][1] = run(words=(('a test', []),))
        differences = browser.words_between(pairs(run(), run()), timed)[0]
        self.assertTrue(differences and 'in 1 of 5 runs' in differences[0], differences)

    def test_a_run_s_total_of_a_loss_is_not_added_to_its_workers_and_a_count_not_written_is_not_zero(self):
        losses = browser.losses_of({'lostEvents': 1, 'unheardKeys': 0, 'workers': [{'lostEvents': 1, 'failedSweeps': 2, 'skippedSweeps': 0}]})
        self.assertEqual(losses, {'lostEvents': 1, 'unheardKeys': 0, 'failedSweeps': 2, 'skippedSweeps': 0, 'lostSnapshots': None})
        undecided = browser.words_between(pairs(run(), run()), pairs(run(), run(losses={'lostSnapshots': None})))[1]
        self.assertIn('form-100 sweeps: lostSnapshots is not comparable', undecided)

    def test_a_latency_neither_side_gives_is_not_comparable(self):
        silent = run(latency={'cold': [], 'warm': []})
        self.assertIn('form-100 sweeps event to prediction, median, warm is not comparable', browser.figures_of(pairs(silent, silent))[1])

    def test_cold_is_each_runtime_s_own_first_test(self):
        # two workers: the second's first prediction comes after the first worker's first test has ended
        found = browser.by_temperature([[(1.0, 0.1), (11.0, 0.2)], [(6.0, 0.3), (16.0, 0.4)]], [5.0, 10.0, 15.0, 20.0])
        self.assertEqual(found, {'cold': [0.1, 0.3], 'warm': [0.2, 0.4]})

    def test_reports_that_hold_no_prediction_on_either_side_are_not_a_pass(self):
        reports = {browser.REPORTING: [{'report': [{'reported': 0}, {'reported': 0}]}]}
        self.assertTrue(browser.words_between(reports, reports)[1])

    def test_a_selection_that_measures_nothing_is_refused(self):
        with mock.patch.object(browser, 'cases', lambda: {'focus-500': {'quick': False}}), self.assertRaises(sides.Failed):
            compare.chosen_cases(compare.parser().parse_args(['base', '--half', 'replay', '--case', 'focus-500']))

    def test_a_case_only_the_candidate_does_not_finish_is_slower_and_not_merely_undecided(self):
        self.assertEqual(judge.status([], ['x did not finish'], [], ['x']), judge.SOMETHING_SLOWER)
        with mock.patch.object(browser, 'run_once', lambda case, made, prepared, form: (_ for _ in ()).throw(sides.DidNotFinish(5)) if prepared == 'candidate' else {}):
            _, unfinished = browser.runs(['base', 'candidate'], ['form-100'], {'form-100': {}}, 2, lambda line: None)
        self.assertEqual(unfinished['form-100'][0], 1)

    def test_a_crash_of_the_harness_is_a_side_that_failed_and_not_something_slower(self):
        def crash(*_): raise KeyError('drainMs')
        side = sides.Side('made', 'tree', {}, 'abc', 'layout')
        with mock.patch.object(sides, 'find_layout', lambda given: 'layout'), mock.patch.object(sides, 'export', lambda *_: side), mock.patch.object(compare, 'measure', crash), mock.patch.object(browser, 'cases', lambda: {}):
            result = compare.compare(compare.parser().parse_args(['base', '--long', '--out', os.path.join(tempfile.gettempdir(), 'never-made')]), say=lambda line: None)
        self.assertEqual(result['exit'], judge.FAILED)
        self.assertIn('drainMs', result['failure'])


class Sides(unittest.TestCase):
    def side(self, folder):
        layout, tree = os.path.join(folder, 'layout'), os.path.join(folder, 'tree')
        for each in ('python', 'emu'): os.makedirs(os.path.join(layout, each))
        for each in sides.compare_replays.COUNTED: os.makedirs(os.path.join(tree, each))
        for role in browser.ENTRIES: pathlib.Path(tree, 'middleware', 'runtime', f'{role}.py').write_text(f'# {role}\n', encoding='utf-8')
        return sides.Side('made', tree, sides.hashes_under(tree), None, layout)

    def test_a_side_s_bundle_holds_its_own_code_behind_wrappers_and_links_to_the_layout_s_python(self):
        with tempfile.TemporaryDirectory() as folder:
            bundle = browser.bundle_of(self.side(folder), os.path.join(folder, 'bundle'))
            runtime = pathlib.Path(bundle, 'middleware', 'runtime')
            self.assertTrue(os.path.islink(os.path.join(bundle, 'python')))
            self.assertFalse(os.path.islink(os.path.join(bundle, 'emu')))
            self.assertEqual(runtime.joinpath('_bench_sweeper.py').read_text(encoding='utf-8'), '# sweeper\n')
            self.assertIn("bench_probe.install('sweeper', real)", runtime.joinpath('sweeper.py').read_text(encoding='utf-8'))

    def test_a_process_that_loaded_another_side_s_code_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            side = self.side(folder)
            def probe_file(digest):
                pathlib.Path(folder, 'main-1.jsonl').write_text(json.dumps({'totals': {'bytes': 9}, 'loaded': {'middleware/runtime/main.py': digest}}) + '\n{"half', encoding='utf-8')
            probe_file(side.hashes['middleware/runtime/main.py'])
            self.assertEqual(browser.probed(folder, side)['bytes'], 9)
            probe_file('another')
            with self.assertRaises(sides.Failed): browser.probed(folder, side)


class Packages(unittest.TestCase):
    def test_a_side_with_the_add_on_is_measured_through_it_and_one_from_before_through_foresay(self):
        for folders, measured in ((('middleware', browser.ADD_ON), browser.ADD_ON), (('middleware',), 'middleware')):
            with self.subTest(folders), tempfile.TemporaryDirectory() as made:
                root = pathlib.Path(made)
                for folder in folders: (root / 'tree' / folder / 'src').mkdir(parents=True)
                (root / 'checkout' / 'node_modules' / '@a11ign').mkdir(parents=True)
                side = mock.Mock(spec=str(root / 'tree'))
                side.spec = str(root / 'tree')
                with mock.patch.object(browser, 'MIDDLEWARE', str(root / 'checkout')), mock.patch.object(browser, 'build', lambda side, package, modules: package):
                    self.assertEqual(browser.package_of(side, str(root / 'into')), str(root / 'into' / measured))


class Proposal(unittest.TestCase):
    def result(self):
        figures = [each for each in browser.figures_of(pairs(run(1.0), run(1.0, parts={part: 1.0 for part in browser.PARTS})))[0]]
        for each in figures: each['verdict'] = judge.verdict(each, 0.05)
        return {'sides': {name: {'commit': name * 2} for name in ('base', 'candidate')}, 'settings': {'cases': [], 'browserCases': {'form-100': {}}, 'suite': 'long', 'pairs': 5}, 'machine': {'processor': 'made', 'cores': 2},
                'figures': figures, 'noiseFloor': 0.05, 'sameAsBase': 'yes', 'agreementWithNvda': 'not measured', 'differences': [], 'limits': [], 'undecided': [], 'varied': []}

    def test_a_proposal_names_the_costliest_part_how_to_repeat_it_and_how_to_undo_it(self):
        text = propose.proposal(self.result())
        for expected in ('## The expensive operation', 'compare.py basebase candidatecandidate --long --pairs 5 --case form-100', '## Proposed change', '## Paired measurements', '## Quality checks', '## Uncertainty', 'git revert'):
            self.assertIn(expected, text)

    def test_the_costliest_part_comes_first_and_the_command_keeps_the_half_that_was_measured(self):
        result = self.result()
        dear = browser.figures_of(pairs(run(parts={**dict.fromkeys(browser.PARTS, 1.0), 'matching': 9.0}), run(parts=dict.fromkeys(browser.PARTS, 1.0))))[0]
        result['figures'] = [{**each, 'verdict': judge.NOT_JUDGED} for each in dear]
        result['settings']['half'] = 'browser'
        text = propose.proposal(result)
        self.assertIn('**matching** in', text)
        self.assertIn('--long --half browser --pairs 5', text)

    def test_a_comparison_with_no_times_gives_no_proposal(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()):
            path = os.path.join(folder, 'result.json')
            pathlib.Path(path).write_text(json.dumps({'figures': []}), encoding='utf-8')
            self.assertEqual(propose.main([path]), 2)


class Targets(unittest.TestCase):
    def test_a_target_is_met_missed_or_not_affected(self):
        def line(candidate):
            figures = browser.figures_of(pairs(run(1.0), run(candidate)))[0]
            for each in figures: each['verdict'] = judge.verdict(each, 0.05)
            return report.target(*report.TARGETS[2], figures)
        self.assertIn(': met', line(0.4))
        self.assertIn(': missed', line(0.8))
        self.assertIn(': not affected', line(1.0))


# Runs one case's test against a page that only notes what it is asked to do, and prints the notes. `evaluate` runs the case's function over a stand-in `document`, its timers noted and run at once.
NOTED = r"""
const { BROWSER_CASES } = await import(process.argv[1]);
const did = [];
const status = { set textContent(text) { did.push(["status", text]); } };
globalThis.document = { getElementById: (id) => (id === "status" ? status : null) };
globalThis.setTimeout = (run, ms) => { did.push(["timer", ms]); queueMicrotask(run); };
const note = (...done) => async () => { did.push(done); };
const tab = {
  goto: (url) => note("goto", url)(),
  waitForTimeout: (ms) => note("wait", ms)(),
  evaluate: (run) => run(),
  locator: (selector) => ({ focus: note("focus", selector) }),
  keyboard: { press: (key) => note("press", key)(), type: (text, { delay }) => note("type", text.length, delay)() },
};
await BROWSER_CASES[process.argv[2]].run(tab, 0);
console.log(JSON.stringify(did));
"""


def done_by(name):
    """What one test of the browser case `name` asks of its page, in order."""
    script = os.path.join(browser.HARNESS, 'cases.mjs')
    ran = subprocess.run(['node', '--input-type=module', '-e', NOTED, script, name], capture_output=True, text=True, check=True, timeout=60)
    return json.loads(ran.stdout)


class Cases(unittest.TestCase):
    def assert_under_load(self, name, sent):
        """The case `name` loads its page, waits for the sweep to be running, sends `sent` and waits for what it brought."""
        self.assertEqual(done_by(name), [['goto', f'/{name}'], ['wait', 6000], *sent, ['wait', 2000]])

    def test_the_focus_case_sends_sixty_tabs_a_tenth_of_a_second_apart(self):
        self.assert_under_load('focus-workers-4', [['press', 'Tab'], ['wait', 100]] * 60)

    def test_the_keys_case_types_two_hundred_characters_in_a_field(self):
        self.assert_under_load('keys-workers-4', [['focus', '#Sender-name'], ['type', 200, 20]])

    def test_the_live_case_updates_the_live_region_a_hundred_times(self):
        updates = [step for n in range(1, 101) for step in (['status', f'Update {n}'], ['timer', 50])]
        self.assert_under_load('live-workers-4', updates[:-1])

    def test_the_contention_cases_are_eight_tests_by_four_workers_and_only_full_takes_them(self):
        table = browser.cases()
        for name in ('focus-workers-4', 'keys-workers-4', 'live-workers-4'):
            self.assertEqual((table[name]['workers'], table[name]['tests'], table[name]['quick']), (4, 8, False), name)

    def test_the_quick_cases_are_the_committed_pages_and_full_takes_every_case(self):
        with mock.patch.object(browser, 'cases', lambda: {'form-100': {'quick': True}, 'focus-500': {'quick': False}}):
            quick = compare.chosen_cases(compare.parser().parse_args(['base']))
            full = compare.chosen_cases(compare.parser().parse_args(['base', '--full']))
        self.assertEqual((quick['browser'], quick['heavy']), (['form-100'], []))
        self.assertEqual((full['browser'], full['heavy']), (['form-100', 'focus-500'], list(compare.HEAVY_REPLAY)))


if __name__ == '__main__': unittest.main()
