"""A11-947: a reading waits for its turn BEFORE it asks the board for a lease, so that one that waits holds no cores and no memory. dev_loop.sh's start; the lock itself is still taken by the run, in one place.

    python3 reading_turn.py holder <lock>                                                  who holds the lock, in words
    python3 reading_turn.py jobs                                                           the most jobs a reading takes (WORKERS, SHARDS)
    python3 reading_turn.py start <lock> --wait <seconds> --min-jobs <n> --copy-mib <n> [--pages <n>] -- <command>...
                                                                                          waits for the lock to be free, then runs the command under a lease of its own:
                                                                                          a job and --copy-mib of memory to each shard, no more shards than --pages

`start` ends with the command's status; with 2 where a reading runs and it may not wait (`--wait 0`, or its caller holds a lease); with 75 where the wait ran out. It only looks at the lock: the command takes it, and ends
with LOST_TURN where another reading took it meanwhile. That gives the lease back and the wait goes on, with the time that is left."""
import argparse, ctypes, fcntl, os, shutil, signal, subprocess, sys, time

LOOK_SECONDS = 5
NOT_YOURS = 2
RAN_OUT = 75
LOST_TURN = 76
# set for every command started from here, so that dev_loop.sh never starts itself through this again (A11-740 was such a loop). WAITS: this script stays above the command, which ends with LOST_TURN; ONCE: nothing does
STARTED = 'DEV_LOOP_TURN'
WAITS, ONCE = 'waits', 'once'
# what says that the caller holds a lease already (`atomaut budget run` sets the first two; the third is its older name's)
IN_A_LEASE = ('ATOMAUT_BUDGET_RUN', 'ATOMAUT_BUDGET_JOBS', 'AGENT_ORG_BUDGET_JOBS')
LEASE_NAME = 'foresay-reading'      # one for every ticket: the board learns what a command takes by its name
MOST_JOBS = 8
UNKNOWN = 'a reading whose holder is unknown'
COMMAND_LETTERS = 80
PR_SET_PDEATHSIG = 1
PROC = '/proc'


def is_held(lock):
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    with open(lock, 'a') as f:      # appended to, so that nothing a holder wrote is emptied; closed at once, which lets the lock go
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: return True
    return False


def read(path):
    with open(path, 'rb') as f: return f.read().decode('utf-8', 'replace')


def holds(pid, wanted):
    """Whether the process has the lock: its descriptor of the file has a `lock:` line, which one that only waits has not."""
    for fd in os.listdir(f'{PROC}/{pid}/fdinfo'):
        try:
            found = os.stat(f'{PROC}/{pid}/fd/{fd}')
            if (found.st_dev, found.st_ino) == wanted and any(line.startswith('lock:') and 'FLOCK' in line for line in read(f'{PROC}/{pid}/fdinfo/{fd}').splitlines()): return True
        except OSError: continue      # closed since it was listed
    return False


def started_at(pid):
    """When the process started, in clock ticks since the host did."""
    return int(read(f'{PROC}/{pid}/stat').rsplit(')', 1)[1].split()[19])


def holder_pid(lock):
    """The oldest process that has the lock (what inherited it is younger), or None where none can be seen."""
    status = os.stat(lock)
    found = []
    for pid in filter(str.isdigit, os.listdir(PROC)):
        try:
            if holds(pid, (status.st_dev, status.st_ino)): found.append((started_at(pid), int(pid)))
        except OSError: continue      # it ended, or is another user's
    return min(found)[1] if found else None


def describe(pid):
    ticket = next((v.partition('=')[2] for v in read(f'{PROC}/{pid}/environ').split('\0') if v.startswith('ATOMAUT_TICKET=')), '')
    words = [os.path.basename(w) if w.startswith('/') else w for w in read(f'{PROC}/{pid}/cmdline').split('\0') if w]
    command = ' '.join(words)
    if len(command) > COMMAND_LETTERS: command = command[:COMMAND_LETTERS - 3] + '...'
    minutes = int((float(read(f'{PROC}/uptime').split()[0]) - started_at(pid) / os.sysconf('SC_CLK_TCK')) // 60)
    whose = f"{ticket}'s reading" if ticket else 'a reading of no ticket'
    return f'{whose} (PID {pid}, {command}, {minutes} min)'


def holder(lock):
    """(the holder's PID or None, the words for it). It never fails: a holder that cannot be read is unknown."""
    try:
        pid = holder_pid(lock)
        return (pid, describe(pid)) if pid else (None, UNKNOWN)
    except (OSError, ValueError, IndexError): return None, UNKNOWN


def say(text): print(f'dev_loop.sh: {text}', file=sys.stderr, flush=True)


def wait_for_turn(lock, limit, waited):
    """Looks until the lock is free, and returns the seconds waited so far, `waited` among them. It ends the run where it may not wait, or has waited `limit` seconds."""
    told = ()      # the holder last named, by PID: not None, which is a holder that cannot be seen and is named once too
    began = time.monotonic() - waited
    while is_held(lock):
        pid, words = holder(lock)
        left = limit - (time.monotonic() - began)
        if not limit:
            say(f'another reading is running: one at a time: {words}. `--wait <seconds>` waits for its turn')
            sys.exit(NOT_YOURS)
        if left <= 0:
            say(f'waited {limit} s for its turn, and another reading still runs: {words}. Nothing was read')
            sys.exit(RAN_OUT)
        if pid != told:
            say(f'waiting for its turn, at most {limit} s: {words}')
            told = pid
        time.sleep(min(LOOK_SECONDS, left))
    return time.monotonic() - began


def jobs_to_ask():
    """8, or fewer where SHARDS, else WORKERS, takes fewer: as dev_loop.sh's choose_shards, where SHARDS overrides. SHARDS=1 names the batch path, not a number of jobs, and leaves it to WORKERS."""
    shards = os.environ.get('SHARDS', '')
    asked = shards if shards not in ('', '1') else os.environ.get('WORKERS', '')
    return min(MOST_JOBS, int(asked)) if asked.isdigit() and int(asked) > 0 else MOST_JOBS


def end_with_parent():
    """In the child, before it runs: a SIGKILL of this script ends a lease that is still being waited for, and the pass."""
    ctypes.CDLL(None).prctl(PR_SET_PDEATHSIG, signal.SIGTERM)


def run_child(command):
    """The command's status. This script stays its parent, since it may have to wait again: INT, TERM and HUP go on to the command, so that its traps run, and end this one with 128 + the signal."""
    child, received = None, []

    def forward(number, _):
        received.append(number)
        if child: child.send_signal(number)

    forwarded = [signal.SIGINT, signal.SIGTERM]
    if signal.getsignal(signal.SIGHUP) != signal.SIG_IGN: forwarded.append(signal.SIGHUP)      # under nohup, a hangup is not an end
    before = {number: signal.signal(number, forward) for number in forwarded}
    try:
        child = subprocess.Popen(command, preexec_fn=end_with_parent, env={**os.environ, STARTED: WAITS, 'PASS_SCOPE_CALLER': str(os.getpid())})
        if received: child.send_signal(received[0])      # it came while the command was being started
        status = child.wait()
    finally:
        for number, handler in before.items(): signal.signal(number, handler)
    if received: sys.exit(128 + received[0])
    return status if status >= 0 else 128 - status


def hand_over(command):
    """The command in this script's place: it is not waited above."""
    os.execvpe(command[0], command, {**os.environ, STARTED: ONCE})


def start(lock, wait, min_jobs, copy_mib, pages, command):
    if any(os.environ.get(name) for name in IN_A_LEASE):
        if is_held(lock):
            say(f'another reading is running: {holder(lock)[1]}. This run is inside a lease (`atomaut budget run`), and nothing is waited for while one is held: '
                'run dev_loop.sh outside it, with `--wait <seconds>`, and it asks for its own')
            return NOT_YOURS
        hand_over(command)
    atomaut = shutil.which('atomaut')
    jobs = min(jobs_to_ask(), pages or MOST_JOBS)      # one job to a shard, and no shard without a page
    waited = 0
    while True:
        waited = wait_for_turn(lock, wait, waited)
        if not atomaut and not wait: hand_over(command)      # CI, another host: no lease, and no second wait to stay for
        lease = [atomaut, 'budget', 'run', f'--name={LEASE_NAME}', f'--jobs={jobs}', f'--min-jobs={min(min_jobs, jobs)}', f'--memory={jobs * copy_mib}M', '--'] if atomaut else []
        status = run_child([*lease, *command])
        if status != LOST_TURN: return status
        say('another reading took the turn first: the lease is given back')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='verb', required=True)
    h = sub.add_parser('holder'); h.add_argument('lock')
    sub.add_parser('jobs')
    s = sub.add_parser('start'); s.add_argument('lock'); s.add_argument('--wait', type=int, required=True); s.add_argument('--min-jobs', type=int, required=True); s.add_argument('--copy-mib', type=int, required=True); s.add_argument('--pages', type=int); s.add_argument('command', nargs='+')
    a = ap.parse_args(argv)
    if a.verb == 'holder':
        print(holder(a.lock)[1])
        return 0
    if a.verb == 'jobs':
        print(jobs_to_ask())
        return 0
    signal.signal(signal.SIGINT, signal.SIG_DFL)      # an interrupted wait ends as a signal does, without a traceback
    return start(a.lock, a.wait, a.min_jobs, a.copy_mib, a.pages, a.command)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
