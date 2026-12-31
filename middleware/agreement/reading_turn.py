"""A11-947: a reading waits for its turn BEFORE it asks the board for a lease, so that one that waits holds no cores and no memory. dev_loop.sh's start; the locks themselves are still taken by the run, in one place.

A11-1170: readings start in the order they arrived. Each `start` takes a place in line, a numbered file in `<name>-line/` that it holds a `flock` on, so a killed waiter's place is free and whoever looks removes it. A reading asks for a
lease only where no earlier place is in its way, and keeps its place until its run has a slot (reading_turn.sh removes the file in $DEV_LOOP_PLACE once the run has taken its turn). An earlier reading whose loop home is busy is passed over,
unless it must be alone. unexplained_split.sh takes no place.

READINGS_AT_ONCE readings run at once, each in a slot: `<lock>` is slot 1 and `<name>-2.lock` slot 2. Slot 2 is taken only beside a reading whose slot-1 file holds its PID and its shards: code from before two could run empties that
file, and its browser may be heard by another. The two have no more than SHARDS_AT_ONCE shards together: the second takes what the first leaves. What must be alone (`--alone`: a full pass, which is not narrowed, and an exam) waits
for both slots; an exam holds both (A11-1177), and `production_exam.sh read` of a few pages takes one, as `dev_loop.sh --only` does. Two readings never share a loop or exam home: each holds `<home>/reading.lock` too.
The run takes its slot itself (reading_turn.sh).

A11-1197: where the cluster's queue is named, that queue is the only limit on how much is read at once. A queued reading (`queued_reading`, the one place of the rule) holds its home's lock, and slot 1 SHARED, so that any number read
side by side and writes nothing there. It is neither alone nor lowered. It waits while slot 1 is held exclusively (code from before this, or what must be alone), slot 2 is held or somebody waits to be alone, and it stands in the line.

    python3 reading_turn.py holder <lock>...                                               who holds the locks, in words
    python3 reading_turn.py held <lock>...                                                 exit 0 when any of them is held
    python3 reading_turn.py mine <lock>                                                    exit 0 when the process $DEV_LOOP_TURN_HELD names holds both slots (A11-1057)
    python3 reading_turn.py beside <lock>                                                  prints the shards left for a second reading; exit 1 when none may start beside slot 1's holder
    python3 reading_turn.py promote <pid> <shards>                                         (slot 2's reading) waits for slot 1 on descriptor 9, writes <pid> <shards> there and lets slot 2 (descriptor 8) go
    python3 reading_turn.py queued <script>                                                prints `queued` where <script>'s run is a queued reading (A11-1197)
    python3 reading_turn.py copies                                                         the most copies a reading takes (WORKERS, SHARDS, DEV_LOOP_COPIES)
    python3 reading_turn.py start <lock> --home <dir> --wait <seconds> --min-copies <n> --copy-mib <n> --copy-uses-mib <n> --copy-cores-percent <n> [--pages <n>] [--alone] -- <command>...
                                                                                          waits for a slot and the home to be free, then runs the command under a lease of its own:
                                                                                          the cores of its copies (--copy-cores-percent each, rounded up) and the memory they use together
                                                                                          (--copy-uses-mib each) with room for one to grow to --copy-mib, no more copies than --pages.
                                                                                          More than 8 copies wait to be alone. The command is told in $DEV_LOOP_LOWERED how many copies
                                                                                          were asked for, and why, where that is fewer than wanted

    python3 reading_turn.py wait <who>                                                    waits while a full pass or an exam is being read (A11-1036), as `<who>` on stderr

`start` ends with the command's status; with 2 where a reading runs and it may not wait (`--wait 0`, or its caller holds a lease); with 75 where the wait ran out. It only looks at the locks: the command takes them, and ends
with LOST_TURN where another reading took its turn meanwhile, or with NEEDS_ALONE where it cannot read beside the one that runs. That gives the lease back and the wait goes on, with the time that is left."""
import argparse, contextlib, ctypes, fcntl, json, math, os, shutil, signal, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy_pod      # noqa: E402

LOOK_SECONDS = 5
NOT_YOURS = 2
RAN_OUT = 75
LOST_TURN = 76
NEEDS_ALONE = 77
# the limit, in this one place: how many readings, and how many shards they have together. 6 is what was proved (results/dev-loop/a11-947): a later proof may raise it
READINGS_AT_ONCE = 2      # 1 or 2
SHARDS_AT_ONCE = 6
FEWEST_BESIDE = 2      # one shard would be dev_loop.sh's batch path, whose workers follow the memory
HOME_LOCK = 'reading.lock'
# set for every command started from here, so that dev_loop.sh never starts itself through this again (A11-740 was such a loop). WAITS: this script stays above the command, which ends with LOST_TURN; ONCE: nothing does
STARTED = 'DEV_LOOP_TURN'
WAITS, ONCE = 'waits', 'once'
# A11-1057: the PID of a process that holds both slots and starts readings one after another inside that turn (capacity.py). Its readings neither wait for the slots nor take them
TURN_HELD = 'DEV_LOOP_TURN_HELD'
# A11-1109: "<copies> lowered to ...", for dev_loop.sh's opening line: what lowered the copies before the lease was asked for, which its cores and memory cannot tell
LOWERED = 'DEV_LOOP_LOWERED'
# A11-1170: the file of the run's place in line, which the run removes once it has a slot (reading_turn.sh)
PLACE = 'DEV_LOOP_PLACE'
# A11-1197: the only script whose reading the cluster's queue can hold back alone; an exam keeps its turn
QUEUED_SCRIPT = 'dev_loop.sh'
# set for the run of a queued reading that found it must be alone after all (NEEDS_ALONE): it takes slot 1 as any other reading does
NOT_QUEUED = 'DEV_LOOP_NOT_QUEUED'
# what says that the caller holds a lease already (`atomaut budget run` sets the first two; the third is its older name's)
IN_A_LEASE = ('ATOMAUT_BUDGET_RUN', 'ATOMAUT_BUDGET_JOBS', 'AGENT_ORG_BUDGET_JOBS')
LEASE_NAME = 'foresay-reading'      # one for every ticket: the board learns what a command takes by its name
MOST_COPIES = 8      # what a reading takes by default; SHARDS=<n> takes more, up to the largest size measured
# A11-1057: DEV_LOOP_COPIES=<n> (dev_loop.sh) reads in more than that, to measure it, and so does SHARDS=<n> (A11-1090). The lease for DEV_LOOP_COPIES asks for what the 24 pages of the 2026-12-23 measurement held:
# {copies: MiB}, from the largest peak each of the 8, 12 and 16 largest pages had (9.2, 13.0 and 16.7 GB)
PEAKS_MIB = {8: 9421, 12: 13312, 16: 17101}
HOST_KEEPS_MIB = 8 * 1024      # pass_scope.sh's less_headroom
UNKNOWN = 'a reading whose holder is unknown'
COMMAND_LETTERS = 80
PR_SET_PDEATHSIG = 1
PROC = '/proc'
SHARED_LOCK = os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop-reading.lock')      # slot 1, as dev_loop.sh and production_exam.sh name it


def is_held(lock):
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    with open(lock, 'a') as f:      # appended to, so that nothing a holder wrote is emptied; closed at once, which lets the lock go
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: return True
    return False


def held_exclusively(lock):
    """As `is_held`, but a shared hold, which queued readings have, is none."""
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    with open(lock, 'a') as f:
        try: fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError: return True
    return False


def queued_reading(script):
    """Whether the run of `script` is held back by the cluster's queue alone (A11-1197): its copies are containers that wait in a queue, it is a reading of dev_loop.sh and no measurement of copies, and the shared server
    serves the saved pages. Without that server each reading starts its own on one port, so it waits to be alone."""
    env = os.environ
    if env.get('FORESAY_COPY_IN') != 'pod' or not env.get('FORESAY_COPY_QUEUE'): return False
    if os.path.basename(script) != QUEUED_SCRIPT or env.get('DEV_LOOP_COPIES') or env.get(NOT_QUEUED): return False
    serving = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frozen_pages.sh')
    return subprocess.run(['sh', serving, 'serving'], capture_output=True, check=False).returncode == 0


def read(path):
    with open(path, 'rb') as f: return f.read().decode('utf-8', 'replace')


def second_of(lock): return f'{lock.removesuffix(".lock")}-2.lock'


def wanted_of(lock): return f'{lock.removesuffix(".lock")}-alone.lock'      # held, shared, by what waits to be alone: nothing new joins meanwhile, or it could wait for ever


@contextlib.contextmanager
def every_slot(lock):
    """For what must be alone: yields whether both slots were taken, without waiting, and holds them meanwhile."""
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    with open(lock, 'a', encoding='utf-8') as first, open(second_of(lock), 'a', encoding='utf-8') as second:
        try:
            for f in (first, second): fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: yield False
        else: yield True


def turn_held(lock):
    """Whether the process DEV_LOOP_TURN_HELD names has both slots."""
    pid = os.environ.get(TURN_HELD, '')
    if not pid.isdigit(): return False
    try: return all(holds(int(pid), (status.st_dev, status.st_ino)) for status in map(os.stat, (lock, second_of(lock))))
    except OSError: return False      # no such process, or no lock file


def room_beside(lock):
    """The shards a second reading may take beside slot 1's holder. 0 where none may start: the file does not hold the PID of a process that has the lock, and its shards."""
    if READINGS_AT_ONCE < 2 or (os.path.exists(wanted_of(lock)) and is_held(wanted_of(lock))): return 0
    try:
        status = os.stat(lock)
        pid, shards = map(int, read(lock).split()[:2])
        if not holds(pid, (status.st_dev, status.st_ino)): return 0
    except (OSError, ValueError): return 0
    left = SHARDS_AT_ONCE - shards
    return left if left >= FEWEST_BESIDE else 0


def in_the_way(lock, home, alone=False, queued=False):
    """The held locks that keep a reading in `home` from starting now; none where it may start. `alone`: it may not read beside another. `queued`: only its home and what must be alone keep it (A11-1197)."""
    home_lock = os.path.join(home, HOME_LOCK)
    if queued:
        looks = ((home_lock, is_held), (lock, held_exclusively), (second_of(lock), is_held), (wanted_of(lock), is_held))
        return [path for path, held in looks if held(path)]
    held = [path for path in (home_lock, lock, second_of(lock)) if is_held(path)]
    if turn_held(lock): return [path for path in held if path == home_lock]
    if alone or home_lock in held: return held
    if second_of(lock) not in held and (lock not in held or room_beside(lock)): return []
    return held      # slot 2 alone held: its reading is about to take slot 1 (`promote`), and is waited for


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
    pids = holder_pids(lock)
    return pids[0] if pids else None


def holder_pids(lock):
    """Every process that has the lock and can be seen, the oldest first."""
    status = os.stat(lock)
    found = []
    for pid in filter(str.isdigit, os.listdir(PROC)):
        try:
            if holds(pid, (status.st_dev, status.st_ino)): found.append((started_at(pid), int(pid)))
        except OSError: continue      # it ended, or is another user's
    return [pid for _, pid in sorted(found)]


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


def holders(locks):
    """(their PIDs, the words for them) of the held ones among `locks`, each reading named once."""
    held = [path for path in locks if is_held(path)] or locks[:1]      # none held by now: the first still gets words
    named = {words: pid for pid, words in map(holder, held)}      # by the words: a reading holds its home's lock and a slot, and is one reading
    return tuple(named.values()), ' and '.join(named)


def is_few(words):
    """Whether this command line is a reading of a few pages, which others run beside: `dev_loop.sh --only`, or `production_exam.sh` with the `--few` it gives itself (A11-1177)."""
    names = {os.path.basename(word) for word in words}
    return ('dev_loop.sh' in names and '--only' in words) or ('production_exam.sh' in names and '--few' in words)


def is_alone(words):
    """Whether this command line says it is a full pass, an exam or a measurement of copies."""
    names = {os.path.basename(word) for word in words}
    return 'capacity.py' in names or ('production_exam.sh' in names and not is_few(words)) or ('dev_loop.sh' in names and '--full' in words)


def read_alone():
    """(the PID, the words) of the full pass, exam or measurement of copies that holds slot 1, or None: what replays wait for (A11-1036). Only a holder whose command line says it is one counts, so that whatever a dead reading left with the lock
    holds nothing up. It never takes the lock exclusively, as `is_held` does for a moment: that could cost a reading its turn. Where the slot is held shared, by queued readings (A11-1197), every holder is looked at: the one
    that reads alone elsewhere need not be the oldest."""
    lock = os.path.expanduser(SHARED_LOCK)
    try:
        first = holder_pid(lock)
        if not first: return None
        pids = [first] if held_exclusively(lock) else [first, *holder_pids(lock)]
    except OSError: return None      # no lock file
    for pid in pids:
        try:
            if is_alone(read(f'{PROC}/{pid}/cmdline').split('\0')): return pid, describe(pid)
        except (OSError, ValueError, IndexError): continue      # a holder that ended while it was looked at
    return None


def alone_words():
    """The words for `read_alone`, or None: the `hold` of a pool of replays (elastic_pool.py)."""
    found = read_alone()
    return found[1] if found else None


def wait_while_alone(who):
    """Returns once no full pass or exam is being read. It has no limit: the lock goes with the process that holds it."""
    told = None
    while found := read_alone():
        pid, words = found
        if pid != told:
            print(f'{who}: waiting for a full pass or an exam to end: {words}', file=sys.stderr, flush=True)
            told = pid
        time.sleep(LOOK_SECONDS)
    if told: print(f'{who}: it has ended: going on', file=sys.stderr, flush=True)


speaking = 'dev_loop.sh'      # the script that waits, which `say` names: `start` takes it from its command


def say(text): print(f'{speaking}: {text}', file=sys.stderr, flush=True)


def line_of(lock): return f'{lock.removesuffix(".lock")}-line'


@contextlib.contextmanager
def line_locked(lock):
    """Yields the folder of the places, which nobody else numbers, makes or looks at meanwhile."""
    line = line_of(lock)
    os.makedirs(line, exist_ok=True)
    with open(os.path.join(line, 'lock'), 'a', encoding='utf-8') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield line


def numbers_in(line): return sorted(int(name) for name in os.listdir(line) if name.isdigit())


def next_number(line):
    """From a counter that only grows; one that cannot be read goes on after the highest place there."""
    counter = os.path.join(line, 'counter')
    try: last = int(read(counter))
    except (OSError, ValueError): last = 0
    number = max([last, *numbers_in(line)]) + 1
    with open(counter, 'w', encoding='utf-8') as f: print(number, file=f)
    return number


class Place:
    """This process's place in line: held from when it is made until `leave`, or until the process ends."""

    def __init__(self, lock, home, alone):
        self.lock, self.home = lock, os.path.abspath(home)
        with line_locked(lock) as line:
            self.number = next_number(line)
            self.path = os.path.join(line, str(self.number))
            self._stand(alone)

    def _stand(self, alone):
        self.file = open(self.path, 'w', encoding='utf-8')
        fcntl.flock(self.file, fcntl.LOCK_EX)
        json.dump({'pid': os.getpid(), 'place': self.path, 'home': self.home, 'alone': alone}, self.file)
        self.file.flush()

    def stand_again_alone(self):
        """Back under the old number, for a reading whose run had a slot, and so left the line, and then found that it must be alone."""
        with line_locked(self.lock):
            self.file.close()
            self._stand(True)

    def leave(self):
        with contextlib.suppress(FileNotFoundError): os.remove(self.path)      # the run removes it once it has a slot
        self.file.close()


@contextlib.contextmanager
def place_in_line(lock, home, alone):
    """Yields a new place, left when the block ends; None for a reading inside the turn its caller holds, which stands in no line."""
    place = None if turn_held(lock) else Place(lock, home, alone)
    try: yield place
    finally:
        if place: place.leave()


def in_line(lock, before=math.inf):
    """What the places before number `before` say, the first first. The place of a process that has ended is removed."""
    found = []
    with line_locked(lock) as line:
        for number in numbers_in(line):
            if number >= before: break
            path = os.path.join(line, str(number))
            with contextlib.suppress(FileNotFoundError), open(path, encoding='utf-8') as f:      # its run may remove it at any time
                try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError: found.append(json.load(f))
                else: os.remove(path)
    return found


def home_busy(other):
    """Whether another run than the one of `other`'s own place holds its loop home: the run takes its home before its slot, and is still first in line meanwhile. It takes no lock, as `is_held` does for a moment: that
    could cost the home's reading its turn."""
    try:
        pid = holder_pid(os.path.join(other['home'], HOME_LOCK))
        # its `start`, which takes the lock for a moment to look, or its run, which was started with the place in its environment
        return pid not in (None, other['pid']) and f'{PLACE}={other["place"]}' not in read(f'{PROC}/{pid}/environ').split('\0')
    except OSError: return False      # no lock file: nothing has read there; or the holder has ended


def ahead_of(place):
    """The PID of the first reading in line that `place`'s waits behind, or None."""
    if not place: return None
    return next((other['pid'] for other in in_line(place.lock, place.number) if other['alone'] or not home_busy(other)), None)


def who_came_first(pid):
    try: words = describe(pid)
    except (OSError, ValueError, IndexError): words = UNKNOWN
    return f'behind {words}, which came first'


def look(lock, home, alone, place, queued=False):
    """(the PID ahead in line or None, the held locks in the way). The line first, then the slots: a run takes its slot before it leaves the line."""
    ahead = ahead_of(place)
    return ahead, in_the_way(lock, home, alone, queued)


def wants_alone(lock):
    """Says, until the file returned is closed, that a reading waits to be alone."""
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    f = open(wanted_of(lock), 'a', encoding='utf-8')
    fcntl.flock(f, fcntl.LOCK_SH)
    return f


def wait_for_turn(lock, home, limit, waited, alone, place, queued=False):
    """Looks until a reading may start, and returns the seconds waited so far, `waited` among them. It ends the run where it may not wait, or has waited `limit` seconds."""
    told = None      # who was last named, by PID
    wanting = None      # held only with nobody ahead: it would keep an earlier reading from starting beside the one that runs
    began = time.monotonic() - waited
    try:
        while True:
            ahead, blocking = look(lock, home, alone, place, queued)
            if ahead is None and not blocking: return time.monotonic() - began
            if alone and ahead is None: wanting = wanting or wants_alone(lock)
            elif wanting:
                wanting.close()
                wanting = None
            pids, words = holders(blocking) if blocking else ((ahead,), who_came_first(ahead))
            left = limit - (time.monotonic() - began)
            if not limit:
                say(f'another reading {"is running" if blocking else "is waiting"}: {words}. `--wait <seconds>` waits for its turn')
                sys.exit(NOT_YOURS)
            if left <= 0:
                say(f'waited {limit} s for its turn, {"and another reading still runs: " if blocking else ""}{words}. Nothing was read')
                sys.exit(RAN_OUT)
            if pids != told:
                say(f'waiting for its turn, at most {limit} s: {words}')
                told = pids
            time.sleep(min(LOOK_SECONDS, left))
    finally:
        if wanting: wanting.close()


def copies_asked():
    """The copies DEV_LOOP_COPIES asks for, or 0. dev_loop.sh has checked what it says."""
    return int(os.environ.get('DEV_LOOP_COPIES') or 0)


def measured_size(copies):
    """(the copies, the MiB) of the smallest measured size that holds that many."""
    return next((size, mib) for size, mib in PEAKS_MIB.items() if copies <= size)


def memory_to_ask(copies, copy_mib, uses_mib):
    """The MiB of the lease, by budget.sh's memory_holds: what the copies use together, and room for one of them to grow to its limit. For DEV_LOOP_COPIES, what the pages of the next measured size held, however many
    copies the pages leave."""
    if copies_asked(): return measured_size(copies_asked())[1]
    return copies * uses_mib + copy_mib - uses_mib


def copies_to_read():
    """DEV_LOOP_COPIES where set, else SHARDS (at most the largest size measured), else WORKERS (at most MOST_COPIES), else MOST_COPIES: as dev_loop.sh's choose_shards. SHARDS=1 names the batch path, not a number of
    copies, and leaves it to WORKERS."""
    if copies_asked(): return copies_asked()
    shards = os.environ.get('SHARDS', '')
    if os.environ.get('FORESAY_COPY_IN') == 'pod': return min(copy_pod.COPIES, int(shards) if shards.isdigit() and int(shards) > 0 else copy_pod.COPIES)
    asked, most = (shards, max(PEAKS_MIB)) if shards not in ('', '1') else (os.environ.get('WORKERS', ''), MOST_COPIES)
    return min(most, int(asked)) if asked.isdigit() and int(asked) > 0 else MOST_COPIES


def cores_for(copies, percent):
    """The cores a lease asks for: `percent` hundredths of one to each copy, rounded up (budget.sh's COPY_CORES_PERCENT, whose `copies_on` rounds down)."""
    return (copies * percent + 99) // 100


def held_in_memory(copies, copy_mib, uses_mib):
    """The copies, of `copies`, that the pass will be able to start: its MemoryHigh is what is free less HOST_KEEPS_MIB (pass_scope.sh's memory_rule), counted as budget.sh's memory_holds counts it. A lease
    for more would hold cores that nothing uses."""
    with open(os.environ.get('MEMINFO', f'{PROC}/meminfo'), encoding='utf-8') as f:
        available = next(int(line.split()[1]) for line in f if line.startswith('MemAvailable:'))
    room = available // 1024 - HOST_KEEPS_MIB
    return max(1, min(copies, (room - copy_mib) // uses_mib + 1))


def only_one_counted_from_a_commit(lock):
    """Whether this process now holds, until it and what it becomes have ended, the one place of a queued full pass with `--since`. That option says no batch is read twice, which the turn saw to while full passes ran one
    at a time (A11-1197)."""
    path = f'{lock.removesuffix(".lock")}-since.lock'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT, 0o644)
    try: fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(descriptor)
        return False
    os.set_inheritable(descriptor, True)      # kept by a command that takes this process's place (`hand_over`)
    return True


def end_with_parent():
    """In the child, before it runs: a SIGKILL of this script ends a lease that is still being waited for, and the pass."""
    ctypes.CDLL(None).prctl(PR_SET_PDEATHSIG, signal.SIGTERM)


def inherited():
    """The environment, without what an earlier start said of its own copies and place."""
    return {name: value for name, value in os.environ.items() if name not in (LOWERED, PLACE, NOT_QUEUED)}


def run_child(command, told):
    """The command's status. This script stays its parent, since it may have to wait again: INT, TERM and HUP go on to the command, so that its traps run, and end this one with 128 + the signal."""
    child, received = None, []

    def forward(number, _):
        received.append(number)
        if child: child.send_signal(number)

    forwarded = [signal.SIGINT, signal.SIGTERM]
    if signal.getsignal(signal.SIGHUP) != signal.SIG_IGN: forwarded.append(signal.SIGHUP)      # under nohup, a hangup is not an end
    before = {number: signal.signal(number, forward) for number in forwarded}
    try:
        child = subprocess.Popen(command, preexec_fn=end_with_parent, env={**inherited(), **told, STARTED: WAITS, 'PASS_SCOPE_CALLER': str(os.getpid())})
        if received: child.send_signal(received[0])      # it came while the command was being started
        status = child.wait()
    finally:
        for number, handler in before.items(): signal.signal(number, handler)
    if received: sys.exit(128 + received[0])
    return status if status >= 0 else 128 - status


def hand_over(command, place):
    """The command in this script's place: it is not waited above, and stands in no line."""
    if place: place.leave()
    os.execvpe(command[0], command, {**inherited(), STARTED: ONCE})


def promote(pid, shards):
    """Slot 2's reading takes slot 1 once it is free, so that a later reading finds it there and takes slot 2, and code from before two could run does not."""
    fcntl.flock(9, fcntl.LOCK_EX)
    with open(f'{PROC}/self/fd/9', 'w', encoding='utf-8') as f: print(pid, shards, file=f)
    fcntl.flock(8, fcntl.LOCK_UN)


def start(lock, home, wait, min_copies, copy_mib, uses_mib, copy_cores_percent, pages, command, alone=False):
    global speaking
    speaking = next((os.path.basename(word) for word in command if word.endswith('.sh')), speaking)
    queued = queued_reading(speaking)
    asked_alone, alone = alone, alone and not queued      # a full pass too: the cluster's queue holds its copies back
    if queued and '--since' in command and not only_one_counted_from_a_commit(lock):
        say('another full pass counted from a commit (`--since`) is being read: nothing is read')
        return NOT_YOURS
    if any(os.environ.get(name) for name in IN_A_LEASE):
        with place_in_line(lock, home, alone) as place:
            ahead, blocking = look(lock, home, alone, place, queued)
            if ahead is not None or blocking:
                words = f'is running: {holders(blocking)[1]}' if blocking else f'is waiting: {who_came_first(ahead)}'
                say(f'another reading {words}. This run is inside a lease (`atomaut budget run`), and nothing is waited for while one is held: '
                    f'run {speaking} outside it, with `--wait <seconds>`, and it asks for its own')
                return NOT_YOURS
            hand_over(command, place)
    atomaut = shutil.which('atomaut')
    wanted = copies_to_read()
    copies = min(wanted, pages or wanted)      # no copy without a page
    shards = os.environ.get('SHARDS', '')
    if shards.isdigit() and int(shards) < 2: uses_mib = copy_mib      # the batch path (dev_loop.sh takes 0 for 1): its workers share one limit (budget.sh's shared_holds)
    asked_alone = asked_alone or bool(atomaut and copies > MOST_COPIES)      # its memory was measured alone
    alone = asked_alone and not queued
    with place_in_line(lock, home, alone) as place:
        waited, overruled = 0, {}
        while True:
            waited = wait_for_turn(lock, home, wait, waited, alone, place, queued)
            if not atomaut and not wait: hand_over(command, place)      # CI, another host: no lease, and no second wait to stay for
            lowered = [f'lowered to the {copies} pages to read'] if copies < wanted else []
            asked = min(copies, room_beside(lock)) if not queued and is_held(lock) and not turn_held(lock) else copies      # beside another reading, no more than it leaves
            if asked < copies: lowered.append(f'lowered to the {asked} shards the other reading leaves')
            if atomaut and not copies_asked() and (held := held_in_memory(asked, copy_mib, uses_mib)) < asked:      # DEV_LOOP_COPIES is never lowered
                say(f'the memory free beside what the host keeps holds {held} of {asked} copies: the lease asks for those')
                lowered.append(f'lowered to the {held} copies the memory free beside what the host keeps holds')
                asked = held
            cores, fewest = (cores_for(n, copy_cores_percent) for n in (asked, min(min_copies, asked)))
            lease = [atomaut, 'budget', 'run', f'--name={LEASE_NAME}', f'--jobs={cores}', f'--min-jobs={fewest}', f'--memory={memory_to_ask(asked, copy_mib, uses_mib)}M', '--'] if atomaut else []
            told = {LOWERED: f'{asked} {", ".join(lowered)}'} if lease and lowered else {}
            if place: told[PLACE] = place.path
            told.update(overruled)
            status = run_child([*lease, *command], told)
            if status not in (LOST_TURN, NEEDS_ALONE): return status
            alone = alone or status == NEEDS_ALONE
            # A11-1197: no longer queued, where beside others it would end the same way again, or the shared page server stopped serving: it would be started again for ever
            unqueued = queued and (status == NEEDS_ALONE or not queued_reading(speaking))
            if unqueued:
                queued, alone = False, alone or asked_alone
                if status == NEEDS_ALONE: overruled = {NOT_QUEUED: '1'}
            if place and alone and (unqueued or status == NEEDS_ALONE): place.stand_again_alone()
            say(('this reading cannot run beside the one that does' if status == NEEDS_ALONE else 'another reading took the turn first') + ': the lease is given back')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='verb', required=True)
    for verb in ('holder', 'held'): sub.add_parser(verb).add_argument('locks', nargs='+')
    sub.add_parser('beside').add_argument('lock')
    sub.add_parser('mine').add_argument('lock')
    m = sub.add_parser('promote'); m.add_argument('pid', type=int); m.add_argument('shards', type=int)
    sub.add_parser('copies')
    sub.add_parser('queued').add_argument('script')
    sub.add_parser('wait').add_argument('who')
    s = sub.add_parser('start'); s.add_argument('lock'); s.add_argument('--home', required=True); s.add_argument('--wait', type=int, required=True); s.add_argument('--min-copies', type=int, required=True); s.add_argument('--copy-mib', type=int, required=True); s.add_argument('--copy-uses-mib', type=int, required=True); s.add_argument('--copy-cores-percent', type=int, required=True); s.add_argument('--pages', type=int); s.add_argument('--alone', action='store_true'); s.add_argument('command', nargs='+')
    a = ap.parse_args(argv)
    if a.verb == 'holder':
        print(holders(a.locks)[1])
        return 0
    if a.verb == 'held': return 0 if any(map(is_held, a.locks)) else 1
    if a.verb == 'mine': return 0 if turn_held(a.lock) else 1
    if a.verb == 'beside':
        left = room_beside(a.lock)
        print(left)
        return 0 if left else 1
    if a.verb == 'promote':
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        return promote(a.pid, a.shards)
    if a.verb == 'wait':
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        end_with_parent()      # a kill of the script that waits leaves no wait behind
        return wait_while_alone(a.who)
    if a.verb == 'queued':
        if queued_reading(a.script): print('queued')
        return 0
    if a.verb == 'copies':
        print(copies_to_read())
        return 0
    signal.signal(signal.SIGINT, signal.SIG_DFL)      # an interrupted wait ends as a signal does, without a traceback
    return start(a.lock, a.home, a.wait, a.min_copies, a.copy_mib, a.copy_uses_mib, a.copy_cores_percent, a.pages, a.command, a.alone)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
