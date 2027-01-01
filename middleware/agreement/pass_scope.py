"""A11-874: a pass leaves nothing running, however it ends, and no half result where a finished pass's results go.

    python3 pass_scope.py run [--with <pid>] [--lease <group>] -- <command>...
    python3 pass_scope.py lease-slice <pid>
    python3 pass_scope.py hold <pid> <group>
    python3 pass_scope.py promote <from> <to> --last <name>... [--replace <name>...]

`run` is started as the only process of a control group of its own (a systemd scope, see pass_scope.sh). It runs the command and ends with its status, or with 128 + the signal it was sent. Whatever the command left is
killed. A watcher in the same group, in a session of its own, waits for `run` to end and then writes the group's `cgroup.kill`, so that a SIGKILL of `run` ends the pass too: detached children leave a process group,
never a control group. On SIGINT, SIGTERM or SIGHUP the rest of the group is sent SIGTERM first, so that the command's own traps run, and SIGKILL after PASS_SCOPE_GRACE seconds (15).

`--with <pid>` is for a command that was put in a group of its own inside a pass (`atomaut budget run` does): it also ends when the pass's supervisor, `<pid>` ($PASS_SCOPE_MAIN), does. Where the command was given no
group of its own, it is in the pass's and is run as it is.

A11-1239: a pass started inside a lease of `atomaut budget run` runs in a slice of its own, below its caller's, that carries the lease's limit: the pass and the copies beside it are held to it together.
`lease-slice` makes that slice for the shell `<pid>` and prints the caller's group and the words `systemd-run` takes, or nothing where there is no lease. `run --lease <group>` ends the pass whole, with 137,
where the slice reaches its limit, and raises that limit when the caller's is raised. `hold` stays in the caller's group `<group>` until `<pid>` ends: an empty scope is removed, and its limit with it. It also says
that the cap was reached, as it is outside the slice: the kernel may have ended the supervisor, which then says nothing.

`promote` moves what `<from>` holds into `<to>`. The names after --last are the files that say a pass is whole: they are taken out of `<to>` first and moved in last, so that a move that was stopped part way has none.
The names after --replace are taken out of `<to>` whole, after those and before anything is moved in, whether or not `<from>` holds them. Every other file of `<to>` stays."""
import argparse, fnmatch, os, select, shutil, signal, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: from monitor import events      # A11-1062: what a pass reports, where it does
except ImportError: events = None

GRACE_SECONDS = 15
POLL_SECONDS = 0.05
LEASE_POLL_SECONDS = 5
AT_CAP_STATUS = 137
SLICE_MARK = 'foresay'
MAIN = 'PASS_SCOPE_MAIN'
CGROUPS = '/sys/fs/cgroup'      # the roots that are read, so that the check is tested over made-up groups
PROC = '/proc'


def group_of(pid='self'):
    """The folder of the control group of a process."""
    with open(f'{PROC}/{pid}/cgroup', encoding='utf-8') as f:
        for line in f:
            if line.startswith('0::'): return CGROUPS + line[3:].strip()
    sys.exit('pass_scope.py: this host has no unified control group hierarchy')


def members(group):
    with open(os.path.join(group, 'cgroup.procs'), encoding='utf-8') as f: return {int(line) for line in f}


def parent_of(pid):
    with open(f'{PROC}/{pid}/status', encoding='utf-8') as f: return next(int(line.split()[1]) for line in f if line.startswith('PPid:'))


def parents(pid):
    """Every process above `pid`."""
    found = []
    while (pid := parent_of(pid)) > 0: found.append(pid)
    return found


def why_not_kill(group, kind='run-*.scope'):
    """Why the group may not be killed, or None: `cgroup.kill` takes every group below it too, and none of them may hold a process above the caller's. A group of another kind is no pass's to kill."""
    group = os.path.normpath(group)
    if not fnmatch.fnmatchcase(os.path.basename(group), kind): return f'{group} is not a {kind}'
    above = set(parents(os.getpid()))
    for process in sorted(above):
        theirs = os.path.normpath(group_of(process))
        if theirs == group or theirs.startswith(group + os.sep): return f'{group} holds process {process}, which this one runs under'
    return None


def signal_all(pids, sig):
    for pid in pids:
        try: os.kill(pid, sig)
        except ProcessLookupError: pass      # it ended since the list was read


def close_all_but(keep):
    """Closes every descriptor above the three standard ones but those of `keep`."""
    low = 3
    for held in sorted(keep):
        os.closerange(low, held)
        low = held + 1
    os.closerange(low, os.sysconf('SC_OPEN_MAX'))


def watch(group, ends):
    """The watcher: it outlives everything but the end of a process of `ends`, and takes the whole group with it then. It keeps none of the pass's descriptors but its output: the reading lock is one, and the
    watcher goes on for a moment after the pass has ended, when the next reading must find its turn free (A11-1070)."""
    close_all_but(ends)
    os.setsid()
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(sig, signal.SIG_IGN)
    try:
        select.select(ends, [], [])      # a pidfd is readable once its process has ended
        with open(os.path.join(group, 'cgroup.kill'), 'w', encoding='utf-8') as f: f.write('1')
    finally:
        os._exit(1)


def start_watcher(group, pids):
    ends = [os.pidfd_open(pid) for pid in pids]      # before the fork, so that an end between the two is not missed
    watcher = os.fork()
    if watcher == 0: watch(group, ends)
    for end in ends: os.close(end)
    return watcher


# ---- the slice of a pass inside a lease (A11-1239)

def read(path):
    with open(path, encoding='utf-8') as f: return f.read().strip()


def systemctl(*words):
    # a pass's own processes have no session bus (dev_loop.sh): systemctl then finds the user manager by $XDG_RUNTIME_DIR
    env = {k: v for k, v in os.environ.items() if k != 'DBUS_SESSION_BUS_ADDRESS' or v != 'disabled:'}
    env.setdefault('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}')
    done = subprocess.run(['systemctl', '--user', *words], capture_output=True, text=True, env=env, check=False)
    if done.returncode: raise OSError(f'systemctl --user {" ".join(words)}: {done.stderr.strip() or done.returncode}')
    return done.stdout.strip()


def unit_of(group, *suffixes):
    """The name of the nearest unit of one of `suffixes` that holds `group`, within the user manager; None where there is none."""
    for name in reversed(group.split(os.sep)):
        if name.startswith('user@'): return None
        if name.endswith(suffixes): return name
    return None


def slice_holding(group):
    """(the folder of the slice `group` is in, what the slices of passes below it are named with before the pid): systemd puts `a-b.slice` below `a.slice`, and a top one in the user manager itself."""
    folder = os.path.dirname(group)
    while folder != os.path.dirname(folder) and not (folder.endswith('.slice') or os.path.basename(folder).startswith('user@')): folder = os.path.dirname(folder)
    name = os.path.basename(folder)
    return folder, f'{name.removesuffix(".slice")}-{SLICE_MARK}' if name.endswith('.slice') else SLICE_MARK


def remove_dead_slices(folder, prefix):
    """Stops the slices of passes that are over: those in `folder` named `<prefix><pid>.slice` whose pid no longer lives and which hold nothing."""
    for name in os.listdir(folder):
        pid = name.removeprefix(prefix).removesuffix('.slice')
        if name != f'{prefix}{pid}.slice' or not pid.isdigit() or os.path.exists(f'{PROC}/{pid}'): continue
        try:
            if 'populated 0' not in read(os.path.join(folder, name, 'cgroup.events')): continue
            systemctl('stop', name); systemctl('revert', name)
        except OSError as error:      # another pass's start removed it, or the manager refused: this pass is not held up by what is left
            print(f'pass_scope.py: the slice of an ended pass is left: {error}', file=sys.stderr)


def lease_slice(pid, env):
    """Makes the slice of the pass `pid`, held to the caller's limit, and returns (the caller's group, the words of `systemd-run`); None where the caller holds no lease with a limit."""
    if not env.get('ATOMAUT_BUDGET_MEMORY'): return None
    caller = group_of()
    try: held = read(os.path.join(caller, 'memory.max'))
    except FileNotFoundError: return None      # a group with no memory controller has no limit
    if not held.isdigit(): return None
    swap = read(os.path.join(caller, 'memory.swap.max'))
    folder, prefix = slice_holding(caller)
    remove_dead_slices(folder, prefix)
    name = f'{prefix}{pid}.slice'
    # each copy has a share of the processor among the host's scopes: in one slice they would have one share together
    weight = min(100 * int(env.get('ATOMAUT_BUDGET_JOBS') or 1), 10000)
    systemctl('set-property', '--runtime', name, f'MemoryMax={held}', f'MemorySwapMax={"infinity" if swap == "max" else swap}', f'CPUWeight={weight}')
    scope = unit_of(caller, '.scope', '.service')
    ends_with = systemctl('show', '-p', 'PartOf', '--value', scope).split() if scope else []
    return caller, [f'--slice={name}', *(word for unit in ends_with for word in ('-p', f'PartOf={unit}'))]


def ooms(folder):
    """The times the slice `folder` reached its own limit, 0 where it is not there. A copy that reaches only its own is not counted here."""
    try: counts = read(os.path.join(folder, 'memory.events.local'))
    except FileNotFoundError: return 0
    return next(int(line.split()[1]) for line in counts.splitlines() if line.startswith('oom '))


def hold(pid, caller):
    """Stays in this process's group until the pass `pid` ends, holding none of the caller's descriptors (the reading lock is one), and says so where the pass's slice reached its limit meanwhile."""
    folder, prefix = slice_holding(caller)
    inside = os.path.join(folder, f'{prefix}{pid}.slice')
    before = ooms(inside)
    try: end = os.pidfd_open(pid)
    except ProcessLookupError: pass      # it has ended already
    else:
        close_all_but([end])
        select.select([end], [], [])
    if ooms(inside) > before:
        cap = int(read(os.path.join(inside, 'memory.max'))) / 1024 ** 3
        print(f'pass_scope.py: the pass reached the memory cap of its lease, {cap:.1f} GB ({os.path.basename(inside)}): it is ended, and not scored', file=sys.stderr, flush=True)
    return 0


class Lease:
    """The limit of the slice this pass runs in, and the caller's group it follows."""
    def __init__(self, caller, group):
        self.caller, self.slice = caller, os.path.dirname(group)
        limit = read(os.path.join(self.slice, 'memory.max'))
        if not limit.isdigit(): sys.exit(f'pass_scope.py: not started: the pass is inside a lease, and its slice {self.slice} has no limit')
        self.ooms_before, self.look_again = ooms(self.slice), 0

    def reached(self): return ooms(self.slice) > self.ooms_before

    def follow(self):
        """Raises the slice's limit to the caller's where that was raised (`budget share` of an elastic lease), and never lowers it."""
        if time.monotonic() < self.look_again: return
        self.look_again = time.monotonic() + LEASE_POLL_SECONDS
        try: theirs = read(os.path.join(self.caller, 'memory.max'))
        except OSError: return      # the caller's group is gone
        if not theirs.isdigit() or int(theirs) <= int(read(os.path.join(self.slice, 'memory.max'))): return
        try: systemctl('set-property', '--runtime', os.path.basename(self.slice), f'MemoryMax={theirs}')
        except OSError as error: print(f'pass_scope.py: the limit of the pass was not raised: {error}', file=sys.stderr)


def supervise(command, group, keep, grace, lease=None):
    """Runs the command and returns the pass's exit status, with nothing but `keep` left in the group. A pass whose `lease` is reached is ended as by a signal."""
    received = []
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if sig == signal.SIGHUP and signal.getsignal(sig) == signal.SIG_IGN: continue      # under nohup, a hangup is not an end
        signal.signal(sig, lambda number, _: received.append(number))
    body = subprocess.Popen(command, close_fds=False)      # the reading's lock is a descriptor the script holds
    deadline = None
    at_cap = False
    while True:
        if lease:
            lease.follow()
            at_cap = at_cap or lease.reached()
        if (received or at_cap) and deadline is None:
            deadline = time.monotonic() + grace
            signal_all(members(group) - keep, signal.SIGTERM)
        # after a signal the traps of the command's subshells may still be running when the command itself has ended
        if body.poll() is not None and (deadline is None or not members(group) - keep): break
        if deadline is not None and time.monotonic() >= deadline: break
        time.sleep(POLL_SECONDS)
    while left := members(group) - keep:
        signal_all(left, signal.SIGKILL)
        body.poll()
        time.sleep(POLL_SECONDS)
    status = body.wait()
    if at_cap or (lease and lease.reached()): return AT_CAP_STATUS      # the command can end of the kill itself before it is looked for; `hold` says why
    if received: return 128 + received[0]
    return status if status >= 0 else 128 - status


def run(command, with_pid=None, lease_of=None):
    group = group_of()
    if with_pid is not None and group_of(with_pid) == group: os.execvp(command[0], command)
    # `atomaut budget run` names the scope it makes for a command itself
    refused = why_not_kill(group, 'run-*.scope' if with_pid is None else '*.scope')
    if refused: sys.exit(f'pass_scope.py: not started: a pass kills all that is in its own group, and {refused}')
    others = members(group) - {os.getpid()}
    if others: sys.exit(f'pass_scope.py: not started: {len(others)} other processes are in {group}, and a pass kills all that is in its own group')
    lease = Lease(lease_of, group) if lease_of else None
    watcher = start_watcher(group, [os.getpid(), *([with_pid] if with_pid is not None else [])])
    outermost = not os.environ.get(MAIN)      # a scope inside a pass is no pass of its own. Not told by `--with`: a pass started by reading_turn.py ends with it, and is run `--with` it
    os.environ[MAIN] = str(os.getpid())
    if outermost and events: events.emit('pass-start', pid=os.getpid(), born=events.born(os.getpid()), label=label_of(command))
    status = supervise(command, group, {os.getpid(), watcher}, float(os.environ.get('PASS_SCOPE_GRACE', GRACE_SECONDS)), lease)
    if outermost and events: events.emit('pass-end', status=status)
    return status


def label_of(command):
    """What a pass's lines name it by: the out dir's name of a development pass, else None."""
    return next((os.path.basename(os.path.normpath(value)) for word, value in zip(command, command[1:]) if word == '--in-scope'), None)


# ---- the results of a finished pass

def remove(path):
    if os.path.isdir(path) and not os.path.islink(path): shutil.rmtree(path)
    elif os.path.lexists(path): os.remove(path)


def move_into(source, target):
    """`source` to `target`, a folder that is there being added to and not replaced."""
    if os.path.isdir(source) and not os.path.islink(source) and os.path.isdir(target) and not os.path.islink(target):
        for name in os.listdir(source): move_into(os.path.join(source, name), os.path.join(target, name))
        os.rmdir(source)
        return
    # a move between filesystems is a copy: it is made under another name, so that a copy that was stopped is never taken for the file
    moving = target + '.moving'
    remove(moving)
    shutil.move(source, moving)
    remove(target)
    os.rename(moving, target)


def promote(source, target, last, replace=()):
    os.makedirs(target, exist_ok=True)
    for name in [*last, *replace]: remove(os.path.join(target, name))
    held = os.listdir(source)
    for name in [n for n in held if n not in last] + [n for n in last if n in held]:
        move_into(os.path.join(source, name), os.path.join(target, name))
    os.rmdir(source)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    r = sub.add_parser('run'); r.add_argument('--with', dest='with_pid', type=int); r.add_argument('--lease'); r.add_argument('words', nargs='+')
    for name in ('lease-slice', 'hold'): sub.add_parser(name).add_argument('pid', type=int)
    sub.choices['hold'].add_argument('group')
    p = sub.add_parser('promote'); p.add_argument('source'); p.add_argument('target'); p.add_argument('--last', nargs='+', required=True); p.add_argument('--replace', nargs='+', default=[])
    a = ap.parse_args(argv)
    if a.command == 'run': return run(a.words, a.with_pid, a.lease)
    if a.command == 'hold': return hold(a.pid, a.group)
    if a.command == 'lease-slice':
        try: made = lease_slice(a.pid, os.environ)
        except OSError as error: sys.exit(f'pass_scope.py: not started: a pass inside a lease is held to its limit, and that could not be set: {error}')
        if made: print(made[0], *made[1])
        return 0
    # a pass that is stopped while its results are moved in finishes the move: they are whole, and half of them is not
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(sig, signal.SIG_IGN)
    promote(a.source, a.target, a.last, a.replace)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
