"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_budget.py'   (from the repository root)

budget.sh (A11-783): how many jobs the board gives a reader now, never past the lease `atomaut budget run` took, and what a round reader's run is given."""
import os, subprocess, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BUDGET = os.path.join(HERE, 'budget.sh')
GIB = 1024 ** 3


def fake_atomaut(directory, body):
    os.makedirs(os.path.join(directory, 'bin'), exist_ok=True)
    path = os.path.join(directory, 'bin', 'atomaut')
    with open(path, 'w') as f: f.write('#!/bin/sh\n' + body + '\n')
    os.chmod(path, 0o755)


def answers(jobs):
    return f'echo \'{{"jobs":{jobs},"memoryBytes":9158898176,"state":"calm","reason":"calm"}}\''


def ask(function, directory, atomaut=True, **env):
    """What `function` prints, with a PATH that has the fake `atomaut` first, or has none of its own."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith('ATOMAUT_') and k != 'WORKERS'}
    without = os.pathsep.join(d for d in clean['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(d, 'atomaut')))      # the host's own `atomaut` is never asked
    path = os.path.join(directory, 'bin') + os.pathsep + without if atomaut else without
    done = subprocess.run(['sh', '-c', f'. "{BUDGET}"; {function}'], capture_output=True, text=True, timeout=60, env={**clean, 'PATH': path, **env})
    return done.stdout.strip()


class BudgetJobs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)

    def jobs(self, **env): return ask('budget_jobs', self.dir.name, **env)

    def test_a_reader_that_is_not_under_budget_run_gets_no_number(self):
        fake_atomaut(self.dir.name, answers(3))
        for lease in (None, '', 'many', '0'):
            self.assertEqual(self.jobs(**({} if lease is None else {'ATOMAUT_BUDGET_JOBS': lease})), '', lease)

    def test_with_no_atomaut_to_ask_the_lease_is_the_answer(self):
        self.assertEqual(self.jobs(atomaut=False, ATOMAUT_BUDGET_JOBS='6'), '6')

    def test_an_answer_of_what_is_free_beside_the_lease_does_not_cut_the_lease(self):
        """A11-786: the board answers what is free after every lease, the reader's own included, so 1, 2, 5 or 12 are all a lease of 6 in use or not."""
        for free in (1, 2, 5, 12):
            fake_atomaut(self.dir.name, answers(free))
            self.assertEqual(self.jobs(ATOMAUT_BUDGET_JOBS='6'), '6', free)

    def test_an_ask_that_fails_or_cannot_be_read_gives_the_lease_unchanged(self):
        for body in ('exit 1', 'echo not json', 'echo \'{"state":"calm"}\''):
            fake_atomaut(self.dir.name, body)
            self.assertEqual(self.jobs(ATOMAUT_BUDGET_JOBS='6'), '6', body)

    def test_the_answer_is_read_as_json_not_as_text(self):
        """A `jobs` in a nested object, or on another line, is not the board's answer."""
        for body, jobs in ((r"""printf '{\n  "lease": {"jobs": 9},\n  "jobs": 0\n}\n'""", '1'), (r"""printf '{\n  "lease": {"jobs": 0},\n  "jobs": 2\n}\n'""", '6'), ("""echo '{"jobs":"4"}'""", '6'), ("""echo '{"jobs":2.5}'""", '6')):
            fake_atomaut(self.dir.name, body)
            self.assertEqual(self.jobs(ATOMAUT_BUDGET_JOBS='6'), jobs, body)

    def test_an_answer_of_no_jobs_is_one(self):
        fake_atomaut(self.dir.name, answers(0))
        self.assertEqual(self.jobs(ATOMAUT_BUDGET_JOBS='6'), '1')


class BudgetWorkers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)

    def workers(self, **env): return ask('budget_workers', self.dir.name, atomaut=False, **env)

    def test_no_budget_leaves_the_count_to_the_suite(self):
        self.assertEqual(self.workers(), '')

    def test_the_jobs_the_board_gives_are_the_count(self):
        self.assertEqual(self.workers(ATOMAUT_BUDGET_JOBS='5'), '5')

    def test_one_worker_to_each_4_gib_of_the_budgets_memory_at_least_one(self):
        self.assertEqual((self.workers(ATOMAUT_BUDGET_JOBS='6', ATOMAUT_BUDGET_MEMORY=str(8 * GIB)), self.workers(ATOMAUT_BUDGET_JOBS='6', ATOMAUT_BUDGET_MEMORY=str(GIB)),
                          self.workers(ATOMAUT_BUDGET_JOBS='2', ATOMAUT_BUDGET_MEMORY=str(64 * GIB))), ('2', '1', '2'))

    def test_never_more_than_eight(self):
        self.assertEqual(self.workers(ATOMAUT_BUDGET_JOBS='16'), '8')

    def test_a_count_the_caller_set_is_left_alone(self):
        self.assertEqual(self.workers(ATOMAUT_BUDGET_JOBS='5', WORKERS='1'), '')


if __name__ == '__main__': unittest.main()
