"""A11-1057: one copy under a memory limit the kernel holds (copy_limit.sh).

    python3 copy_limit.py run --workers <n> --each-mib <MiB> -- <command>...

The command runs in a systemd scope of its own, beside the caller's, with `MemoryMax` of <MiB> for each worker, no swap and `OOMPolicy=continue`, under pass_scope.py, so that it ends when this process does, and so
with the pass that holds it. The session bus is disabled for it, so that its browser cannot leave. The limits are read back inside the scope before the command starts. With $FORESAY_COPY_IN `pod` a container of
the compute server's cluster takes the scope's place (copy_pod.py), and the rest is the same.

Over the limit the kernel ends one process, normally a page's tab. The corpus walk's test says so for its page (sample-suite/tests/corpus/memory.ts). A process ended that no test accounts for (a runtime, the
browser) leaves the run not to be trusted: the page that was open then is named in $COPY_LIMIT_OVER and the command is run again, and its test reports that page without opening it. Where several pages were open,
it is first run again with one worker. After REFUSE_AT such pages the reading is refused: `test-results/report.json` and the run's summary are removed, so that no caller keeps it.

    python3 copy_limit.py kills <log>      the processes killed in the copies that wrote to <log>

$COPY_LIMIT_LOG, where set, gets one line of JSON for the copy: the processes killed, the group's peak, its limit, the pages over it and, where it waited in the cluster's queue, for how long."""
import argparse, glob, json, os, re, subprocess, sys, tempfile, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import copy_pod, pass_scope      # noqa: E402
try: from monitor import events      # A11-1062: what a pass reports, where it does
except ImportError: events = None

MIB = 1024 * 1024
REFUSE_AT = 3
BUS = 'DBUS_SESSION_BUS_ADDRESS'
NO_BUS = 'disabled:'
RESULTS = (os.path.join('test-results', 'report.json'), os.path.join('test-results', 'announcement-emulator', 'run.json'))


# Chromium gives a tab's renderer 300. A copy started from an agent's run carries 500, and the kernel then ends the runner or a worker with the tab, or in its place (A11-1181)
OWN_ADJ = 200
ADJ_FILE = '/proc/self/oom_score_adj'


def put_tabs_first():
    """Lowers this process, and so everything the copy starts, to below a tab in the kernel's choice of what to end. Never raises it, and a host that refuses leaves it as it was."""
    try:
        if int(read(ADJ_FILE)) > OWN_ADJ:
            with open(ADJ_FILE, 'w', encoding='utf-8') as f: f.write(str(OWN_ADJ))
    except OSError as error:
        print(f'copy_limit.py: the copy keeps its oom_score_adj, and the kernel may end more than the tab: {error}', file=sys.stderr, flush=True)


def say(text): print(f'copy_limit.py: {text}', file=sys.stderr, flush=True)


def read(path):
    with open(path, encoding='utf-8') as f: return f.read()


def oom_kills(group):
    return next((int(line.split()[1]) for line in read(os.path.join(group, 'memory.events')).splitlines() if line.startswith('oom_kill ')), 0)


# ---- inside the scope

def inside(limit, status_file, command):
    """Holds the command to the limit it was started under: read back first, and what was killed and held is written to `status_file` once the command has ended."""
    group = pass_scope.group_of()
    held = {name: read(os.path.join(group, name)).strip() for name in ('memory.max', 'memory.swap.max')}
    if held != {'memory.max': str(limit), 'memory.swap.max': '0'}:
        sys.exit(f'copy_limit.py: not started: the scope holds memory.max {held["memory.max"]} and memory.swap.max {held["memory.swap.max"]}, not {limit} and 0')
    env = {**os.environ, BUS: NO_BUS, 'COPY_LIMIT_MB': str(limit // MIB), 'COPY_LIMIT_EVENTS': os.path.join(group, 'memory.events')}
    done = subprocess.run(command, env=env, check=False, close_fds=False)
    peak = os.path.join(group, 'memory.peak')
    with open(status_file, 'w', encoding='utf-8') as f:
        json.dump({'kills': oom_kills(group), 'peakMb': int(read(peak)) // MIB if os.path.exists(peak) else None}, f)
    return done.returncode if done.returncode >= 0 else 128 - done.returncode


# ---- the scope

def systemd_env(env):
    """The environment `systemd-run` is given: the session bus as it was before the caller disabled it ($COPY_LIMIT_BUS), else the user manager's own."""
    out = {k: v for k, v in env.items() if k != BUS}
    address = env.get('COPY_LIMIT_BUS') or env.get(BUS, '')
    if address and address != NO_BUS: out[BUS] = address
    out.setdefault('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}')
    return out


def inside_words(limit, status_file, command): return [os.path.abspath(__file__), 'inside', '--limit', str(limit), '--status', status_file, '--', *command]


def scope_command(limit, status_file, command, env):
    ask = ['systemd-run', '--user', '--scope', '--quiet', '--collect']
    # as pass_scope.sh: a caller outside the user manager has no slice to hand on
    if subprocess.run([*ask, '--slice-inherit', 'true'], env=systemd_env(env), capture_output=True, check=False).returncode == 0: ask.append('--slice-inherit')
    ends_with = ['--with', str(os.getpid())]      # this process is the pass's where there is one, so the copy ends with it, and with the pass
    supervisor = os.path.join(HERE, 'pass_scope.py')
    return [*ask, '-p', f'MemoryMax={limit}', '-p', 'MemorySwapMax=0', '-p', 'OOMPolicy=continue',
            sys.executable, supervisor, 'run', *ends_with, '--', sys.executable, *inside_words(limit, status_file, command)]


def attempt(workers, each_mib, over, command, env, began=lambda waited: None):
    """One run of the command: (its exit status, what the scope saw or None where it did not start, the notes of the tests). `began` is called as the command starts, with the seconds it waited for room: at once in a
    scope, and once its container has begun in the cluster (A11-1197), or never where that does not."""
    limit = each_mib * workers * MIB
    in_pod = env.get('FORESAY_COPY_IN') == 'pod'
    with tempfile.TemporaryDirectory(prefix='copy-limit-', dir=copy_pod.shared_folder(env) if in_pod else None) as folder:
        notes, status_file = os.path.join(folder, 'notes'), os.path.join(folder, 'status.json')
        os.mkdir(notes)
        given = {**env, 'COPY_LIMIT_NOTES': notes, 'COPY_LIMIT_OVER': json.dumps(over), 'WORKERS': str(workers)}
        given.setdefault('COPY_LIMIT_BUS', env.get(BUS, ''))
        if in_pod:
            ended = copy_pod.run(limit, folder, ['python3', *inside_words(limit, status_file, command)], given, on_begun=lambda: began(float(read(os.path.join(folder, 'waited')))))
        else:
            began(0.0)
            ended = subprocess.run(scope_command(limit, status_file, command, given), env=systemd_env(given), check=False, close_fds=False).returncode
        status = json.loads(read(status_file)) if os.path.exists(status_file) else None
        return ended, status, [json.loads(read(path)) for path in sorted(glob.glob(os.path.join(notes, '*.json')))]


# ---- what was killed, and on which page

def unaccounted(kills, notes):
    """(whether a process was killed that no test accounted for, the pages that were open then). A note is a test's: the count of kills as it began (`from`) and as it ended (`to`, none where it never did), and
    `over` where its own page's tab was what was killed."""
    covered = set()
    for note in notes:
        if note.get('over'): covered.update(range(note['from'] + 1, note['to'] + 1))
    left = set(range(1, kills + 1)) - covered
    open_then = [note['address'] for note in notes if not note.get('over') and left & set(range(note['from'] + 1, note.get('to', kills) + 1))]
    return bool(left), sorted(set(open_then))


def numbered_recordings(env):
    """The recordings under the numbered names a runtime takes where AE_RECORD's is taken (runtime/main.py `claim`, A11-1099): `walk-2.jsonl.gz` for `walk.jsonl.gz`."""
    name = env.get('AE_RECORD', '').replace('%p', '*')
    if not name: return set()
    extension = next((e for e in ('.jsonl.gz', '.jsonl', '.gz') if name.endswith(e)), os.path.splitext(name)[1])
    stem = name.removesuffix(extension)
    number = re.compile(rf'-\d+{re.escape(extension)}$')
    return {path for path in glob.glob(f'{stem}-*{extension}') if number.search(path)}


def forget(env, before):
    """What an attempt that is read again left: the recordings of its runtimes, which would be replayed as part of the reading. Of the numbered ones only those the attempt made: one that was there `before` it is another run's."""
    if env.get('AE_RECORD'):
        for path in {*glob.glob(env['AE_RECORD'].replace('%p', '*')), *(numbered_recordings(env) - before)}: os.remove(path)


def discarded(env, reason):
    """Tells the monitoring that a reading is lost, unless the run is of a queue's copy: its page is read again, and page_queue.py says where the reading is lost."""
    if not env.get('FORESAY_COPY'): report('discarded', reason=reason)


def counted(env):
    """Whether the pages of the run that just ended count. A queue's copy that left no whole reading has its page read again (page_queue.py), which would count it twice."""
    if not env.get('FORESAY_COPY'): return True
    if not all(map(os.path.isfile, RESULTS)): return False
    return not any(worker.get('failure') for worker in json.loads(read(RESULTS[1])).get('workers', []))


def refuse(why):
    say(f'the reading is refused: {why}')
    for path in RESULTS:
        if os.path.exists(path): os.remove(path)
    return 1


def log(env, kills, peak, limit_mb, over, blamed, refused=False, waited=0.0):
    """`waited` is the seconds the runs waited for room in the cluster's queue, which page_queue.py takes off the page's time. `blamed` are the pages a kill no test accounted
    for was laid on. A run of a queue's copy ($FORESAY_COPY, A11-1150) says which copy it was of, so that page_queue.py counts them over the copy's runs."""
    copy = {'copy': env['FORESAY_COPY'], 'blamed': blamed, **({'refused': True} if refused else {})} if env.get('FORESAY_COPY') else {}
    if env.get('COPY_LIMIT_LOG'):
        with open(env['COPY_LIMIT_LOG'], 'a', encoding='utf-8') as f: f.write(json.dumps({'kills': kills, 'peakMb': peak, 'limitMb': limit_mb, 'overLimit': over, **({'waited': round(waited, 3)} if waited else {}), **copy}) + '\n')


def chromium_of(env):
    """The build a copy reads with: both reading scripts name its cache folder after it."""
    return os.path.basename(os.path.normpath(env.get('ANNOUNCEMENT_EMULATOR_PATH') or 'unknown'))


def report(event, **fields):
    if events: events.emit(event, **fields)


def copy_start(run_id, env):
    report('copy-start', run=run_id, pid=os.getpid(), born=events and events.born(os.getpid()), chromium=chromium_of(env))


def told_attempt(run_id, workers, each_mib, over, command, env):
    """`attempt`, told to the monitoring as `copy-start` once its command starts (A11-1197: a copy that waits for room is not running), and the seconds it waited for that. A copy of the cluster is told of as
    `copy-wait` before, so that a pass which dies while all its copies wait is not lost without a word."""
    waits = []

    def began(waited):
        waits.append(waited)
        copy_start(run_id, env)

    if env.get('FORESAY_COPY_IN') == 'pod': report('copy-wait', run=run_id, chromium=chromium_of(env))
    outcome = attempt(workers, each_mib, over, command, {**env, 'FORESAY_RUN': run_id}, began)
    return (*outcome, sum(waits))


def kills_in(path):
    """The processes killed in the copies whose lines `path` holds; 0 where no copy wrote one."""
    return sum(json.loads(line)['kills'] for line in read(path).splitlines()) if os.path.exists(path) else 0


def run(workers, each_mib, command, env):
    over, total, peak, waited = [], 0, 0, 0.0
    while True:
        # A11-1062: each run of the command has a number of its own, so that what a dropped one read is not counted
        run_id = uuid.uuid4().hex[:12]
        before = numbered_recordings(env)
        status, seen, notes, one_wait = told_attempt(run_id, workers, each_mib, over, command, env)
        waited += one_wait
        if seen is None:
            report('copy-end', run=run_id, kept=counted(env), peakMb=None, killed=False)
            say('the copy did not start, or its own supervisor was killed')
            if status: return status
            discarded(env, 'runtime-failed')
            return refuse('nothing says what the copy held')
        total += seen['kills']; peak = max(peak, seen['peakMb'] or 0)
        killed, open_then = unaccounted(seen['kills'], notes)
        suspects = [address for address in open_then if address not in over]
        ended = {'run': run_id, 'peakMb': seen['peakMb'], 'killed': killed}
        if not killed:
            report('copy-end', kept=counted(env), **ended)
            over_now = sorted({*over, *(note['address'] for note in notes if note.get('over'))})
            log(env, total, peak, each_mib * workers, over_now, over, waited=waited)
            return status
        forget(env, before)
        if workers > 1 and len(suspects) != 1:
            say(f'a process was killed at the memory limit with {len(suspects)} pages open: read again with one worker')
            report('copy-end', kept=False, **ended)
            workers = 1
            continue
        over += suspects
        if not suspects or len(over) >= REFUSE_AT:
            log(env, total, peak, each_mib * workers, over, over, refused=True, waited=waited)
            report('copy-end', kept=not env.get('FORESAY_COPY'), **ended)      # a queue reads its page again: what this run read is not counted
            discarded(env, 'memory-limit')
            return refuse(f'processes were killed at the memory limit on {", ".join(over)}' if suspects else 'a process was killed at the memory limit and no page that was open can be named for it')
        report('copy-end', kept=False, **ended)
        say(f'a process was killed at the memory limit while {", ".join(suspects)} was open: read again without it')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    r = sub.add_parser('run'); r.add_argument('--workers', type=int, required=True); r.add_argument('--each-mib', type=int, required=True); r.add_argument('words', nargs='+')
    i = sub.add_parser('inside'); i.add_argument('--limit', type=int, required=True); i.add_argument('--status', required=True); i.add_argument('words', nargs='+')
    k = sub.add_parser('kills'); k.add_argument('log')
    a = ap.parse_args(argv)
    if a.command == 'kills': print(kills_in(a.log)); return 0
    if a.command == 'inside': return inside(a.limit, a.status, a.words)
    put_tabs_first()
    return run(a.workers, a.each_mib, a.words, dict(os.environ))


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
