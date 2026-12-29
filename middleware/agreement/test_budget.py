"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_budget.py'   (from the repository root)

budget.sh (A11-783): how many jobs the board gives a reader now, never past the lease `atomaut budget run` took, and what a round reader's run is given."""
import math, os, re, subprocess, tempfile, unittest

import quiet_monitoring  # noqa: F401
import reading_turn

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


def in_turn(directory, *bodies):
    """An `atomaut` whose n-th ask runs the n-th of `bodies`, and every later one the last."""
    counter = os.path.join(directory, 'asks')
    cases = ''.join(f'{n}) {body} ;; ' for n, body in enumerate(bodies[:-1], 1))
    fake_atomaut(directory, f'echo x >> "{counter}"; case "$(($(wc -l < "{counter}")))" in {cases}*) {bodies[-1]} ;; esac')


def ask(function, directory, atomaut=True, **env):
    """What `function` prints."""
    return run(function, directory, atomaut, **env).stdout.strip()


def run(function, directory, atomaut=True, **env):
    """`function` run with a PATH that has the fake `atomaut` first, or has none of its own, and a `sleep` that returns at once and notes what it was asked for."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith('ATOMAUT_') and k != 'WORKERS'}
    without = os.pathsep.join(d for d in clean['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(d, 'atomaut')))      # the host's own `atomaut` is never asked
    fake_sleep = os.path.join(directory, 'sleeper'); os.makedirs(fake_sleep, exist_ok=True)
    with open(os.path.join(fake_sleep, 'sleep'), 'w') as f: f.write(f'#!/bin/sh\necho "$1" >> "{directory}/slept"\n')
    os.chmod(os.path.join(fake_sleep, 'sleep'), 0o755)
    path = fake_sleep + os.pathsep + (os.path.join(directory, 'bin') + os.pathsep + without if atomaut else without)
    return subprocess.run(['sh', '-c', f'. "{BUDGET}"; {function}'], capture_output=True, text=True, timeout=60, env={**clean, 'PATH': path, **env})


def slept(directory):
    path = os.path.join(directory, 'slept')
    if not os.path.exists(path): return []
    with open(path) as f: return f.read().split()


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
        nested_none = r"""printf '{\n  "lease": {"jobs": 9},\n  "jobs": 0\n}\n'"""
        fake_atomaut(self.dir.name, nested_none)
        done = run('budget_jobs', self.dir.name, ATOMAUT_BUDGET_JOBS='6', BUDGET_WAIT_SECONDS='0')
        self.assertEqual((done.returncode, done.stdout), (75, ''))
        for body, jobs in ((r"""printf '{\n  "lease": {"jobs": 0},\n  "jobs": 2\n}\n'""", '6'), ("""echo '{"jobs":"4"}'""", '6'), ("""echo '{"jobs":2.5}'""", '6')):
            fake_atomaut(self.dir.name, body)
            self.assertEqual(self.jobs(ATOMAUT_BUDGET_JOBS='6'), jobs, body)

    def test_an_answer_of_no_jobs_is_waited_out_and_then_the_whole_lease_is_given(self):
        """A11-868: it gave 1, and a reading held 8 jobs while it used 1."""
        in_turn(self.dir.name, answers(0), answers(0), answers(5))
        done = run('budget_jobs', self.dir.name, ATOMAUT_BUDGET_JOBS='8')
        self.assertEqual((done.returncode, done.stdout.strip(), slept(self.dir.name)), (0, '8', ['15', '15']))
        self.assertEqual(done.stderr.count('waiting for the board'), 1, done.stderr)
        self.assertIn('calm', done.stderr)      # the board's own reason

    def test_a_board_that_gives_no_job_until_the_limit_gives_no_number_and_75(self):
        fake_atomaut(self.dir.name, answers(0))
        done = run('budget_jobs', self.dir.name, ATOMAUT_BUDGET_JOBS='8', BUDGET_WAIT_SECONDS='45')
        self.assertEqual((done.returncode, done.stdout, slept(self.dir.name)), (75, '', ['15'] * 3))

    def test_the_limit_is_half_an_hour_unless_another_is_set(self):
        fake_atomaut(self.dir.name, answers(0))
        done = run('budget_jobs', self.dir.name, ATOMAUT_BUDGET_JOBS='8')
        self.assertEqual((done.returncode, len(slept(self.dir.name))), (75, 120))

    def test_an_ask_that_fails_while_waiting_is_no_answer(self):
        """The host is under pressure, which is when an ask is likely to be slow: it must not start the work the board refused."""
        in_turn(self.dir.name, answers(0), 'exit 1', answers(2))
        done = run('budget_jobs', self.dir.name, ATOMAUT_BUDGET_JOBS='8')
        self.assertEqual((done.stdout.strip(), slept(self.dir.name)), ('8', ['15', '15']))


class BudgetWorkers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)

    def workers(self, **env): return ask('budget_workers', self.dir.name, atomaut=False, **env)

    def test_no_budget_leaves_the_count_to_the_suite(self):
        self.assertEqual(self.workers(), '')

    def test_the_count_is_the_copies_the_cores_the_board_gives_carry(self):
        """A11-1090: a copy is 1.2 cores."""
        self.assertEqual([self.workers(ATOMAUT_BUDGET_JOBS=cores) for cores in ('1', '2', '3', '5', '7', '9', '10')], ['1', '1', '2', '4', '5', '7', '8'])

    def test_the_cores_asked_for_carry_exactly_the_copies_they_were_asked_for(self):
        """reading_turn.py rounds copies to cores upwards and `copies_on` cores to copies downwards, with the one figure budget.sh names."""
        percent = int(ask('echo "$COPY_CORES_PERCENT"', self.dir.name, atomaut=False))
        cores = [reading_turn.cores_for(copies, percent) for copies in range(1, 17)]
        self.assertEqual(percent, 120)
        self.assertEqual([cores[n - 1] for n in (1, 2, 3, 4, 5, 6, 7, 8, 12, 16)], [2, 3, 4, 5, 6, 8, 9, 10, 15, 20])
        self.assertEqual(ask('; '.join(f'copies_on {n}' for n in cores), self.dir.name, atomaut=False).split(), [str(n) for n in range(1, 17)])

    def test_one_worker_to_each_copy_of_the_budgets_memory_at_least_one(self):
        self.assertEqual((self.workers(ATOMAUT_BUDGET_JOBS='6', ATOMAUT_BUDGET_MEMORY=str(8 * GIB)), self.workers(ATOMAUT_BUDGET_JOBS='6', ATOMAUT_BUDGET_MEMORY=str(GIB)),
                          self.workers(ATOMAUT_BUDGET_JOBS='3', ATOMAUT_BUDGET_MEMORY=str(64 * GIB))), ('3', '1', '2'))

    def test_a_tab_at_its_limit_stays_inside_a_copys_memory(self):
        """A11-940: the rest of a copy beside its largest renderer held at most 1076 MB over the corpus."""
        def figure(path, pattern):
            with open(os.path.join(HERE, path)) as f: return int(re.search(pattern, f.read(), re.M).group(1))
        limit = figure('../sample-suite/tests/corpus/memory.ts', r'^export const TAB_LIMIT_MB = (\d+);')
        self.assertLessEqual(limit + 1076, figure('budget.sh', r'^COPY_MIB=(\d+)$'))
        self.assertEqual(figure('frozen_join.py', r'^LOCAL_LIMIT_MB = (\d+)'), limit)      # no page joins which every walk would end

    def test_never_more_than_eight(self):
        self.assertEqual(self.workers(ATOMAUT_BUDGET_JOBS='16'), '8')

    def test_a_board_that_gives_no_job_until_the_limit_ends_with_75_and_no_count(self):
        fake_atomaut(self.dir.name, answers(0))
        done = run('budget_workers', self.dir.name, ATOMAUT_BUDGET_JOBS='5', BUDGET_WAIT_SECONDS='0')
        self.assertEqual((done.returncode, done.stdout), (75, ''))

    def test_a_count_the_caller_set_is_left_alone(self):
        self.assertEqual(self.workers(ATOMAUT_BUDGET_JOBS='5', WORKERS='1'), '')


class CopiesByMemory(unittest.TestCase):
    """A11-1109: one rule for any number of copies, what they use together and room for one to grow to its limit."""
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)

    def holds(self, *mibs): return [int(n) for n in ask('; '.join(f'memory_holds {mib}' for mib in mibs), self.dir.name, atomaut=False).split()]

    def figure(self, name): return int(ask(f'echo "${name}"', self.dir.name, atomaut=False))

    def test_the_copies_rise_evenly_with_the_lease_from_4_to_20_gb_with_no_step_at_8(self):
        leases = list(range(4 * 1024, 20 * 1024 + 1, 256))
        copies = dict(zip(leases, self.holds(*leases)))
        self.assertEqual({copies[b] - copies[a] for a, b in zip(leases, leases[1:])}, {0, 1})
        self.assertLessEqual(max(copies[mib + 2048] - copies[mib] for mib in leases if mib + 2048 in copies), 2)
        self.assertEqual((copies[4096], copies[8192], copies[20480]), (2, 6, 18))
        self.assertGreaterEqual(min(*self.holds(8602), int(ask('copies_on 9', self.dir.name, atomaut=False))), 5)      # 8.4 GB and 9 cores, as owner-15 got

    def test_each_added_copy_costs_the_same_and_the_memory_asked_for_holds_exactly_the_copies_it_was_asked_for(self):
        """The round trip between reading_turn.py's `memory_to_ask` and `memory_holds`, for each number of copies a reading may take."""
        copy, uses = self.figure('COPY_MIB'), self.figure('COPY_USES_MIB')
        asked = [reading_turn.memory_to_ask(n, copy, uses) for n in range(1, 17)]
        self.assertEqual((asked[0], {b - a for a, b in zip(asked, asked[1:])}), (copy, {uses}))
        self.assertEqual(self.holds(*asked), list(range(1, 17)))
        self.assertEqual(self.holds(*(mib - 1 for mib in asked[1:])), list(range(1, 16)))

    def test_a_memory_under_one_copy_still_holds_one(self):
        self.assertEqual(self.holds(0, 100, 1000, 2303), [1, 1, 1, 1])
        self.assertEqual(ask('shared_holds 100; shared_holds 8192', self.dir.name, atomaut=False).split(), ['1', '3'])

    def test_what_a_copy_uses_is_the_8_copy_reading_of_a11_1069(self):
        with open(os.path.join(HERE, '../results/dev-loop/a11-1069/copies.md'), encoding='utf-8') as f: rows = [[cell.strip() for cell in line.split('|')[1:-1]] for line in f]
        head = next(row for row in rows if "copies' peaks added, GB" in row)
        first_of_8 = next(row for row in rows[rows.index(head):] if row and row[0] == '8')
        self.assertEqual(self.figure('COPY_USES_MIB'), math.ceil(float(first_of_8[head.index("copies' peaks added, GB")]) * 1024 / 8))


class RoundReaders(unittest.TestCase):
    """A11-868: the round readers ask inside no subshell that would take the 75 and read on."""
    def test_a_reader_the_board_gives_no_job_reads_nothing_and_ends_with_75(self):
        for script, args in (('run_round_readings.sh', ['held.json', 'fitted.json', 'b=.']), ('run_round2_readings.sh', ['held.json', 'devtools-linux', 'b=.'])):
            with tempfile.TemporaryDirectory() as d:
                fake_atomaut(d, answers(0))
                with open(os.path.join(d, 'bin', 'npx'), 'w') as f: f.write(f'#!/bin/sh\ntouch "{d}/read"\n')
                os.chmod(os.path.join(d, 'bin', 'npx'), 0o755)
                done = run(f'cd "{d}" && sh "{os.path.join(HERE, script)}" out {" ".join(args)}', d, ATOMAUT_BUDGET_JOBS='5', BUDGET_WAIT_SECONDS='0')
                self.assertEqual((done.returncode, os.path.exists(os.path.join(d, 'read'))), (75, False), (script, done.stderr))


if __name__ == '__main__': unittest.main()
