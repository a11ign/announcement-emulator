"""A11-228: one copy in a container of the compute server's cluster, for copy_limit.py, which asks for it where $FORESAY_COPY_IN is `pod`.

A run of the corpus is one Job of one container: it starts clean, holds the memory limit the scope of a host without a cluster would, and is gone when it ends. A container is up in under half a second, but the
cluster says that one has ended a second and a half late, so the container says it itself, in the folder it shares with the caller:

    env.json    the environment of the command. It is not in the Job, which anyone who may read the cluster's jobs would see.
    output      what the command wrote, handed on to the caller's own output as it grows
    began       is there once the container runs
    waited      written by the caller then: the seconds from the Job's creation until `began` was there (A11-1197)
    ended       the status of the command, moved into place whole
    caller      held locked by the caller for as long as it lives: the container ends where it can take the lock, so a caller that is killed leaves no copy behind

The caller's home is mounted at its own path, so every path the command is given means the same file in the container. $FORESAY_COPY_IMAGE names the image, which holds system libraries and no code or page;
$FORESAY_COPY_QUEUE the queue the Job waits in, where there is one; $KUBECTL the command that reaches the cluster."""
import fcntl, json, os, shlex, subprocess, sys, threading, time, uuid

# Measured on the compute server (16 cores, 32 threads) with 56 pages read twice at each count (results/dev-loop/copy-in-a-container.md): at 24 the speech differs from that of 8 copies by as much as two readings
# at 24 differ from each other, and at 40 by more than three times that. A copy books its part of the 30 processors the containers have, and the memory most pages use: the limit is for the few that use more.
COPIES = 24
BOOKED_CPU, BOOKED_MEMORY = '1250m', 1 << 30
POLL_SECONDS = 0.05
ASK_SECONDS = 10      # how often a container that has begun and said nothing of its end is asked for
ASK_BEFORE_SECONDS = 60      # and one that has not begun: it may wait long in the cluster's queue beside dozens of others (A11-1197), and each ask is two calls of kubectl
CALLER_GONE = 130
NO_START = ('ErrImageNeverPull', 'ImagePullBackOff', 'ErrImagePull', 'InvalidImageName', 'CreateContainerConfigError', 'CreateContainerError', 'RunContainerError')


def say(text): print(f'copy_pod.py: {text}', file=sys.stderr, flush=True)


def shared_folder(env):
    """Where a caller makes the folder it shares with a container: under the home, which is all of the computer's disk that the container sees."""
    folder = os.path.join(env['HOME'], '.cache', 'foresay-copies')
    os.makedirs(folder, exist_ok=True)
    return folder


def job(name, limit, folder, command, env, cwd):
    """The Job that runs `command` in `cwd` under a memory limit of `limit` bytes."""
    home = os.path.realpath(env['HOME'])
    for path in (folder, cwd):
        if os.path.commonpath([home, os.path.realpath(path)]) != home: sys.exit(f'copy_pod.py: {path} is not under {home}, which is all the container sees')
    labels = {'app': 'foresay-copy', **({'kueue.x-k8s.io/queue-name': env['FORESAY_COPY_QUEUE']} if env.get('FORESAY_COPY_QUEUE') else {})}
    container = {
        'name': 'copy', 'image': env['FORESAY_COPY_IMAGE'], 'imagePullPolicy': 'IfNotPresent',
        'workingDir': home,      # and not `cwd`: a working folder that is gone by now is made anew by the cluster, as root, and no later reading could remove it
        'command': ['python3', os.path.abspath(__file__), 'hold', folder, cwd, '--', *command],
        # no limit of the processors: the kernel would stop a copy for the rest of each tenth of a second, and its timings with it
        'resources': {'requests': {'cpu': BOOKED_CPU, 'memory': str(min(BOOKED_MEMORY, limit))}, 'limits': {'memory': str(limit)}},
        'securityContext': {'allowPrivilegeEscalation': False, 'capabilities': {'drop': ['ALL']}},      # it is the caller, and can become nobody else
        'volumeMounts': [{'name': 'home', 'mountPath': home}, {'name': 'shm', 'mountPath': '/dev/shm'}],
    }
    pod = {
        # the numbers of the computer's processes: in a container of its own each copy has the same few, and what copies share (the fonts, the monitoring's events) is told apart by them
        'hostPID': True,
        'restartPolicy': 'Never', 'enableServiceLinks': False, 'automountServiceAccountToken': False, 'terminationGracePeriodSeconds': 1,
        'securityContext': {'runAsUser': os.getuid(), 'runAsGroup': os.getgid()}, 'containers': [container],
        'volumes': [{'name': 'home', 'hostPath': {'path': home, 'type': 'Directory'}}, {'name': 'shm', 'emptyDir': {'medium': 'Memory'}}],
    }
    return {'apiVersion': 'batch/v1', 'kind': 'Job', 'metadata': {'name': name, 'labels': labels},
            'spec': {'backoffLimit': 0, 'ttlSecondsAfterFinished': 60, 'template': {'metadata': {'labels': {'app': 'foresay-copy'}}, 'spec': pod}}}


# ---- the caller's side

def inherited(env):
    """What of `env` the command is given: all but the language of the host, which the image need not have (Python and NVDA's code stop at a language that is not installed)."""
    return {**{name: value for name, value in env.items() if name not in ('LANG', 'LANGUAGE') and not name.startswith('LC_')}, 'LANG': 'C.UTF-8'}


def kubectl(env, *words, **options): return subprocess.run([*shlex.split(env.get('KUBECTL', 'kubectl')), *words], env=env, capture_output=True, text=True, check=False, **options)


def why_not(name, env):
    """Why the Job will not end by itself any more, or None while it may."""
    pods = kubectl(env, 'get', 'pods', '-l', f'job-name={name}', '-o', 'json')
    if pods.returncode: return None      # the cluster does not answer now: it is asked again
    for pod in json.loads(pods.stdout)['items']:
        states = [each.get('state', {}) for each in pod['status'].get('containerStatuses', [])]
        for state in (each.get('waiting', {}) for each in states):
            if state.get('reason') in NO_START: return f'{state["reason"]}: {state.get("message", "")}'
        if pod['status'].get('phase') in ('Failed', 'Succeeded'):
            said = [f'{each.get("reason")} {each.get("message", "")}'.strip() for each in (state.get('terminated', {}) for state in states)]
            last = kubectl(env, 'logs', pod['metadata']['name'], '--tail=1').stdout.strip()
            return f'the container ended and gave no status: {"; ".join([*said, last]) or pod["status"].get("reason", "")}'
    gone = kubectl(env, 'get', 'job', name, '-o', 'name')
    return 'its Job is gone' if gone.returncode and 'NotFound' in gone.stderr else None


def note_wait(folder, made):
    """Leaves in `waited` the seconds that the copy of the Job made at `made` waited for its container to begin."""
    with open(os.path.join(folder, 'waited'), 'w', encoding='utf-8') as f: f.write(str(max(0.0, os.path.getmtime(os.path.join(folder, 'began')) - made)))


def follow(name, folder, env, out, on_begun=lambda: None):
    """Hands on what the command writes until it has ended: its status, or 1 where the container ended without giving one. `on_begun` is called once, when the container is first seen to have begun."""
    ended, began, asked = os.path.join(folder, 'ended'), os.path.join(folder, 'began'), time.monotonic()
    begun = False
    with open(os.path.join(folder, 'output'), 'rb') as output:
        while True:
            over = os.path.exists(ended)      # before the last of the output is read, so that none is missed
            if not begun and os.path.exists(began):      # after `ended`, so that a container that was over between two looks is told of too
                begun = True
                on_begun()
            while piece := output.read(65536): out.write(piece)
            out.flush()
            if over:
                with open(ended, encoding='utf-8') as f: return int(f.read())
            if time.monotonic() - asked > (ASK_SECONDS if begun else ASK_BEFORE_SECONDS):
                asked, why = time.monotonic(), why_not(name, env)
                if why and not os.path.exists(ended): say(why); return 1
            time.sleep(POLL_SECONDS)


def run(limit, folder, command, env, out=None, on_begun=lambda: None):
    """Runs `command` in a container under `limit` bytes and gives its status. `folder` is the caller's own, for this run alone. `on_begun` is called once the container has begun and `waited` is written."""
    name = f'foresay-copy-{uuid.uuid4().hex[:12]}'
    with open(os.path.join(folder, 'caller'), 'w', encoding='utf-8') as caller:
        fcntl.flock(caller, fcntl.LOCK_EX)
        with open(os.path.join(folder, 'env.json'), 'w', encoding='utf-8', opener=lambda path, flags: os.open(path, flags, 0o600)) as f: json.dump(inherited(env), f)
        open(os.path.join(folder, 'output'), 'wb').close()
        asked_at = time.time()
        made = kubectl(env, 'create', '-f', '-', input=json.dumps(job(name, limit, folder, command, env, os.getcwd())))
        if made.returncode: say(f'the cluster did not take the copy: {made.stderr.strip()}'); return 1
        def note_and_tell():
            note_wait(folder, asked_at)
            on_begun()
        try: return follow(name, folder, env, out or sys.stdout.buffer, note_and_tell)
        finally: kubectl(env, 'delete', 'job', name, '--ignore-not-found', '--wait=false')


# ---- the container's side

def end_with_the_caller(folder):
    """Ends the container, which is over with this process, once the caller's lock can be taken."""
    with open(os.path.join(folder, 'caller'), encoding='utf-8') as caller:
        fcntl.flock(caller, fcntl.LOCK_SH)
        os._exit(CALLER_GONE)


def hold(folder, cwd, command):
    """Runs the command in `cwd` and says how it ended. What the command leaves running ends with the container, which is over with this process."""
    with open(os.path.join(folder, 'env.json'), encoding='utf-8') as f: env = json.load(f)
    threading.Thread(target=end_with_the_caller, args=(folder,), daemon=True).start()
    open(os.path.join(folder, 'began'), 'w', encoding='utf-8').close()
    with open(os.path.join(folder, 'output'), 'ab') as output: child = subprocess.Popen(command, cwd=cwd, env=env, stdout=output, stderr=output, stdin=subprocess.DEVNULL)
    code = child.wait()
    whole = os.path.join(folder, 'ended')
    with open(f'{whole}.part', 'w', encoding='utf-8') as f: f.write(str(code if code >= 0 else 128 - code))
    os.replace(f'{whole}.part', whole)
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] != ['hold'] or sys.argv[4:5] != ['--']: sys.exit('copy_pod.py: hold <folder> <working folder> -- <command>...')
    sys.exit(hold(sys.argv[2], sys.argv[3], sys.argv[5:]))
