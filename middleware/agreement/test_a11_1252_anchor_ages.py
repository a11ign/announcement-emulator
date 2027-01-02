"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1252: the page's age at which the box pressed the Escape ahead of its lists and its frames, which a paced walk of the live page keeps."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweep_plans

EPOCH = 1_000_000


def sweep_mark(kind, ended, took): return {'event': 'sweep', 'type': kind, 'atMs': ended, 'prevMs': took, 'nextMs': 0}


def record(keys=(), loads=(2_000,), ready=5_000, earlier=()):
    """A record whose capture holds `earlier` marks (a discarded attempt), the last attempt's sweeps of its lists (begun at 20 000) and frames (at 30 000), and the keys `(atMs, key)` of our reader."""
    marks = [{'event': 'pageSettled', 'atMs': at, 'waitedMs': 500} for at in loads]
    marks += list(earlier)
    marks += [{'event': 'documentReady', 'atMs': ready}, sweep_mark('link', 18_000, 3_000), sweep_mark('list', 22_000, 2_000), sweep_mark('frame', 31_000, 1_000),
              {'event': 'walkPresses', 'atMs': 50_000, 'walkEndedAtMs': EPOCH + 50_000, 'pressTimes': []},
              {'event': 'ownNvdaRecord', 'atMs': 60_000, 'steps': [{'key': key, 'sentAtEpochMs': EPOCH + at} for at, key in keys]}]
    return {'capture': {'diagnostics': marks}}


KEYS = [(19_000, 'escape'), (19_400, 'control+home'), (20_100, 'shift+l'), (29_000, 'escape'), (29_600, 'control+home'), (30_100, 'shift+m')]


class AnchorAges(unittest.TestCase):
    def test_they_are_of_the_escape_ahead_of_each_walk_since_the_load(self):
        self.assertEqual(sweep_plans.anchor_ages(record(KEYS)), {'list': 17_500, 'frame': 27_500})      # loaded at 1 500

    def test_a_second_load_is_the_one_the_age_counts_from(self):
        self.assertEqual(sweep_plans.anchor_ages(record(KEYS, loads=(2_000, 25_000))), {'list': 17_500, 'frame': 4_500})

    def test_the_keys_of_an_earlier_attempt_are_not_taken(self):
        earlier = [{'event': 'documentReady', 'atMs': 3_000}]
        keys = [(4_000, 'escape'), (4_200, 'control+home'), (29_000, 'escape'), (29_600, 'control+home')]
        self.assertEqual(sweep_plans.anchor_ages(record(keys, earlier=earlier)), {'frame': 27_500})

    def test_a_kind_whose_last_keys_are_not_the_anchors_has_none(self):
        keys = [(19_000, 'escape'), (19_400, 'control+home'), (19_800, 'shift+k'), (29_000, 'escape'), (29_600, 'control+home')]
        self.assertEqual(sweep_plans.anchor_ages(record(keys)), {'frame': 27_500})

    def test_a_record_with_no_key_record_or_no_load_before_the_key_gives_none(self):
        self.assertEqual(sweep_plans.anchor_ages(record()), {})
        self.assertEqual(sweep_plans.anchor_ages(record(KEYS, loads=(45_000,))), {})

    def test_a_plan_has_them_only_for_a_run_that_holds_the_pages_clock(self):
        planned = record(KEYS)
        planned['capture']['diagnostics'].insert(5, {'event': 'sweepStepPlan', 'atMs': 31_500, 'fromCensus': True, 'caps': {'link': 5}})
        pages = {'sample': [{'address': 'https://made.test/'}]}
        plan = lambda environ: sweep_plans.plans_for(pages, lambda page: [planned], environ)['https://made.test/']      # noqa: E731
        self.assertEqual(plan({'AE_PAGE_CLOCK': '1'})['anchors'], {'list': 17_500, 'frame': 27_500})
        self.assertNotIn('anchors', plan({}))


if __name__ == '__main__': unittest.main()
