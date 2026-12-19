"""A11-627: the worker's sweeps begin where its read-through ended, and a sweep goes back from there before it goes on, so the place fixes the order of a list. The runtime began every sweep at the bottom; on a page
whose read-through NVDA ends part of the way down, because it hears lines again (`wrap`), the fleet's lists are in another order (purdue.edu, vitacost.com on the development set)."""
import json, os, subprocess, types, unittest
from unittest import mock

import sweeper
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS
from test_node_loss import tree


def presses_for_a_reading_ended_by(reason):
    pressed = []
    sweep = types.SimpleNamespace(anchor_to_top=lambda walker: pressed.append('to the top'), read_through=lambda walker, deadline: (pressed.append('read'), ([], reason))[1])
    sweeper.go_where_the_read_through_ends(types.SimpleNamespace(perform=pressed.append), sweep, deadline=0)
    return pressed


class TheStartOfASweep(unittest.TestCase):
    def test_the_page_is_read_from_the_top_and_the_caret_is_left_where_the_reading_ended(self):
        for reason in ('repeatBottom', 'wrap', 'silent', 'maxSteps'): self.assertEqual(presses_for_a_reading_ended_by(reason), ['to the top', 'read'], reason)

    def test_a_reading_that_was_not_finished_is_given_up_for_the_bottom(self):
        for reason in ('deadline', 'stepError'): self.assertEqual(presses_for_a_reading_ended_by(reason), ['to the top', 'read', 'control+end'], reason)

    def test_the_reading_has_half_the_budget_and_the_sweeps_all_of_it_after(self):
        clock, until = [1000.0], {}
        def read_through(walker, deadline): until['reading'] = deadline; clock[0] += 25; return [], 'repeatBottom'
        def structure_sweep(walker, deadline, leaf_walks=False): until['sweeps'] = deadline; return {}, []
        modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)),
                                        sweep=types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(perform=lambda key: None, actions=0, errors=[]),
                                                                    anchor_to_top=lambda walker: None, read_through=read_through, structure_sweep=structure_sweep))
        with mock.patch.object(sweeper.time, 'time', lambda: clock[0]): sweeper.sweep_snapshot(tree(1, dialog=False), modules, budget=120)
        self.assertEqual(until, {'reading': 1060.0, 'sweeps': 1145.0})


def sweep_with(reading_ended_by, stops=()):
    """What `sweep_snapshot` records of a sweep whose read-through ended `reading_ended_by` and whose walks stopped as `stops` say, with NVDA's side stood in."""
    marks = [{'type': kind, 'prevStop': prev, 'nextStop': nxt} for kind, prev, nxt in stops]
    sweep = types.SimpleNamespace(anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], reading_ended_by), structure_sweep=lambda walker, deadline, leaf_walks=False: ({}, marks))
    modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)),
                                    sweep=types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(perform=lambda key: None, actions=0, errors=[]), **vars(sweep)))
    return sweeper.sweep_snapshot(tree(1, dialog=False), modules, budget=120)


class WhenTheClockCutsASweepShort(unittest.TestCase):
    """A11-740: a sweep is a walk over one fixed tree, and its time is a guard. A list the guard made shorter says so (`errors`), and the record says how the read-through ended (`readThrough`), so that two readings that differ by it show it."""
    def test_a_read_through_that_ended_at_its_guard_is_an_error_of_the_sweep_and_is_named(self):
        found = sweep_with('deadline')
        self.assertEqual((found['readThrough'], found['errors']), ('deadline', ['the read-through stopped at its 60 s guard, and not at the end of the page']))

    def test_a_walk_that_stopped_at_its_guard_is_an_error_of_the_sweep(self):
        found = sweep_with('repeatBottom', [('link', 'exhausted', 'deadline'), ('heading', 'exhausted', 'exhausted')])
        self.assertEqual(found['errors'], ['the sweep of link stopped at the 120 s guard, and not at the end of the page'])

    def test_a_sweep_nothing_cut_short_has_no_error(self):
        found = sweep_with('wrap', [('link', 'exhausted', 'cap'), ('heading', 'repeat', 'exhausted')])
        self.assertEqual((found['readThrough'], found['errors']), ('wrap', []))


# fixtures/sweeps-start-mid-page: a heading, four paragraphs, the same four again, which the read-through ends on as a page read round, and a second heading below them, with a line after it.
SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import axtree, predict, sweeper
tree = axtree.Converter().convert(json.load(gzip.open('fixtures/sweeps-start-mid-page/tree.json.gz', 'rt')))
print(json.dumps(sweeper.sweep_snapshot(dict(tree, sel=None, url='http://times.test/', t=0), predict.boot_nvda())['lists']['headings']))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_a_list_is_in_the_order_it_is_collected_in_from_part_of_the_way_down(self):
        here = os.path.dirname(os.path.abspath(__file__))
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP], cwd=here, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), ['Below the repeated lines, heading, level 2', 'Above the repeated lines, heading, level 2'])      # A11-738: the walk goes back from the end of the page, whichever way the read-through ended


if __name__ == '__main__': unittest.main()
