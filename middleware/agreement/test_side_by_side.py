"""The runner that shares the tests out (`side_by_side.py`): every test is in one group, and a run that lost one fails."""
import os, subprocess, sys, tempfile, unittest
from unittest import mock

import side_by_side

MODULE = 'import os, unittest\nclass A(unittest.TestCase):\n    def test_one(self): pass\n    def test_two(self): {}\n'


def names(module, name, count): return [f'{module}.{name}.test_{n:02}' for n in range(count)]


class Groups(unittest.TestCase):
    def test_every_test_is_in_one_group_in_its_order_and_a_group_is_of_one_module(self):
        ids = names('a', 'X', 3) + names('a', 'Y', 9) + names('b.c', 'X', 2) + names('d', 'Z', 12)
        made = side_by_side.groups(ids, 5)
        self.assertEqual([name for group in made for name in group], ids)
        self.assertTrue(all(len(group) <= 5 and len({side_by_side.module_of(name) for name in group}) == 1 for group in made))

    def test_a_class_that_fits_is_not_cut(self):
        ids = names('a', 'X', 3) + names('a', 'Y', 4) + names('a', 'Z', 1)
        self.assertEqual(side_by_side.groups(ids, 5), [names('a', 'X', 3), names('a', 'Y', 4) + names('a', 'Z', 1)])


# Two of these cannot run at once: each fails where another's mark is there.
MARKED = """import os, time, unittest
{}
class A(unittest.TestCase):
    def test_nothing_else_runs(self):
        os.mkdir('mark'); time.sleep(0.5); os.rmdir('mark')
"""


class Width(unittest.TestCase):
    def test_a_lease_of_one_job_runs_one_group_at_a_time(self):
        with tempfile.TemporaryDirectory() as start:
            for n in range(3):
                with open(os.path.join(start, f'test_marked_{n}.py'), 'w') as f: f.write(MARKED.format(''))
            done = subprocess.run([sys.executable, side_by_side.__file__, os.path.realpath(start)], capture_output=True, text=True, env={**os.environ, 'ATOMAUT_BUDGET_JOBS': '1'})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_the_width_is_the_leases_jobs_and_without_a_lease_the_cores(self):
        with mock.patch.dict(os.environ, {'ATOMAUT_BUDGET_JOBS': '3'}): self.assertEqual(side_by_side.width(), 3)
        with mock.patch.dict(os.environ):
            os.environ.pop('ATOMAUT_BUDGET_JOBS', None)
            self.assertEqual(side_by_side.width(), len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count())


class Alone(unittest.TestCase):
    def test_modules_that_say_so_run_one_after_another(self):
        with tempfile.TemporaryDirectory() as start:
            for n in range(3):
                with open(os.path.join(start, f'test_marked_{n}.py'), 'w') as f: f.write(MARKED.format("RUNS_ALONE = 'they share a mark'"))
            done = subprocess.run([sys.executable, side_by_side.__file__, os.path.realpath(start)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('3 of 3 tests ran in 3 groups', done.stdout)

    def test_they_run_after_the_others(self):
        order = []
        with mock.patch.object(side_by_side, 'run', lambda group, start: order.append(group[0])), \
                mock.patch.object(side_by_side, 'runs_alone', lambda group: group[0].startswith('a.')):
            list(side_by_side.results([names('a', 'X', 1), names('b', 'X', 1), names('c', 'X', 1)], '.'))
        self.assertEqual((sorted(order[:2]), order[2]), (['b.X.test_00', 'c.X.test_00'], 'a.X.test_00'))


class Shards(unittest.TestCase):
    def run_shard(self, shard):
        with tempfile.TemporaryDirectory() as start:
            for n in range(3):
                with open(os.path.join(start, f'test_made_{n}.py'), 'w') as f: f.write(MODULE.replace('{}', 'pass'))
            done = subprocess.run([sys.executable, side_by_side.__file__, os.path.realpath(start), '--shard', shard], capture_output=True, text=True)
            return done.returncode, done.stdout + done.stderr

    def test_every_group_is_in_one_shard(self):
        made = [[n] for n in range(7)]
        shards = [side_by_side.dealt(made, f'{n}/3') for n in (1, 2, 3)]
        self.assertEqual(shards, [[[0], [3], [6]], [[1], [4]], [[2], [5]]])

    def test_a_shard_runs_its_own_tests_and_counts_against_those(self):
        for shard, ran in (('1/2', '4 of 4 tests ran in 2 groups'), ('2/2', '2 of 2 tests ran in 1 groups')):
            code, said = self.run_shard(shard)
            self.assertEqual(code, 0, said)
            self.assertIn(ran, said)

    def test_a_shard_that_there_is_none_of_fails(self):
        for shard in ('0/2', '3/2'):
            code, said = self.run_shard(shard)
            self.assertEqual(code, 1, said)
            self.assertIn(f'there is no shard {shard}', said)

    def test_a_shard_with_no_group_fails(self):
        self.assertEqual(self.run_shard('4/4')[0], 1)


class ARun(unittest.TestCase):
    def told(self, second):
        with tempfile.TemporaryDirectory() as start:
            with open(os.path.join(start, 'test_made_here.py'), 'w') as f: f.write(MODULE.replace('{}', second))
            done = subprocess.run([sys.executable, side_by_side.__file__, os.path.realpath(start)], capture_output=True, text=True)
            return done.returncode, done.stdout + done.stderr

    def test_a_run_of_every_test_passes(self):
        code, said = self.told('pass')
        self.assertEqual(code, 0, said)
        self.assertIn('2 of 2 tests ran in 1 groups', said)

    def test_a_failing_test_fails_it_and_is_named(self):
        code, said = self.told('self.fail("on purpose")')
        self.assertEqual(code, 1)
        self.assertIn('FAILED: the group from test_made_here.A.test_one', said)

    def test_a_group_that_ends_early_with_success_fails_it(self):
        code, said = self.told('os._exit(0)')
        self.assertEqual(code, 1)
        self.assertIn('0 of 2 tests ran', said)

    def test_a_class_that_skips_itself_is_not_lost(self):
        code, said = self.told("""pass
    @classmethod
    def setUpClass(cls): raise unittest.SkipTest('not here')
class B(unittest.TestCase):
    def test_three(self): pass""")
        self.assertEqual(code, 0, said)
        self.assertIn('3 of 3 tests ran', said)

    def test_a_module_that_skips_itself_is_not_lost(self):
        code, said = self.told("pass\ndef setUpModule(): raise unittest.SkipTest('not here')")
        self.assertEqual(code, 0, said)
        self.assertIn('2 of 2 tests ran', said)

    def test_a_module_that_cannot_be_loaded_fails_it(self):
        with tempfile.TemporaryDirectory() as start:
            with open(os.path.join(start, 'test_broken.py'), 'w') as f: f.write('import no_such_module\n')
            done = subprocess.run([sys.executable, side_by_side.__file__, os.path.realpath(start)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn('no_such_module', done.stderr)
