"""A11-1202: the verdicts, the limits and the words, over made figures: no side is run and no clock read."""
import itertools, json, os, pathlib, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import compare, judge, probe, sides      # noqa: E402

CASE = 'form-100'


def timed_run(seconds, peak=100_000_000, records=()):
    """A timed run as the driver gives it, every time of it `seconds`."""
    replay = {temperature: {'wall': [seconds], 'latency': [seconds] * 25, 'cpuPerAnnouncement': [seconds], 'announcements': 25} for temperature in ('cold', 'warm')}
    stage = {'cold': [seconds], 'warm': [seconds] * 5}
    return {'cases': {CASE: {'conversion': stage, 'transport': stage, 'replay': {**replay, 'answer': {'records': list(records), 'stats': {}}}}}, 'peakBytes': peak}


def counted_case(calls=100, answer=None):
    return {CASE: {'conversion': {'calls': calls, 'nodes': 10}, 'transport': {'calls': calls, 'nodes': 10, 'bytes': 50}, 'replay': {'calls': calls, 'parts': {}, 'answer': answer or {'records': [], 'stats': {}}}}}


def measured(times, pairs=7, counted=lambda side: counted_case()):
    """`compare.measure` over made runs: `times` gives the seconds of each timed run in turn, `counted` what a count of a side finds."""
    def drive(mode, side, cases, inputs, limit=None):
        return {'cases': counted(side)} if mode == 'count' else timed_run(next(times))
    args = compare.parser().parse_args(['base', 'candidate', '--pairs', str(pairs), '--half', 'replay'])
    with mock.patch.object(sides, 'drive', drive), mock.patch.object(sides, 'accepted', lambda *_: []):
        return compare.measure(args, {'base': 'base', 'candidate': 'candidate'}, {'replay': [CASE], 'heavy': [], 'browser': [], 'table': {}}, say=lambda line: None)


def cycle(*values):
    while True: yield from values


class TheVerdict(unittest.TestCase):
    def test_widely_spread_samples_are_inconclusive_and_never_a_pass(self):
        result = measured(cycle(0.1, 0.3, 0.9, 0.2, 0.05))
        self.assertGreater(result['noiseFloor'], judge.SAME_FLOOR)
        self.assertIn(judge.INCONCLUSIVE, {each['verdict'] for each in result['figures']})
        self.assertNotIn(judge.SAME, {each['verdict'] for each in result['figures']})
        self.assertEqual(result['exit'], judge.UNDECIDED)

    def test_steady_samples_are_the_same(self):
        result = measured(cycle(0.1))
        self.assertEqual({each['verdict'] for each in result['figures']}, {judge.SAME})
        self.assertEqual(result['exit'], judge.NOTHING_SLOWER)

    def test_a_figure_within_the_floor_of_one_is_not_slower_though_its_interval_is_above_one(self):
        each = judge.figure('a', [([1.0], [1.1])] * 5, max, 's')
        self.assertEqual(judge.verdict(each, 0.2), judge.INCONCLUSIVE)

    def test_a_word_the_candidate_predicts_differently_is_told_and_the_sides_are_not_the_same(self):
        def counted(side): return counted_case(answer={'records': [{'kind': 'speech', 'text': side}], 'stats': {}})
        result = measured(cycle(0.1), counted=counted)
        self.assertEqual(result['sameAsBase'], 'no')
        self.assertTrue(any('records missing' in line for line in result['differences']), result['differences'])

    def test_two_counts_of_one_side_that_differ_make_the_comparison_inconclusive(self):
        counts = itertools.count(100)
        result = measured(cycle(0.1), counted=lambda side: counted_case(next(counts)))
        self.assertTrue(any('two counts of one side differ' in line for line in result['undecided']), result['undecided'])
        self.assertNotEqual(result['exit'], judge.NOTHING_SLOWER)

    def test_the_whole_interval_above_the_floor_is_slower_and_below_it_faster(self):
        for factor, expected in ((2.0, judge.SLOWER), (0.5, judge.FASTER)):
            each = judge.figure('a', [([1.0], [factor])] * 5, max, 's')
            self.assertEqual(judge.verdict(each, 0.05), expected)

    def test_fewer_than_three_pairs_say_nothing_though_their_interval_is_past_the_floor(self):
        for pairs in (1, 2):
            self.assertEqual(judge.verdict(judge.figure('a', [([1.0], [2.0])] * pairs, max, 's'), 0.05), judge.INCONCLUSIVE)

    def test_a_time_too_short_to_judge_sets_no_floor_and_is_not_judged(self):
        each = judge.figure('a', [([0.001], [0.004]), ([0.001], [0.001])], max, 's')
        self.assertEqual((judge.noise_floor([each]), judge.verdict(each, 0.0)), (0.0, judge.NOT_JUDGED))

    def test_no_p95_of_fewer_than_twenty_samples(self):
        self.assertIsNone(judge.figure('a', [([1.0], [1.0])] * 19, max, 's')['base']['p95'])
        self.assertEqual(judge.figure('a', [([1.0], [1.0])] * 20, max, 's')['base']['p95'], 1.0)

    def test_the_interval_is_the_same_for_the_same_ratios(self):
        self.assertEqual(judge.interval([0.9, 1.0, 1.3, 1.1]), judge.interval([0.9, 1.0, 1.3, 1.1]))


class TheShortVerdict(unittest.TestCase):
    def told(self, kind, *ratios): return judge.judged_figure('a', kind, [([1.0], [ratio]) for ratio in ratios], max, 'bytes')['verdict']

    def test_every_pair_past_the_least_difference_on_one_side_is_better_or_worse(self):
        self.assertEqual(self.told(judge.MEMORY, 1.072, 1.077, 1.080), judge.WORSE)      # A11-1204's
        self.assertEqual(self.told(judge.MEMORY, 0.93, 0.95, 0.97), judge.BETTER)
        self.assertEqual(self.told(judge.MEMORY, 1.010, 1.026, 1.035), judge.NO_DIFFERENCE)
        self.assertEqual(self.told(judge.PROCESSOR, 1.06, 1.06, 1.04), judge.NO_DIFFERENCE)
        self.assertEqual((self.told(judge.WALL, 1.2, 1.2, 1.2), self.told(judge.WALL, 1.3, 1.3, 1.3)), (judge.NO_DIFFERENCE, judge.WORSE))

    def test_pairs_past_the_difference_on_both_sides_tell_nothing(self):
        # every pair is past it, so whichever side were taken alone would be a verdict
        self.assertEqual((self.told(judge.MEMORY, 1.2, 1.2, 0.8), self.told(judge.PROCESSOR, 0.8, 1.2, 0.8)), (judge.NO_DIFFERENCE, judge.NO_DIFFERENCE))

    def test_one_pair_is_enough_for_memory_past_five_percent_and_for_nothing_else(self):
        self.assertEqual((self.told(judge.MEMORY, 1.06), self.told(judge.MEMORY, 0.94)), (judge.WORSE, judge.BETTER))
        self.assertEqual(self.told(judge.MEMORY, 1.04, 1.04), judge.NO_DIFFERENCE)
        self.assertEqual(self.told(judge.PROCESSOR, 1.06), judge.NO_DIFFERENCE)
        self.assertEqual(self.told(judge.PROCESSOR, 2.0, 2.0), judge.NO_DIFFERENCE)

    def test_processor_time_of_pairs_that_alternated_needs_five_pairs_and_eight_percent(self):
        def told(*ratios): return judge.judged_figure('a', judge.PROCESSOR, [([1.0], [ratio]) for ratio in ratios], max, 's', alternated=True)['verdict']
        self.assertEqual(self.told(judge.PROCESSOR, 1.06, 1.06, 1.06), judge.WORSE)
        self.assertEqual((told(*[1.2] * 4), told(*[1.06] * 5), told(*[1.09] * 5), told(*[0.91] * 5)), (judge.NO_DIFFERENCE, judge.NO_DIFFERENCE, judge.WORSE, judge.BETTER))
        self.assertEqual(judge.judged_figure('a', judge.MEMORY, [([1.0], [1.03])] * 3, max, 'bytes', alternated=True)['verdict'], judge.WORSE)

    def test_one_code_told_worse_raises_to_the_percent_its_nearest_pair_does_not_pass(self):
        self.assertEqual(judge.raised_by(judge.PROCESSOR, [1.225, 1.179, 1.211]), 0.18)
        self.assertEqual(judge.raised_by(judge.PROCESSOR, [1.225, 1.179, 1.211], alternated=True), 0.0)      # three alternated pairs tell nothing
        self.assertEqual((judge.raised_by(judge.MEMORY, [0.945]), judge.raised_by(judge.MEMORY, [0.96]), judge.raised_by(judge.COUNT, [1.5])), (0.06, 0.0, 0.0))
        self.assertEqual(judge.told(judge.MEMORY, [0.945], floor=0.06), judge.NO_DIFFERENCE)
        self.assertEqual(judge.told(judge.PROCESSOR, [1.225, 1.179, 1.211], floor=0.18), judge.NO_DIFFERENCE)

    def test_a_time_too_short_to_judge_is_told_and_not_judged(self):
        figure = judge.judged_figure('a', judge.WALL, [([0.001], [0.002])] * 3, max, 's')
        self.assertEqual((figure['judged'], figure['verdict']), (False, judge.NO_DIFFERENCE))

    def test_a_count_is_exact_and_needs_one_pair(self):
        self.assertEqual((self.told(judge.COUNT, 1.02), self.told(judge.COUNT, 1.005)), (judge.WORSE, judge.NO_DIFFERENCE))

    def test_a_case_is_clear_only_with_three_pairs_of_each_deciding_figure_on_one_side(self):
        def figure(kind, *ratios): return judge.judged_figure('a', kind, [([1.0], [ratio]) for ratio in ratios], max, 'bytes')
        steady, wall = figure(judge.PROCESSOR, 1.0, 1.01, 0.99), figure(judge.WALL, 0.5, 1.5, 1.0)
        self.assertTrue(judge.clear([steady, figure(judge.MEMORY, 1.1, 1.1, 1.1), wall]))
        self.assertFalse(judge.clear([steady, figure(judge.MEMORY, 1.1, 1.0, 1.1)]))
        self.assertFalse(judge.clear([figure(judge.PROCESSOR, 1.0, 1.0)]))
        self.assertFalse(judge.clear([wall]))

    def test_the_exit_status(self):
        def figure(kind, *ratios): return judge.judged_figure('a', kind, [([1.0], [ratio]) for ratio in ratios], max, 'bytes')
        self.assertEqual(judge.short_status([], [], [figure(judge.WALL, 1.5, 1.5, 1.5)]), judge.SOMETHING_SLOWER)
        self.assertEqual(judge.short_status([], [], [figure(judge.COUNT, 1.1)]), judge.NOTHING_SLOWER)
        self.assertEqual(judge.short_status([], ['x'], [figure(judge.MEMORY, 1.0)]), judge.UNDECIDED)
        self.assertEqual(judge.short_status([], [], [figure(judge.PROCESSOR, 0.85, 1.15, 1.0)]), judge.UNDECIDED)
        self.assertEqual(judge.short_status([], [], [figure(judge.PROCESSOR, 0.95, 1.15, 1.0), figure(judge.WALL, 0.5, 1.5, 1.0)]), judge.NOTHING_SLOWER)
        self.assertEqual(judge.short_status([], [], [], ['a: hung']), judge.SOMETHING_SLOWER)


class TheLimits(unittest.TestCase):
    def test_a_count_over_the_base_by_more_than_the_limit_fails_and_one_under_it_passes(self):
        for calls, passed in ((125, True), (126, False)):
            rows, missing = judge.limits(counted_case(), counted_case(calls))
            self.assertEqual(({row['passed'] for row in rows if row['metric'] == 'calls'}, missing), ({passed}, []))
            self.assertEqual(judge.status(rows, missing, []), judge.NOTHING_SLOWER if passed else judge.SOMETHING_SLOWER)

    def test_a_growth_the_base_already_has_is_not_the_changes_own_and_more_of_it_is(self):
        def pair(large): return {'mixed-1000': counted_case(100)[CASE], 'mixed-2000': counted_case(large)[CASE]}
        for large, passed in ((280, True), (300, False)):
            rows, _ = judge.limits(pair(280), pair(large))
            self.assertEqual({row['passed'] for row in rows if row['kind'] == 'growth' and row['metric'] == 'calls'}, {passed})

    def test_a_stage_one_side_lacks_is_not_comparable_and_not_a_pass(self):
        lacking = counted_case()
        lacking[CASE]['transport'] = {'missing': 'AttributeError: answer_lines'}
        rows, missing = judge.limits(lacking, counted_case())
        self.assertEqual(len(missing), 1)
        self.assertNotIn('transport', {row['stage'] for row in rows})
        self.assertEqual(judge.status(rows, missing, []), judge.UNDECIDED)

    def test_an_accepted_limit_holds_for_its_own_case_stage_and_count_alone(self):
        accepted = [{'case': CASE, 'stage': 'conversion', 'limit': 2.0, 'reason': 'made'}]
        rows, _ = judge.limits(counted_case(), counted_case(150), accepted)
        passed = {(row['stage'], row['metric']): row['passed'] for row in rows}
        self.assertEqual((passed['conversion', 'calls'], passed['transport', 'calls'], passed['replay', 'calls']), (True, False, False))

    def test_a_file_of_accepted_limits_counts_only_where_the_candidate_adds_it(self):
        with tempfile.TemporaryDirectory() as base, tempfile.TemporaryDirectory() as candidate:
            for folder in (base, candidate): os.makedirs(os.path.join(folder, sides.ACCEPTED))
            entry = {'case': CASE, 'stage': 'conversion', 'limit': 2.0, 'reason': 'made'}
            def put(folder, name): pathlib.Path(folder, sides.ACCEPTED, name).write_text(json.dumps(entry))
            put(base, 'old.json'); put(candidate, 'old.json'); put(candidate, 'new.json')
            self.assertEqual(sides.accepted(base, candidate), [{**entry, 'file': 'new.json'}])

    def test_two_counts_of_one_side_that_differ_are_told(self):
        self.assertEqual(judge.unsteady(counted_case(), counted_case()), [])
        self.assertEqual(len(judge.unsteady(counted_case(), counted_case(101))), 3)


class TheWords(unittest.TestCase):
    def answer(self, *texts, **stats): return {'records': [{'kind': 'speech', 'text': text, 'page': 0} for text in texts], 'stats': stats}

    def test_the_same_records_and_totals_differ_in_nothing(self):
        self.assertEqual(judge.words(CASE, self.answer('a', lostEvents=0), self.answer('a', lostEvents=0)), [])

    def test_a_changed_word_an_order_and_a_lost_count_are_each_told(self):
        changed = '\n'.join(judge.words(CASE, self.answer('a'), self.answer('b')))
        self.assertIn('records missing', changed)
        self.assertIn('records added', changed)
        self.assertIn('another order', '\n'.join(judge.words(CASE, self.answer('a', 'b'), self.answer('b', 'a'))))
        self.assertIn('lostEvents 0 -> 1', '\n'.join(judge.words(CASE, self.answer(lostEvents=0), self.answer(lostEvents=1))))

    def test_a_record_of_another_page_is_a_difference(self):
        other = self.answer('a'); other['records'][0]['page'] = 1
        self.assertTrue(judge.words(CASE, self.answer('a'), other))


class TheLatency(unittest.TestCase):
    def test_only_a_prediction_made_during_a_call_is_a_sample(self):
        class Predictor:
            def __init__(self, emit): self.emit = emit
        class Feed:
            def __init__(self, predictor): self.predictor = predictor
            def arrive(self, kind): self.predictor.emit({'kind': kind})
            take = tick = drained = arrive
        latency, made = probe.Latency(), []
        latency.attach(Feed, Predictor)
        feed = Feed(Predictor(made.append))
        for kind in ('speech', 'sweep'): feed.arrive(kind)
        feed.predictor.emit({'kind': 'speech'})
        self.assertEqual((len(latency.samples), len(made)), (1, 3))


class TheSide(unittest.TestCase):
    SIDE = sides.Side('made', '/nowhere', {'middleware/runtime/replay.py': 'one'}, None, '/layout')

    def test_a_run_that_loaded_other_code_is_refused(self):
        sides.check_loaded(self.SIDE, {'loaded': {'middleware/runtime/replay.py': 'one'}, 'elsewhere': []})
        for loaded, elsewhere in (({'middleware/runtime/replay.py': 'two'}, []), ({'middleware/runtime/replay.py': 'one'}, ['/layout/emu/boot.py']), ({}, [])):
            with self.assertRaises(sides.Failed): sides.check_loaded(self.SIDE, {'loaded': loaded, 'elsewhere': elsewhere})


if __name__ == '__main__': unittest.main()
