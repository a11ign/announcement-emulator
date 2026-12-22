"""A11-816: a sweep job ends on its step limits, so that it presses the same keys on a slow machine as on a fast one. The reading of the page before the sweeps was ended by its 60 s on a busy runner, and record 11 of
`misses/devtools-focus-within-menu` pressed 606 to 638 keys from run to run. The clock is now one guard for the whole job, far above what a page takes, and the record says how the reading ended.

NVDA's side is a stand-in, and the clock is a number that the stand-in's walks move."""
import types, unittest
from unittest import mock

import sweeper
from test_node_loss import tree

PLAN = {'caps': {'link': 3}}


def job(reading_takes, ends='maxSteps', top_links=False, plan=None):
    """(what `sweep_snapshot` found, the deadline every walk was given, the seconds since the job began), of a page whose readings take `reading_takes` seconds and end as `ends` says."""
    clock, deadlines = [1000.0], []
    walker = types.SimpleNamespace(perform=lambda key: None, actions=2, errors=[])

    def read_through(w, deadline):
        deadlines.append(deadline); clock[0] += reading_takes; w.actions += 600
        return [], 'deadline' if clock[0] > deadline else ends

    def structure_sweep(w, deadline, leaf_walks=False, plan=None):
        deadlines.append(deadline); clock[0] += 10
        return {}, []

    modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)),
                                    sweep=types.SimpleNamespace(Walker=lambda doc, driver: walker, anchor_to_top=lambda w: None, read_through=read_through, structure_sweep=structure_sweep))
    snap = dict(tree(1, dialog=False), **({'topLinks': ['one']} if top_links else {}))
    with mock.patch.object(sweeper.time, 'time', lambda: clock[0]), mock.patch.object(sweeper, 'plan_of', lambda url: plan), mock.patch.object(sweeper, 'with_top_links_shown', lambda s: s):
        found = sweeper.sweep_snapshot(snap, modules)
    return found, deadlines, clock[0] - 1000.0


class TheClockOfASweepJob(unittest.TestCase):
    def test_a_reading_of_200_s_still_ends_on_its_steps(self):
        found, _, _ = job(reading_takes=200)
        self.assertEqual(found['readThrough'], {'stop': 'maxSteps', 'steps': 600})

    def test_the_readings_the_sweeps_and_the_planned_sweep_share_one_deadline(self):
        _, deadlines, _ = job(reading_takes=200, ends='repeatBottom', top_links=True, plan=PLAN)
        self.assertEqual(deadlines, [1000.0 + sweeper.SWEEP_GUARD] * 5)      # reading, second reading, sweeps, planned reading, planned sweep

    def test_the_record_says_when_the_clock_ended_the_reading(self):
        found, _, _ = job(reading_takes=sweeper.SWEEP_GUARD + 1)
        self.assertEqual(found['readThrough'], {'stop': 'deadline', 'steps': 600})

    def test_the_planned_sweep_says_how_its_own_reading_ended(self):
        found, _, _ = job(reading_takes=500, plan=PLAN)      # the second reading of the job is over the guard
        self.assertEqual((found['readThrough']['stop'], found['planned']['readThrough']), ('maxSteps', {'stop': 'deadline', 'steps': 600}))

    def test_the_planned_sweep_reads_the_tree_the_sweeps_were_made_from_however_the_second_reading_ended(self):
        read, ends = [], iter(['repeatBottom', 'wrap', 'maxSteps'])
        def read_through_of(snap, modules, seconds):
            read.append(snap['name'])
            return types.SimpleNamespace(refused=[]), types.SimpleNamespace(census=dict), types.SimpleNamespace(actions=0, errors=[]), {'stop': next(ends), 'steps': 0}
        modules = types.SimpleNamespace(sweep=types.SimpleNamespace(structure_sweep=lambda walker, deadline, leaf_walks=False, plan=None: ({}, [])))
        with mock.patch.object(sweeper, 'read_through_of', read_through_of), mock.patch.object(sweeper, 'plan_of', lambda url: PLAN), mock.patch.object(sweeper, 'with_top_links_shown', lambda snap: {'name': 'shown'}):
            sweeper.sweep_snapshot({'name': 'plain', 'topLinks': ['one']}, modules)
        self.assertEqual(read, ['plain', 'shown', 'shown'])

    def test_a_drain_waits_longer_than_the_guard(self):
        self.assertGreater(sweeper.SWEEP_WAIT, sweeper.SWEEP_GUARD)


if __name__ == '__main__': unittest.main()
