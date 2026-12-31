"""A copy in a container (copy_pod.py), over a stand-in for `kubectl` that runs the Job's own command as a process here. What only a cluster shows (the limit, that everything left ends with the container) is not
tested here: the measurements are in results/dev-loop/copy-in-a-container.md."""
import io, json, os, signal, stat, subprocess, sys, tempfile, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import copy_limit                 # noqa: E402
import copy_pod                   # noqa: E402

# $CLUSTER is its folder: `how` says what becomes of a Job, `calls` is what it was asked. The states are those a real cluster gave (2026-12-31).
KUBECTL = '''import json, os, subprocess, sys
at = lambda name: os.path.join(os.environ['CLUSTER'], name)
words, how = sys.argv[1:], open(at('how')).read()
with open(at('calls'), 'a') as f: f.write(json.dumps(words) + '\\n')
if words[0] == 'create':
    if how == 'refuses': sys.exit('admission denied')
    job = json.load(sys.stdin); json.dump(job, open(at('job'), 'w'))
    [container] = job['spec']['template']['spec']['containers']
    if how == 'folder goes': os.rmdir(os.environ['WORK'])
    if how in ('runs', 'folder goes'):
        os.makedirs(container['workingDir'], exist_ok=True)      # as a real cluster does, and as root
        hold = subprocess.Popen([sys.executable, *container['command'][1:]], cwd=container['workingDir'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        open(at('pid'), 'w').write(str(hold.pid))
elif words[:2] == ['get', 'pods']:
    states = {'runs': ('Running', {'running': {}}), 'folder goes': ('Failed', {'terminated': {'reason': 'Error'}}), 'no image': ('Pending', {'waiting': {'reason': 'ErrImageNeverPull', 'message': 'image is not present'}}),
              'waits': ('Pending', {'waiting': {'reason': 'ContainerCreating'}}), 'dies': ('Failed', {'terminated': {'reason': 'StartError', 'message': 'python3 not found'}})}
    if how == 'gone': print(json.dumps({'items': []})); sys.exit()
    phase, state = states[how]
    print(json.dumps({'items': [{'metadata': {'name': 'the-pod'}, 'status': {'phase': phase, 'containerStatuses': [{'state': state}]}}]}))
elif words[:2] == ['get', 'job']:
    if how == 'gone': sys.exit('Error from server (NotFound): jobs.batch not found')
elif words[0] == 'logs': print('its last words')
'''


class Cluster(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory(); self.addCleanup(held.cleanup)
        self.home = os.path.realpath(held.name)
        self.folder, self.cluster = os.path.join(self.home, 'folder'), os.path.join(self.home, 'cluster')
        os.mkdir(self.folder); os.mkdir(self.cluster)
        script = os.path.join(self.home, 'kubectl.py')
        with open(script, 'w', encoding='utf-8') as f: f.write(KUBECTL)
        self.env = {**os.environ, 'HOME': self.home, 'CLUSTER': self.cluster, 'KUBECTL': f'{sys.executable} {script}', 'FORESAY_COPY_IMAGE': 'an-image:1', 'LANG': 'en_GB.UTF-8', 'LC_TIME': 'en_GB.UTF-8'}
        before = os.getcwd(); os.chdir(self.home); self.addCleanup(os.chdir, before)

    def cluster_that(self, how):
        with open(os.path.join(self.cluster, 'how'), 'w', encoding='utf-8') as f: f.write(how)

    def job(self):
        with open(os.path.join(self.cluster, 'job'), encoding='utf-8') as f: return json.load(f)

    def calls(self):
        with open(os.path.join(self.cluster, 'calls'), encoding='utf-8') as f: return [json.loads(line) for line in f]

    def run_copy(self, *command, how='runs'):
        """(the status, what was handed on, what was said) of a copy that runs `command`."""
        self.cluster_that(how)
        out = io.BytesIO()
        with mock.patch.object(copy_pod, 'ASK_SECONDS', 0.2), mock.patch.object(copy_pod, 'ASK_BEFORE_SECONDS', 0.2), mock.patch.object(copy_pod, 'say') as say: status = copy_pod.run(1 << 30, self.folder, list(command), self.env, out)
        return status, out.getvalue().decode(), ' '.join(call.args[0] for call in say.call_args_list)


class Ran(Cluster):
    def test_the_output_and_the_status_of_the_command_are_the_callers(self):
        self.assertEqual(self.run_copy('sh', '-c', 'echo one; echo two >&2; exit 7'), (7, 'one\ntwo\n', ''))

    def test_output_far_over_one_read_is_handed_on_whole(self):
        status, out, _ = self.run_copy(sys.executable, '-c', "print('x' * 1_000_000)")
        self.assertEqual((status, len(out)), (0, 1_000_001))

    def test_a_command_that_a_signal_ended_gives_128_and_the_signal(self):
        self.assertEqual(self.run_copy('sh', '-c', 'kill -TERM $$')[0], 128 + signal.SIGTERM)

    def test_the_command_has_the_callers_environment_but_for_its_language(self):
        self.env['AE_RECORD'] = 'a name'
        _, out, _ = self.run_copy(sys.executable, '-c', "import os; print(os.environ['AE_RECORD'], os.environ['LANG'], os.environ.get('LC_TIME'))")
        self.assertEqual(out, 'a name C.UTF-8 None\n')

    def test_the_command_runs_in_the_folder_the_caller_is_in(self):
        work = os.path.join(self.home, 'work'); os.mkdir(work); os.chdir(work)
        self.assertEqual(self.run_copy('pwd'), (0, f'{work}\n', ''))

    def test_a_working_folder_that_goes_before_the_container_starts_ends_the_copy_and_is_not_made_anew(self):
        work = os.path.join(self.home, 'work'); os.mkdir(work); os.chdir(work)
        self.env['WORK'] = work
        status, _, said = self.run_copy('true', how='folder goes')
        self.assertEqual((status, os.path.exists(work)), (1, False))
        self.assertIn('the container ended and gave no status', said)

    def test_the_environment_is_in_a_file_of_the_callers_alone_and_not_in_the_job(self):
        self.env['A_TOKEN'] = 'not for the cluster'
        self.run_copy('true')
        self.assertNotIn('not for the cluster', json.dumps(self.job()))
        self.assertEqual(stat.S_IMODE(os.stat(os.path.join(self.folder, 'env.json')).st_mode), 0o600)

    def test_the_job_is_taken_away_when_the_copy_has_ended(self):
        self.run_copy('true')
        self.assertEqual(self.calls()[-1][:3], ['delete', 'job', self.job()['metadata']['name']])

    def test_a_container_whose_caller_was_killed_ends(self):
        self.cluster_that('runs')
        caller = subprocess.Popen([sys.executable, '-c', f'import os, sys; sys.path.insert(0, {HERE!r}); import copy_pod; copy_pod.run(1 << 30, {self.folder!r}, ["sleep", "20"], dict(os.environ))'], env=self.env)
        self.until(lambda: os.path.exists(os.path.join(self.folder, 'began')))
        with open(os.path.join(self.cluster, 'pid'), encoding='utf-8') as f: container = int(f.read())
        os.kill(container, 0)      # it runs
        caller.kill(); caller.wait()
        self.until(lambda: not self.runs(container))

    def until(self, true):
        deadline = time.monotonic() + 15
        while not true():
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.02)

    def runs(self, pid):
        try: os.kill(pid, 0)
        except ProcessLookupError: return False
        return True


class DidNotRun(Cluster):
    def test_a_copy_the_cluster_cannot_run_ends_with_its_reason(self):
        for how, reason in (('refuses', 'admission denied'), ('no image', 'ErrImageNeverPull: image is not present'), ('dies', 'StartError python3 not found; its last words'), ('gone', 'its Job is gone')):
            with self.subTest(how):
                status, _, said = self.run_copy('true', how=how)
                self.assertEqual(status, 1)
                self.assertIn(reason, said)

    def test_a_copy_that_waits_for_its_place_is_not_given_up(self):
        self.cluster_that('waits')
        self.assertIsNone(copy_pod.why_not('a-job', self.env))


class Asked(unittest.TestCase):
    """A11-1197: many copies may wait in the cluster's queue, and each ask is two calls of kubectl."""
    def test_a_container_that_has_not_begun_is_asked_after_at_the_slow_pace_and_after_that_at_the_fast_one(self):
        with tempfile.TemporaryDirectory() as folder:
            open(os.path.join(folder, 'output'), 'wb').close()
            clock, asked = [0.0], []

            def pass_a_second(_):
                clock[0] += 1
                if clock[0] == 150: open(os.path.join(folder, 'began'), 'w').close()

            def why_not(name, env):
                asked.append(clock[0])
                return 'enough' if clock[0] > 180 else None

            with mock.patch.object(copy_pod.time, 'monotonic', lambda: clock[0]), mock.patch.object(copy_pod.time, 'sleep', pass_a_second), mock.patch.object(copy_pod, 'why_not', why_not), mock.patch.object(copy_pod, 'say'):
                self.assertEqual(copy_pod.follow('a-job', folder, {}, io.BytesIO()), 1)
        self.assertEqual(asked, [61, 122, 150, 161, 172, 183])


class Waited(Cluster):
    """A11-1197: what of a copy's time was spent in the cluster's queue."""
    def waited(self):
        with open(os.path.join(self.folder, 'waited'), encoding='utf-8') as f: return float(f.read())

    def test_the_caller_is_told_once_that_the_container_has_begun_with_the_wait_written(self):
        self.cluster_that('runs')
        told = []
        self.assertEqual(copy_pod.run(1 << 30, self.folder, ['true'], self.env, io.BytesIO(), on_begun=lambda: told.append(self.waited())), 0)
        self.assertEqual(len(told), 1)
        self.assertTrue(0 <= told[0] < 10, told)

    def test_the_wait_is_from_the_jobs_creation_to_the_containers_start_and_never_less_than_none(self):
        began = os.path.join(self.folder, 'began')
        open(began, 'w', encoding='utf-8').close()
        os.utime(began, (1000.0, 1000.0))
        for made, waited in ((997.0, 3.0), (1001.0, 0.0)):
            copy_pod.note_wait(self.folder, made)
            self.assertEqual(self.waited(), waited)

    def test_a_container_that_never_begins_is_not_told_of(self):
        self.cluster_that('dies')
        told = []
        with mock.patch.object(copy_pod, 'say'): self.assertEqual(copy_pod.run(1 << 30, self.folder, ['true'], self.env, io.BytesIO(), on_begun=lambda: told.append(1)), 1)
        self.assertEqual((told, os.path.exists(os.path.join(self.folder, 'waited'))), ([], False))


class TheJob(Cluster):
    def made(self, **env): return copy_pod.job('a-job', 5 << 20, self.folder, ['true'], {**self.env, **env}, self.home)

    def container(self): return self.made()['spec']['template']['spec']['containers'][0]

    def test_the_limit_is_the_containers_and_the_processors_have_none(self):
        self.assertEqual(self.container()['resources']['limits'], {'memory': str(5 << 20)})

    def test_a_copy_books_what_most_pages_use_and_never_more_than_its_limit(self):
        """The cluster refuses a container that asks for more than its limit."""
        def booked(limit): return copy_pod.job('a-job', limit, self.folder, ['true'], self.env, self.home)['spec']['template']['spec']['containers'][0]['resources']['requests']
        self.assertEqual(booked(2304 << 20), {'cpu': '1250m', 'memory': str(1 << 30)})
        self.assertEqual(booked(200 << 20), {'cpu': '1250m', 'memory': str(200 << 20)})

    def test_the_loop_takes_the_same_number_of_copies(self):
        said = subprocess.run(['sh', '-c', '. ./budget.sh; echo "$POD_COPIES"'], cwd=os.path.dirname(os.path.abspath(copy_pod.__file__)), capture_output=True, text=True, check=True).stdout
        self.assertEqual(int(said), copy_pod.COPIES)

    def test_the_copies_a_reading_starts_all_find_a_place_at_once(self):
        """The containers have 30 processors (control's compute-server.yml)."""
        self.assertLessEqual(copy_pod.COPIES * int(copy_pod.BOOKED_CPU.removesuffix('m')), 30_000)

    def test_a_copy_is_run_once_as_the_caller_with_process_numbers_no_other_copy_has(self):
        job = self.made(); pod = job['spec']['template']['spec']
        self.assertEqual((job['spec']['backoffLimit'], pod['restartPolicy'], pod['hostPID']), (0, 'Never', True))
        self.assertEqual(pod['securityContext'], {'runAsUser': os.getuid(), 'runAsGroup': os.getgid()})
        self.assertEqual(self.container()['securityContext'], {'allowPrivilegeEscalation': False, 'capabilities': {'drop': ['ALL']}})

    def test_the_callers_home_is_at_its_own_path_and_what_is_outside_it_is_refused(self):
        self.assertEqual(self.container()['volumeMounts'][0]['mountPath'], self.home)
        with self.assertRaises(SystemExit) as refused: copy_pod.job('a-job', 1, '/tmp', ['true'], self.env, self.home)
        self.assertIn('is not under', str(refused.exception.code))

    def test_it_waits_in_a_queue_only_where_one_is_named(self):
        self.assertEqual(self.made()['metadata']['labels'], {'app': 'foresay-copy'})
        self.assertEqual(self.made(FORESAY_COPY_QUEUE='foresay')['metadata']['labels']['kueue.x-k8s.io/queue-name'], 'foresay')


class AskedFor(unittest.TestCase):
    def test_copy_limit_puts_the_copy_in_a_container_where_it_is_asked_to_and_reads_its_kills(self):
        def run(limit, folder, words, env, **_):
            self.assertEqual((limit, words[0], words[1:3], words[-2:]), (300 * copy_limit.MIB, 'python3', [os.path.abspath(copy_limit.__file__), 'inside'], ['--', 'read']))
            with open(words[words.index('--status') + 1], 'w', encoding='utf-8') as f: json.dump({'kills': 2, 'peakMb': 9}, f)
            with open(os.path.join(env['COPY_LIMIT_NOTES'], 'a.json'), 'w', encoding='utf-8') as f: json.dump({'address': 'a'}, f)
            return 5
        with tempfile.TemporaryDirectory() as home, mock.patch.object(copy_pod, 'run', run): ended = copy_limit.attempt(1, 300, [], ['read'], {**os.environ, 'HOME': home, 'FORESAY_COPY_IN': 'pod'})
        self.assertEqual(ended, (5, {'kills': 2, 'peakMb': 9}, [{'address': 'a'}]))

    def test_the_folder_it_shares_with_the_container_is_one_the_container_sees(self):
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, 'HOME': home, 'FORESAY_COPY_IN': 'pod', 'FORESAY_COPY_IMAGE': 'an-image'}
            def run(limit, folder, words, given, **_): copy_pod.job('a-job', limit, folder, words, given, home); return 0      # job() ends the caller where the folder is not under the home
            with mock.patch.object(copy_pod, 'run', run): self.assertEqual(copy_limit.attempt(1, 300, [], ['read'], env)[0], 0)


if __name__ == '__main__': unittest.main()
