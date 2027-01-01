"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1230: when the box began the walk of each kind of list, given to a walk that holds the page's clock."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))
import replay_pass
import sweep_plans


def swept(kind, at, prev, following): return {'event': 'sweep', 'type': kind, 'atMs': at, 'prevMs': prev, 'nextMs': following}


def record(*sweeps): return {'capture': {'diagnostics': [*sweeps, {'event': 'sweepStepPlan', 'fromCensus': True, 'caps': {'heading': 5}}]}}


# a sweep mark is written as the walk ends: the heading walk began at 1,000 and the link walk at 9,000
FIRST = record(swept('heading', 5000, 2500, 1500), swept('link', 12_000, 2000, 1000))
SECOND = record(swept('heading', 7000, 2500, 1500), swept('link', 30_000, 2000, 1000))
PAGES = {'sample': [{'address': 'http://x/'}]}


def plan(records, environ): return sweep_plans.plans_for(PAGES, lambda page: records, environ)['http://x/']


class Starts(unittest.TestCase):
    def test_each_kind_begins_as_long_after_the_first_as_in_the_first_capture(self):
        self.assertEqual(plan([FIRST, SECOND], {'AE_PAGE_CLOCK': '1'})['starts'], {'heading': 0, 'link': 8000})

    def test_a_run_by_the_real_clock_is_given_none(self):
        self.assertNotIn('starts', plan([FIRST], {}))
        self.assertNotIn('starts', plan([FIRST], {'AE_PAGE_CLOCK': '0'}))

    def test_the_plan_that_the_measure_compares_has_none(self):
        self.assertNotIn('starts', sweep_plans.step_plan(FIRST))

    def test_a_discarded_attempts_walks_are_no_part_of_the_starts(self):
        retried = record({'event': 'documentReady'}, swept('graphic', 3000, 500, 500), {'event': 'documentReady'}, swept('heading', 185_000, 2500, 1500), swept('landmark', 186_000, 500, 500))
        self.assertEqual(plan([retried], {'AE_PAGE_CLOCK': '1'})['starts'], {'heading': 0, 'landmark': 4000})

    def test_a_replay_walks_with_the_starts_the_recording_was_walked_with(self):
        with tempfile.TemporaryDirectory() as folder:
            made, recorded = os.path.join(folder, 'made.json'), os.path.join(folder, 'recorded.json')
            for path, plans in ((made, {'a': {'caps': {'link': 2}}, 'b': {'caps': {}, 'starts': {'link': 0}}}), (recorded, {'a': {'caps': {'link': 1}, 'starts': {'link': 5}}, 'b': {'caps': {}}})):
                with open(path, 'w') as f: json.dump(plans, f)
            replay_pass.keep_recorded_starts(made, recorded)
            with open(made) as f: self.assertEqual(json.load(f), {'a': {'caps': {'link': 2}, 'starts': {'link': 5}}, 'b': {'caps': {}}})

    def test_a_record_with_no_times_gives_none(self):
        self.assertNotIn('starts', plan([record({'event': 'sweep', 'type': 'heading'})], {'AE_PAGE_CLOCK': '1'}))


if __name__ == '__main__': unittest.main()
