"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)"""
import json, os, subprocess, sys, tempfile, unittest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
WORKFLOW = os.path.join(HERE, '..', '..', '.github', 'workflows', 'production-exam.yml')
BUILD = '160.0.8195.19'

# `gh` as macos_shards.py asks it: the run, its jobs and artifacts from a fixture, a download that writes one file, and every call logged.
STAND_IN = f'''#!{sys.executable}
import json, os, sys
home, args = os.path.dirname(os.path.abspath(__file__)), sys.argv[1:]
with open(os.path.join(home, 'calls'), 'a') as f: f.write(' '.join(args) + '\\n')
with open(os.path.join(home, 'fixture.json')) as f: fixture = json.load(f)
if args[0] == 'api':
    kind = 'jobs' if '/jobs?' in args[1] else 'artifacts' if '/artifacts?' in args[1] else 'run'
    print(json.dumps(fixture[kind]))
elif args[:2] == ['run', 'download']:
    out = os.path.join(args[args.index('--dir') + 1], 'held-out')
    os.makedirs(out)
    with open(os.path.join(out, 'name'), 'w') as f: f.write(args[args.index('--name') + 1])
    with open(os.path.join(home, 'downloaded-to'), 'a') as f: f.write(args[args.index('--dir') + 1] + '\\n')
    if fixture.get('cut_short'): sys.exit('connection reset')
'''


def job(shard, state, number):
    ran = {'runner_name': 'GitHub Actions 1', 'steps': [{}], 'started_at': '2026-12-22T03:53:54Z'}
    never = {'runner_name': None, 'steps': []}
    shape = {'read': ('completed', 'success', ran), 'no runner': ('completed', 'cancelled', never), 'failed': ('completed', 'failure', ran), 'waiting': ('queued', None, never)}
    status, conclusion, runner = shape[state]
    return {'id': number, 'name': f'reading ({BUILD}, 1.66.0, {shard})', 'status': status, 'conclusion': conclusion, 'run_attempt': 1, **runner}


class Gh(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='ae-shards-')
        self.addCleanup(self.temporary.cleanup)
        self.home = self.temporary.name
        with open(os.path.join(self.home, 'gh'), 'w') as f: f.write(STAND_IN)
        os.chmod(os.path.join(self.home, 'gh'), 0o755)
        self.out = os.path.join(self.home, 'out')

    def given(self, *states, run_status='completed', cut_short=False, expired=()):
        jobs = [{'id': 1, 'name': 'draft', 'status': 'completed', 'conclusion': 'success'}] + [job(n, state, 100 + n) for n, state in enumerate(states, 1)]
        artifacts = [{'name': f'production-exam-6-{BUILD}-shard-{n}', 'expired': n in expired} for n, state in enumerate(states, 1) if state != 'no runner']
        with open(os.path.join(self.home, 'fixture.json'), 'w') as f:
            json.dump({'run': {'status': run_status}, 'jobs': {'jobs': jobs}, 'artifacts': {'artifacts': artifacts}, 'cut_short': cut_short}, f)

    def tool(self, *args):
        env = {**os.environ, 'PATH': f'{self.home}{os.pathsep}{os.environ["PATH"]}'}
        return subprocess.run([sys.executable, os.path.join(HERE, 'macos_shards.py'), *args], capture_output=True, text=True, env=env)

    def calls(self, start):
        with open(os.path.join(self.home, 'calls')) as f: return [line.strip() for line in f if line.startswith(start)]

    def held(self, shard): return os.path.join(self.out, BUILD, f'shard-{shard}', 'held-out', 'name')


class Status(Gh):
    def test_each_shard_of_a_mixed_run_has_its_state_and_attempt(self):
        self.given('read', 'no runner', 'failed', 'waiting')
        done = self.tool('status', '7')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([' '.join(line.split()) for line in done.stdout.splitlines()], [
            f'{BUILD}/1 read attempt 1 started 2026-12-22T03:53:54Z', f'{BUILD}/2 no runner attempt 1', f'{BUILD}/3 failed attempt 1 started 2026-12-22T03:53:54Z', f'{BUILD}/4 waiting attempt 1', '1 of 4 read'])


    def test_a_run_just_re_run_that_lists_no_job_yet_is_said_to_be_one(self):
        self.given()
        self.assertIn('just re-run', self.tool('status', '7').stderr)


class Fetch(Gh):
    def test_only_the_read_shards_are_downloaded_in_the_layout_merge_shards_takes(self):
        self.given('read', 'no runner', 'failed', 'waiting')
        self.assertEqual(self.tool('fetch', '7', self.out).returncode, 0)
        with open(self.held(1)) as f: self.assertEqual(f.read(), f'production-exam-6-{BUILD}-shard-1')
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, BUILD))), ['shard-1'])

    def test_a_shard_that_is_there_is_not_downloaded_or_written_again(self):
        self.given('read', 'read')
        os.makedirs(os.path.dirname(self.held(1)))
        with open(self.held(1), 'w') as f: f.write('kept')
        self.assertEqual(self.tool('fetch', '7', self.out).returncode, 0)
        with open(self.held(1)) as f: self.assertEqual(f.read(), 'kept')
        self.assertEqual(len(self.calls('run download')), 1)

    def test_a_download_cut_short_is_not_held(self):
        self.given('read', cut_short=True)
        self.assertNotEqual(self.tool('fetch', '7', self.out).returncode, 0)
        self.assertEqual(os.listdir(os.path.join(self.out, BUILD)), [])

    def test_a_download_is_put_together_outside_the_shards_root_merge_shards_reads(self):
        self.given('read')
        self.tool('fetch', '7', self.out)
        with open(os.path.join(self.home, 'downloaded-to')) as f: self.assertEqual(os.path.dirname(f.read().strip()), self.out)

    def test_an_expired_shard_is_reported_after_the_others_are_fetched(self):
        self.given('read', 'read', expired=(1,))
        done = self.tool('fetch', '7', self.out)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn(f'{BUILD}/1', done.stderr)
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, BUILD))), ['shard-2'])

    def test_another_run_is_refused_in_a_folder_that_holds_one(self):
        self.given('read', 'read')
        self.tool('fetch', '7', self.out)
        done = self.tool('fetch', '8', self.out)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('holds the shards of run 7', done.stderr)


class Refill(Gh):
    def refused(self, message, *args):
        done = self.tool('refill', '7', *args)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn(message, done.stderr)
        self.assertEqual(self.calls('run rerun'), [])

    def test_the_lost_shards_are_re_run_and_the_read_ones_are_not(self):
        self.given('read', 'no runner', 'no runner')
        done = self.tool('refill', '7')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.calls('run rerun'), ['run rerun 7 --repo a11ign/announcement-emulator --failed'])
        self.assertIn(f'{BUILD}/2, {BUILD}/3', done.stdout)

    def test_refused_while_the_run_is_going(self):
        self.given('read', 'no runner', run_status='in_progress')
        self.refused('still going')

    def test_refused_when_nothing_is_lost(self):
        self.given('read', 'read')
        self.refused('no lost shard')

    def test_refused_when_a_shard_failed_on_a_runner(self):
        self.given('failed', 'no runner')
        self.refused(f'failed on a runner, a fault to read and not a queue loss: {BUILD}/1')

    def test_one_named_shard_is_re_run_by_its_job_even_beside_a_failed_one(self):
        self.given('failed', 'no runner', 'no runner')
        self.assertEqual(self.tool('refill', '7', '--shard', f'{BUILD}/3').returncode, 0)
        self.assertEqual(self.calls('run rerun'), ['run rerun --repo a11ign/announcement-emulator --job 103'])

    def test_a_named_shard_that_was_read_or_failed_or_is_not_there_is_refused(self):
        self.given('read', 'failed')
        self.refused('is not lost', '--shard', f'{BUILD}/1')
        self.refused('failed on a runner', '--shard', f'{BUILD}/2')
        self.refused('no shard', '--shard', f'{BUILD}/9')


class Workflow(unittest.TestCase):
    def reading(self):
        with open(WORKFLOW, encoding='utf-8') as f: return yaml.safe_load(f)['jobs']['reading']

    def test_a_re_run_shard_replaces_its_own_artifact(self):
        uploads = [step for step in self.reading()['steps'] if step.get('uses', '').startswith('actions/upload-artifact@')]
        self.assertEqual([step['with'].get('overwrite') for step in uploads], [True])

    def test_a_push_to_a_merge_queue_branch_reads_nothing(self):
        self.assertIn("github.ref_name != github.event.repository.default_branch && !startsWith(github.ref_name, 'gh-readonly-queue/')", self.reading()['if'])


if __name__ == '__main__': unittest.main()
