"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1267: the page's age at which the box read each line of its read-through, which a paced walk of the live page keeps."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture_viewport, sweep_plans

EPOCH = 1_000_000


def record(*attempts, keys=()):
    """A record whose capture holds the marks of `attempts` (each `(event, atMs)`) and the keys `(atMs, key)` of our reader."""
    marks = [{'event': 'pageSettled', 'atMs': 2_000, 'waitedMs': 500}]
    marks += [{'event': event, 'atMs': at} for attempt in attempts for event, at in attempt]
    marks += [{'event': 'walkPresses', 'atMs': 50_000, 'walkEndedAtMs': EPOCH + 50_000, 'pressTimes': []},
              {'event': 'ownNvdaRecord', 'atMs': 60_000, 'steps': [{'key': key, 'sentAtEpochMs': EPOCH + at} for at, key in keys]}]
    return {'capture': {'diagnostics': marks}}


KEYS = [(4_000, 'downarrow'), (9_000, 'control+home'), (10_000, 'downarrow'), (10_200, 'downarrow'), (12_000, 'shift+k'), (13_000, 'downarrow')]
READ = (('documentReady', 5_000), ('readThrough', 11_000))


class ReadAges(unittest.TestCase):
    def test_they_are_of_the_down_arrows_of_the_read_through_since_the_load(self):
        self.assertEqual(sweep_plans.read_ages(record(READ, keys=KEYS)), [8_500, 8_700])

    def test_they_are_of_the_last_attempt_alone(self):
        discarded = (('documentReady', 3_000), ('readThrough', 4_500))
        self.assertEqual(sweep_plans.read_ages(record(discarded, READ, keys=KEYS)), [8_500, 8_700])

    def test_a_record_with_no_times_for_its_keys_or_no_read_through_gives_none(self):
        self.assertEqual(sweep_plans.read_ages(record(READ)), [])
        self.assertEqual(sweep_plans.read_ages(record((('documentReady', 5_000),), keys=KEYS)), [])
        self.assertEqual(sweep_plans.read_ages(record((('readThrough', 11_000),), keys=KEYS)), [])

    def test_the_first_is_among_the_moments_of_the_page(self):
        self.assertEqual(capture_viewport.recorded_moments(record(READ, keys=KEYS))['reads'], 8_500)
        self.assertNotIn('reads', capture_viewport.recorded_moments(record(READ)))

    def test_a_plan_has_them_only_for_a_run_that_holds_the_pages_clock(self):
        planned = record(READ, keys=KEYS)
        planned['capture']['diagnostics'].insert(3, {'event': 'sweepStepPlan', 'atMs': 11_500, 'fromCensus': True, 'caps': {'link': 5}})
        pages = {'sample': [{'address': 'https://made.test/'}]}
        plan = lambda environ: sweep_plans.plans_for(pages, lambda page: [planned], environ)['https://made.test/']      # noqa: E731
        self.assertEqual(plan({'AE_PAGE_CLOCK': '1'})['reads'], [8_500, 8_700])
        self.assertNotIn('reads', plan({}))


if __name__ == '__main__': unittest.main()
