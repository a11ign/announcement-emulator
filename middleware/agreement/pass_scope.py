"""A11-874: a pass leaves nothing running, however it ends, and no half result where a finished pass's results go.

    python3 pass_scope.py run [--with <pid>] -- <command>...
    python3 pass_scope.py promote <from> <to> --last <name>... [--replace <name>...]

`run` is started as the only process of a control group of its own (a systemd scope, see pass_scope.sh). It runs the command and ends with its status, or with 128 + the signal it was sent. Whatever the command left is
killed. A watcher in the same group, in a session of its own, waits for `run` to end and then writes the group's `cgroup.kill`, so that a SIGKILL of `run` ends the pass too: detached children leave a process group,
never a control group. On SIGINT, SIGTERM or SIGHUP the rest of the group is sent SIGTERM first, so that the command's own traps run, and SIGKILL after PASS_SCOPE_GRACE seconds (15).

`--with <pid>` is for a command that was put in a group of its own inside a pass (`atomaut budget run` does): it also ends when the pass's supervisor, `<pid>` ($PASS_SCOPE_MAIN), does. Where the command was given no
group of its own, it is in the pass's and is run as it is.

`promote` moves what `<from>` holds into `<to>`. The names after --last are the files that say a pass is whole: they are taken out of `<to>` first and moved in last, so that a move that was stopped part way has none.
The names after --replace are taken out of `<to>` whole, after those and before anything is moved in, whether or not `<from>` holds them. Every other file of `<to>` stays."""
import argparse, fnmatch, os, select, shutil, signal, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: from monitor import events      # A11-1062: what a pass reports, where it does
except ImportError: events = None

GRACE_SECONDS = 15
POLL_SECONDS = 0.05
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


def supervise(command, group, keep, grace):
    """Runs the command and returns the pass's exit status, with nothing but `keep` left in the group."""
    received = []
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if sig == signal.SIGHUP and signal.getsignal(sig) == signal.SIG_IGN: continue      # under nohup, a hangup is not an end
        signal.signal(sig, lambda number, _: received.append(number))
    body = subprocess.Popen(command, close_fds=False)      # the reading's lock is a descriptor the script holds
    deadline = None
    while True:
        if received and deadline is None:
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
    if received: return 128 + received[0]
    return status if status >= 0 else 128 - status


def run(command, with_pid=None):
    group = group_of()
    if with_pid is not None and group_of(with_pid) == group: os.execvp(command[0], command)
    # `atomaut budget run` names the scope it makes for a command itself
    refused = why_not_kill(group, 'run-*.scope' if with_pid is None else '*.scope')
    if refused: sys.exit(f'pass_scope.py: not started: a pass kills all that is in its own group, and {refused}')
    others = members(group) - {os.getpid()}
    if others: sys.exit(f'pass_scope.py: not started: {len(others)} other processes are in {group}, and a pass kills all that is in its own group')
    watcher = start_watcher(group, [os.getpid(), *([with_pid] if with_pid is not None else [])])
    outermost = not os.environ.get(MAIN)      # a scope inside a pass is no pass of its own. Not told by `--with`: a pass started by reading_turn.py ends with it, and is run `--with` it
    os.environ[MAIN] = str(os.getpid())
    if outermost and events: events.emit('pass-start', pid=os.getpid(), born=events.born(os.getpid()), label=label_of(command))
    status = supervise(command, group, {os.getpid(), watcher}, float(os.environ.get('PASS_SCOPE_GRACE', GRACE_SECONDS)))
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
    r = sub.add_parser('run'); r.add_argument('--with', dest='with_pid', type=int); r.add_argument('words', nargs='+')
    p = sub.add_parser('promote'); p.add_argument('source'); p.add_argument('target'); p.add_argument('--last', nargs='+', required=True); p.add_argument('--replace', nargs='+', default=[])
    a = ap.parse_args(argv)
    if a.command == 'run': return run(a.words, a.with_pid)
    # a pass that is stopped while its results are moved in finishes the move: they are whole, and half of them is not
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(sig, signal.SIG_IGN)
    promote(a.source, a.target, a.last, a.replace)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
