"""A11-1057: the same pages read by 8, 12 and 16 copies on a quiet host, and what each size gives.

    python3 capacity.py run <out dir> --only <ports> --before <out dir of a pass> --until <YYYY-MM-DDTHH:MM:SSZ>     reads, and writes <out dir>/table.md after each reading
    python3 capacity.py table <out dir>                                                                             writes table.md again from what `run` kept

Each reading is `dev_loop.sh --record --no-build` with DEV_LOOP_COPIES, in one Chromium build (160), in the loop home DEV_LOOP_HOME names, whose projects a build made before. The host is sampled every
SAMPLE_SECONDS while it runs, and the figures of a row are of the pages' reading alone (times.json), not of the wait for a turn or of the scoring. Once its copies are started, a reading during which less than FLOOR_GIB of
memory is available for FLOOR_SECONDS is ended.

A first round reads 8, 12 and 16 copies once each, and a second, begun only when the first is whole, reads them in turned-back order (A11-1069). Inside a round the first size still missing is taken whose memory the board
can give now. Readings are made until each size has two that count, or until --until: nothing is started after it, and a reading still running then is ended. There is no count of attempts.
A reading counts where the others used at most QUIET_CORES cores during it (1.5, or what --quiet-cores says, which runs.json keeps) and its pages were all read, or it was ended for lack of memory, which is that size's answer. After FAILURES readings of a size that failed for another
reason on a quiet host, it is given up: that is a fault and not a busy host.
No reading is started while the unit --spoiled-by names is running, and one during which it runs is ended and not counted: the host's daily trim keeps the drive busy and is in none of the processor's figures.
Sizes are compared only where the others used much the same beside each: once both rounds are whole, a size is read again for as long as no counted reading of each size is within COMPARABLE_CORES of the others' (odd_one_out).

The host is quiet when what is not the measurement's uses at most QUIET_CORES cores on average. That is waited for over BEFORE_SECONDS with nothing held, the board is asked whether it can give the size's memory, and then one
turn is taken for one reading: both slots as a full pass takes them, only where nobody stands in line (A11-1170) and they are free at that moment, so that nobody waits behind a wait of this script. After a reading that does not count, nothing is held for PAUSE_SECONDS.
A reading whose copies are not started within START_SECONDS is ended too, so that no slot is held by one that waits, and it is not counted.

The measurement's own processor time is read from the control groups its processes are in (OwnTime): a group's total includes what has ended or lost its parent. A run that was stopped goes on from runs.json.

table.md holds counts alone: the pages' words stay in the readings (ADR 0047). runs.json beside it holds what each reading gave."""
import argparse, calendar, contextlib, itertools, json, math, os, signal, statistics, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pass_scope      # noqa: E402
import reading_diff      # noqa: E402
import reading_turn      # noqa: E402

BUILD = '160.0.8195.19'
BUILD_SPEC = f'{BUILD}=1.66.0'
STARTED_LINE = ' reading in '      # dev_loop.sh's opening line of a build's reading: the copies are started after it
SIZES = (8, 12, 16)
SAMPLE_SECONDS = 5
GROUP_SECONDS = 1      # a copy's group is gone when the copy ends
FLOOR_GIB = 4
FLOOR_SECONDS = 15
START_SECONDS = 5 * 60      # from taking the turn to starting the copies: a reading that waits for its lease or a server holds both slots
PAUSE_SECONDS = 5 * 60
BOARD_SECONDS = 60
HOST_GIB = 12      # dev_loop.sh starts no reading with less available: 8 GB it leaves to the host and at least 4 (pass_scope.sh's memory_rule)
LEAST_JOBS = 3      # the fewest cores dev_loop.sh takes a lease of for --only: 2 copies (budget.sh's COPY_CORES_PERCENT)
BEFORE_SECONDS = 30
FAILURES = 3
QUIET_CORES = 1.5
SPOILED_BY = None      # --spoiled-by: a system unit beside which nothing is measured
COMPARABLE_CORES = 1      # two readings are compared where what the others used beside them differs by less
KIB_PER_GIB = 1024 * 1024
BUSY_FIELDS = (0, 1, 2, 5, 6, 7)      # of /proc/stat's cpu line: user, nice, system, irq, softirq, steal (not idle or iowait)


def read(path):
    with open(path, encoding='utf-8') as f: return f.read()


def load(path): return json.loads(read(path))


# ---- the host

def busy_seconds(proc):
    ticks = read(os.path.join(proc, 'stat')).split('\n', 1)[0].split()[1:]
    return sum(int(ticks[i]) for i in BUSY_FIELDS if i < len(ticks)) / os.sysconf('SC_CLK_TCK')


def available_kib(proc):
    return next(int(line.split()[1]) for line in read(os.path.join(proc, 'meminfo')).splitlines() if line.startswith('MemAvailable:'))


def waited_seconds(proc, resource):
    """The `some` total of /proc/pressure/<resource>: the time at least one task waited for it."""
    some = next(line for line in read(os.path.join(proc, 'pressure', resource)).splitlines() if line.startswith('some '))
    return int(some.rsplit('total=', 1)[1]) / 1e6


def stalled_seconds(proc):
    """The `full` total of /proc/pressure/io: the time every task that could run waited for the drive."""
    return int(next(line for line in read(os.path.join(proc, 'pressure', 'io')).splitlines() if line.startswith('full ')).rsplit('total=', 1)[1]) / 1e6


def disk_counts(proc, device):
    """The writes, the milliseconds they took, the MiB written and the milliseconds the drive was busy, of the block device (major, minor); {} where /proc/diskstats has no such line."""
    for fields in map(str.split, read(os.path.join(proc, 'diskstats')).splitlines()):
        if (int(fields[0]), int(fields[1])) == device: return {'writes': int(fields[7]), 'writeMs': int(fields[10]), 'writtenMib': int(fields[9]) / 2048, 'diskMs': int(fields[12])}
    return {}


def tree_of(proc):
    """{pid: (parent, its own processor seconds, when it started)} of the processes there now."""
    found = {}
    for pid in filter(str.isdigit, os.listdir(proc)):
        try:
            stat = read(os.path.join(proc, pid, 'stat')).rsplit(')', 1)[1].split()
        except OSError: continue      # it ended
        found[int(pid)] = (int(stat[1]), sum(map(int, stat[11:13])) / os.sysconf('SC_CLK_TCK'), int(stat[19]))
    return found


def group_in(proc, pid):
    """The control group of a process, as its path under the groups' root, or None where it cannot be read."""
    try: lines = read(os.path.join(proc, str(pid), 'cgroup')).splitlines()
    except OSError: return None
    return next((line[3:] for line in lines if line.startswith('0::')), None)


def group_seconds(cgroups, group):
    try: lines = read(os.path.join(cgroups, group.lstrip('/'), 'cpu.stat')).splitlines()
    except OSError: return None      # the group has gone
    return next((int(line.split()[1]) / 1e6 for line in lines if line.startswith('usage_usec ')), None)


class OwnTime:
    """The processor seconds this measurement used. Its groups are those of the processes in the tree under `own`, other than the one `own` is in: each is remembered once seen, with the last total read
    from it, which holds what processes that have ended or lost their parent used. A process in `own`'s group is counted by its own time alone: its ended children ran in the counted groups."""

    def __init__(self):
        self.groups, self.processes = {}, {}

    def seconds(self, proc, own, cgroups=pass_scope.CGROUPS):
        tree = tree_of(proc)
        def under(pid):
            while pid in tree and pid != own: pid = tree[pid][0]
            return pid == own
        started_in = group_in(proc, own)
        for pid, (_, seconds, started) in tree.items():
            if not under(pid): continue
            group = group_in(proc, pid)
            if group == started_in: self.processes[pid, started] = seconds
            elif group is not None: self.groups.setdefault(group, 0)
        for group, last in self.groups.items():
            now = group_seconds(cgroups, group)
            self.groups[group] = last if now is None else now
        outer = [seconds for group, seconds in self.groups.items() if not any(group.startswith(f'{other}/') for other in self.groups)]      # a group's total holds those of the groups under it
        return sum(outer) + sum(self.processes.values())


OWN = OwnTime()


def device_of(path):
    number = os.stat(path).st_dev
    return os.major(number), os.minor(number)


def sample(proc='/proc', device=None):
    return {'at': time.time(), 'busy': busy_seconds(proc), 'availableKib': available_kib(proc), 'cpuWait': waited_seconds(proc, 'cpu'), 'ioWait': waited_seconds(proc, 'io'), 'ioFull': stalled_seconds(proc),
            'load': float(read(os.path.join(proc, 'loadavg')).split()[0]), 'own': OWN.seconds(proc, os.getpid()), **disk_counts(proc, device or device_of(HERE))}


def others_cores(first, last):
    """The cores what is not the measurement's used on average between two samples."""
    return max(0, (last['busy'] - first['busy']) - (last['own'] - first['own'])) / (last['at'] - first['at'])


def short_of_memory(samples):
    """Whether the available memory has been under the floor for FLOOR_SECONDS, up to the last sample."""
    since = None
    for one in samples:
        if one['availableKib'] >= FLOOR_GIB * KIB_PER_GIB: since = None
        elif since is None: since = one['at']
    return since is not None and samples[-1]['at'] - since >= FLOOR_SECONDS


def percentile(values, percent):
    """The nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(percent / 100 * len(ordered)) - 1)]


def host_figures(samples, started, finished):
    """What the host did from `started` to `finished`. The fall in available memory is from the last sample before them, so that what another reading held while this one waited is not in it."""
    window = [one for one in samples if started <= one['at'] <= finished]
    if len(window) < 2: return {}
    first, last = window[0], window[-1]
    before = next((one for one in reversed(samples) if one['at'] < started), first)
    seconds = last['at'] - first['at']
    cores = [(b['busy'] - a['busy']) / (b['at'] - a['at']) for a, b in zip(window, window[1:])]
    return {'cores': (last['busy'] - first['busy']) / seconds, 'cores95': percentile(cores, 95), 'fallGib': (before['availableKib'] - min(one['availableKib'] for one in window)) / KIB_PER_GIB,
            'cpuWait': (last['cpuWait'] - first['cpuWait']) / seconds, 'ioWait': (last['ioWait'] - first['ioWait']) / seconds, 'own': (last['own'] - first['own']) / seconds, **drive_figures(window), 'others': others_cores(first, last)}


def drive_figures(window):
    """The load, the drive's stall and its writes over the samples of `window`; no write times where the drive's counts are not there."""
    first, last = window[0], window[-1]
    seconds = last['at'] - first['at']
    figures = {'load': sum(one['load'] for one in window) / len(window), 'ioFull': (last['ioFull'] - first['ioFull']) / seconds} if 'load' in first else {}
    if 'writes' not in first: return figures
    times = [(b['writeMs'] - a['writeMs']) / (b['writes'] - a['writes']) for a, b in zip(window, window[1:]) if b['writes'] > a['writes']]
    if times: figures.update(writeMs=(last['writeMs'] - first['writeMs']) / (last['writes'] - first['writes']), writeMs95=percentile(times, 95))
    return {**figures, 'writeMibS': (last['writtenMib'] - first['writtenMib']) / seconds, 'diskBusy': (last['diskMs'] - first['diskMs']) / 1000 / seconds}


def host_before():
    """The host in the BEFORE_SECONDS before a reading: (its figures, the last sample of them)."""
    samples = [sample()]
    while samples[-1]['at'] - samples[0]['at'] < BEFORE_SECONDS:
        time.sleep(SAMPLE_SECONDS)
        samples.append(sample())
    return host_figures(samples, samples[0]['at'], samples[-1]['at']), samples[-1]


def quiet(figures): return figures.get('others', 0) <= QUIET_CORES


def quiet_host(deadline):
    """The figures of the host once it was quiet for BEFORE_SECONDS, or None where the time is over first."""
    while time.time() < deadline:
        figures, _ = host_before()
        if quiet(figures): return figures if time.time() < deadline else None
        print(f'capacity.py: waiting for a quiet host: others use {figures["others"]:.1f} cores', flush=True)
    return None


def spoiling():
    """Whether the unit SPOILED_BY names is running now."""
    if not SPOILED_BY: return False
    told = subprocess.run(['systemctl', 'show', SPOILED_BY, '--property=ActiveState', '--value'], capture_output=True, text=True, check=True, timeout=60)
    return told.stdout.strip() not in ('inactive', 'failed')


# ---- one reading

def seconds_of(stamp): return calendar.timegm(time.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ'))


def copy_figures(log, at_once=None):
    """(the sum of the copies' group peaks in GiB, the pages over their limit) from the lines copy_limit.py wrote; (None, None) where no copy wrote one. A queue's copy writes a line for each page's run (A11-1150):
    it counts once, with its largest, and no more copies than ran `at_once`, so that a loop that took over from a dead one adds none. A line of no queue is a copy of its own."""
    if not os.path.exists(log): return None, None
    runs = [json.loads(line) for line in read(log).splitlines()]
    of, alone = {}, 0
    for run in runs:
        peak = run['peakMb'] or 0
        if run.get('copy'): of[run['copy']] = max(of.get(run['copy'], 0), peak)
        else: alone += peak
    return (sum(sorted(of.values(), reverse=True)[:at_once]) + alone) / 1024, sorted({address for run in runs for address in run['overLimit']})


def readings_of(name):
    """The readings folder of the pass `name` in the loop home, which dev_loop.sh gives that name once every page was read, before it scores them."""
    home = os.environ.get('DEV_LOOP_HOME') or os.path.expanduser(os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop'))
    return os.path.join(home, 'readings', f'pass-{name}')


def kept(out, name, samples):
    """What one reading gave. Where its pages were not all read there is no speed, and no count of peaks or of pages over the limit: a copy writes those as it ends, so they would be of some copies only."""
    readings = readings_of(name)
    whole = {'ownSeconds': samples[-1]['own'] - samples[0]['own']}      # of everything the reading ran, to set beside the journal's `Consumed` lines of its scopes
    times = os.path.join(readings, BUILD, 'times.json')
    if not os.path.exists(times):
        return {**whole, 'readings': None, 'peaksGib': None, 'over': None, **host_figures(samples, samples[0]['at'], samples[-1]['at'])}      # the whole of it, the wait and the start included
    told = load(times)
    started, finished = seconds_of(told['startedAt']), seconds_of(told['finishedAt'])
    logs = [os.path.join(folder, 'copies.log') for folder in (out, f'{out}.unfinished')]      # dev_loop.sh makes `out` at once and works beside it until the pass is finished
    peaks, over = copy_figures(next((log for log in logs if os.path.exists(log)), logs[0]), told['workers'])
    return {**whole, 'readings': readings, 'peaksGib': peaks, 'over': over, 'copies': told['workers'], 'seconds': finished - started, **host_figures(samples, started, finished)}


def end(child):
    """Ends the reading and all of its process group, so that its traps run."""
    try: os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError: pass
    child.wait()


MEMORY_SHORT = 'of memory available for'
REFUSED_LINE = 'GB is free beside'      # memory_rule's refusal, in the reading's log
NO_MEMORY = 'the host had too little memory free to start it'
TIME_OVER = 'the time of the measurement was over'
NOT_STARTED = 'its copies were not started in time'


def wait_for_the_next_sample(child):
    """SAMPLE_SECONDS, or less where the reading ends first, with the measurement's groups read every GROUP_SECONDS: a copy's is gone when the copy ends."""
    for _ in range(max(1, round(SAMPLE_SECONDS / GROUP_SECONDS))):
        time.sleep(min(GROUP_SECONDS, SAMPLE_SECONDS))
        OWN.seconds('/proc', os.getpid())
        if child.poll() is not None: return


def watched(command, env, log, deadline):
    """Runs the command, sampling the host: (the samples, why it was ended or None, its exit status)."""
    samples, copies_from = [sample()], None
    began = time.time()
    with open(log, 'w', encoding='utf-8') as out:
        child = subprocess.Popen(command, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        ended = None
        try:
            while child.poll() is None and not ended:
                wait_for_the_next_sample(child)
                samples.append(sample())
                if copies_from is None and STARTED_LINE in read(log): copies_from = len(samples) - 1
                if copies_from is not None and short_of_memory(samples[copies_from:]): ended = f'under {FLOOR_GIB} GB {MEMORY_SHORT} {FLOOR_SECONDS} s'
                elif time.time() >= deadline: ended = TIME_OVER
                elif spoiling(): ended = f'{SPOILED_BY} ran during it'
                elif copies_from is None and time.time() - began >= START_SECONDS: ended = NOT_STARTED
        finally:
            if child.poll() is None: end(child)      # also where this script is being ended: the reading is in a process group of its own, which no signal to this one reaches
    if ended is None and child.returncode and REFUSED_LINE in read(log): ended = NO_MEMORY      # a busy host, not a fault: it is none of the FAILURES
    return samples, ended, child.returncode


def command_of(out, name, only, before):
    return ['sh', os.path.join(HERE, 'dev_loop.sh'), out, '--only', only, '--before', before, '--record', '--no-build', '--pass', name, '--wait', str(START_SECONDS)]


def one_reading(folder, size, number, only, before, deadline):
    name = f'{os.path.basename(folder)}-{size}-{number}-{int(time.time())}'      # a loop home reads a pass of one name once
    out = os.path.join(folder, f'{size}-{number}')
    env = {**os.environ, 'DEV_LOOP_COPIES': str(size), 'DEV_LOOP_BUILDS': BUILD_SPEC}
    for set_by_the_caller in ('SHARDS', 'WORKERS'): env.pop(set_by_the_caller, None)
    print(f'capacity.py: {size} copies, reading {number}', flush=True)
    samples, ended, status = watched(command_of(out, name, only, before), env, os.path.join(folder, f'{size}-{number}.log'), deadline)
    return {'size': size, 'number': number, 'ended': ended, 'status': status, **kept(out, name, samples)}


@contextlib.contextmanager
def the_turn():
    """Both slots, where nobody stands in line and they are free now, taken as a full pass takes them and held while the block runs, and the readings started in it told so. Gives False, holding nothing, otherwise."""
    lock = os.path.expanduser(reading_turn.SHARED_LOCK)
    if not reading_turn.in_line(lock):      # the line first, then the slots (A11-1170)
        with reading_turn.every_slot(lock) as taken:
            if taken:
                os.environ[reading_turn.TURN_HELD] = str(os.getpid())
                try: yield True
                finally: del os.environ[reading_turn.TURN_HELD]
                return
    yield False      # outside `every_slot`, which keeps the first slot where only the second was another's


# ---- the readings, and which of them are made

def counted(run):
    ended = run.get('ended')
    return quiet(run) and (MEMORY_SHORT in ended if ended else bool(run.get('seconds')))


def failed(run): return quiet(run) and not run.get('ended') and not run.get('seconds')


def given_up(size, runs): return sum(failed(run) for run in runs if run['size'] == size) >= FAILURES


def pages_an_hour(run, pages):
    return 3600 * pages / run['seconds'] if run.get('seconds') else None


def still_wanted(runs):
    """The sizes the round under way has no counted reading of, in its order; none where both rounds are whole but for the sizes given up."""
    for round_number, order in enumerate((SIZES, SIZES[::-1]), 1):
        missing = [size for size in order if not given_up(size, runs) and sum(counted(run) for run in runs if run['size'] == size) < round_number]
        if missing: return missing
    return odd_one_out(runs)


def odd_one_out(runs):
    """[] where one counted reading of each size can be chosen with the others' cores within COMPARABLE_CORES of each other, else [the size farthest from the middle of them all]."""
    beside = {size: [run.get('others', 0) for run in runs if run['size'] == size and counted(run)] for size in SIZES}
    beside = {size: cores for size, cores in beside.items() if cores}
    if any(max(chosen) - min(chosen) < COMPARABLE_CORES for chosen in itertools.product(*beside.values())): return []
    middle = statistics.median(one for cores in beside.values() for one in cores)
    return [max(beside, key=lambda size: min(abs(one - middle) for one in beside[size]))]


def board_room():
    """The MiB of memory the board can give now; 0 where a reading could not start: it is not calm, gives fewer than LEAST_JOBS jobs or cannot be asked, or the host has less than HOST_GIB available."""
    if available_kib('/proc') < HOST_GIB * KIB_PER_GIB: return 0
    try:
        told = json.loads(subprocess.run(['atomaut', 'budget', '--json'], capture_output=True, text=True, check=True, timeout=60).stdout)
        return told['memoryBytes'] / 1024 ** 2 if told['state'] == 'calm' and told['jobs'] >= LEAST_JOBS else 0
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as why:
        print(f'capacity.py: the board could not be asked: {why}', flush=True)
        return 0


def next_number(folder, size, runs):
    """A number no reading of `size` has had: not one kept, nor one a stopped run left a log of."""
    number = 1 + max((run['number'] for run in runs if run['size'] == size), default=0)
    while os.path.exists(os.path.join(folder, f'{size}-{number}.log')): number += 1
    return number


def pause(seconds, until): time.sleep(max(0, min(seconds, until - time.time())))


def kept_runs(path, pages):
    """The readings an earlier `run` of this folder made."""
    if not os.path.exists(path): return []
    told = load(path)
    if told['pages'] != pages: sys.exit(f'capacity.py: not gone on with: {path} holds readings of {told["pages"]} pages, not of {pages}')
    return told['runs']


def run(folder, only, before, pages, until):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, 'runs.json')
    runs = kept_runs(path, pages)

    def keep():
        with open(f'{path}.new', 'w', encoding='utf-8') as f: json.dump({'pages': pages, 'quietCores': QUIET_CORES, 'runs': runs}, f, indent=1)
        os.replace(f'{path}.new', path)      # a stop part way through leaves the readings there were
        write_table(folder)

    keep()
    while (wanted := still_wanted(runs)) and (host := quiet_host(until)) is not None:
        if spoiling():
            print(f'capacity.py: {SPOILED_BY} is running: waiting, with nothing held', flush=True)
            pause(BOARD_SECONDS, until)
            continue
        room = board_room()
        size = next((size for size in wanted if room >= reading_turn.PEAKS_MIB[size]), None)
        if size is None:
            print(f'capacity.py: room for {room:.0f} MiB, too little to start any of {wanted} copies: waiting, with nothing held', flush=True)
            pause(BOARD_SECONDS, until)
            continue
        with the_turn() as taken:
            made = taken and time.time() < until
            if made:
                runs.append({**one_reading(folder, size, next_number(folder, size, runs), only, before, until), 'before': host})
        if not taken:
            print('capacity.py: another reading holds a slot or stands in line: waiting, with nothing held', flush=True)
            pause(SAMPLE_SECONDS, until)
            continue
        keep()
        if made and not counted(runs[-1]):
            print(f'capacity.py: not counted: {why_not(runs[-1])}', flush=True)
            pause(PAUSE_SECONDS, until)


def why_not(one):
    if not quiet(one): return f'others used {one["others"]:.1f} cores'
    return one['ended'] or f'its pages were not all read (exit {one["status"]})'


# ---- the speech

def spoken_of(run):
    """{port: the lines told} of a run's reading, or None where it was not finished."""
    if not run['readings']: return None
    return reading_diff.read_records(run['readings'], BUILD) or None      # none left: tidy removes the records of old passes, and nothing is told of them


def unlike(records, others):
    """The pages a reading told otherwise than each of `others`, or not at all."""
    ports = set(records).union(*others)
    told = lambda reading, port: reading_diff.told_lines(reading.get(port, []))
    return sorted(port for port in ports if all(told(records, port) != told(other, port) for other in others))


def judged(base, sized):
    """{verdict: pages} of two readings of a size against the two of 8 copies (reading_diff.judge: `differs` is beyond what either side differs by from itself)."""
    verdicts = {}
    for port in sorted(set().union(*base, *sized)):
        verdict, _ = reading_diff.judge([('8', [one.get(port, []) for one in base]), ('size', [one.get(port, []) for one in sized])])
        verdicts[verdict] = verdicts.get(verdict, 0) + 1
    return verdicts


# ---- the table

def cell(value, form='{:.1f}'): return '-' if value is None else form.format(value)


def speech_cell(number, spoken, base):
    """For an 8-copy reading, the pages it told otherwise than the other 8-copy reading; for another, than both."""
    if spoken is None: return '-'
    others = [other for index, other in base if index != number]
    return f'{len(unlike(spoken, others))}' if others else '-'


def row(one, speech, pages):
    minutes = one['seconds'] / 60 if one.get('seconds') else None
    cells = [str(one['size']), cell(pages_an_hour(one, pages), '{:.0f}'), cell(minutes), cell(one.get('cores')), cell(one.get('cores95')), cell(one.get('own')), cell(one.get('others')), cell(one.get('fallGib')),
             cell(one.get('peaksGib')), cell(one.get('cpuWait'), '{:.0%}'), cell(one.get('ioWait'), '{:.0%}'), speech, '-' if one['over'] is None else str(len(one['over'])), one['ended'] or '']
    return f'| {" | ".join(cells)} |'


def others_told(runs):
    return ', '.join(cell(run.get('others')) for run in runs)


def missing_row(size, runs):
    """The row of a size with no counted reading."""
    tried = [run for run in runs if run['size'] == size]
    said = f'no counted reading: {len(tried)} tried' + (f', in which the others used {others_told(tried)} cores' if tried else '')
    return f'| {" | ".join([str(size), *["-"] * (len(HEADS) - 2), said])} |'


def size_line(size, runs):
    """What was not counted of a size."""
    left = [run for run in runs if run['size'] == size and not counted(run)]
    line = f'{size} copies: {len(left)} reading(s) not counted'
    if left: line += f', in which the others used {others_told(left)} cores'
    if given_up(size, runs): line += f'; given up after {FAILURES} that failed on a quiet host'
    return line


def host_row(one):
    before = one.get('before', {})
    cells = [str(one['size'])]
    for figures in (before, one):
        cells += [cell(figures.get('load')), cell(figures.get('cores')), cell(figures.get('others')), cell(figures.get('ioWait'), '{:.0%}'), cell(figures.get('ioFull'), '{:.0%}'), cell(figures.get('writeMs')), cell(figures.get('writeMs95')),
                  cell(figures.get('writeMibS')), cell(figures.get('diskBusy'), '{:.0%}')]
    return f'| {" | ".join(cells)} |'


def host_table(runs):
    names = ('load', 'cores', 'cores of others', 'waited for the disk', 'all waited for the disk', 'ms a write', 'ms a write, 95th percentile', 'MiB written a second', 'drive busy')
    heads = ['copies', *(f'{when}: {name}' for when in ('before', 'during') for name in names)]
    return ['', 'The host before and during each reading:', '', f'| {" | ".join(heads)} |', '|---' * len(heads) + '|', *map(host_row, runs)]


HEADS = ('copies', 'pages an hour', 'minutes', 'cores, average', 'cores, 95th percentile', 'cores of the measurement', 'cores of others', 'memory fall, GB', 'copies\' peaks added, GB', 'waited for the processor',
         'waited for the disk', 'pages told otherwise than at 8', 'pages over the limit', 'ended early')


def table(told):
    """A row for each counted reading, and for a size without one a row that says so."""
    runs, pages = told['runs'], told['pages']
    good = [one for one in runs if counted(one)]
    spoken = [spoken_of(one) for one in good]
    base = [(index, spoken[index]) for index, one in enumerate(good) if one['size'] == 8 and spoken[index] is not None]
    lines = [f'| {" | ".join(HEADS)} |', '|---' * len(HEADS) + '|']
    lines += [row(one, speech_cell(index, spoken[index], base), pages) for index, one in enumerate(good)]
    lines += [missing_row(size, runs) for size in SIZES if not any(one['size'] == size for one in good)]
    for size in SIZES: lines += ['', size_line(size, runs)]
    for size in (12, 16):
        sized = [spoken[index] for index, one in enumerate(good) if one['size'] == size and spoken[index] is not None]
        if not sized or len(base) < 2: continue
        verdicts = judged([reading for _, reading in base], sized if len(sized) > 1 else sized * 2)
        lines += ['', f'{size} copies against the two 8-copy readings, {len(sized)} reading(s), {pages} pages: ' + ', '.join(f'{verdicts.get(name, 0)} {name}' for name in reading_diff.VERDICTS)]
    lines += host_table(good)
    return '\n'.join(lines) + '\n'


def write_table(folder):
    text = table(load(os.path.join(folder, 'runs.json')))
    with open(os.path.join(folder, 'table.md'), 'w', encoding='utf-8') as f: f.write(text)
    print(text, end='', flush=True)


def page_count(only, before):
    done = subprocess.run([sys.executable, os.path.join(HERE, 'only_pages.py'), 'count', only, '--before', before], capture_output=True, text=True, check=True)
    return int(done.stdout)


def main(argv):
    global QUIET_CORES, SPOILED_BY
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    r = sub.add_parser('run'); r.add_argument('out'); r.add_argument('--only', required=True); r.add_argument('--before', required=True); r.add_argument('--until', type=seconds_of, required=True)
    r.add_argument('--quiet-cores', type=float, default=QUIET_CORES)
    r.add_argument('--spoiled-by')
    sub.add_parser('table').add_argument('out')
    a = ap.parse_args(argv)
    QUIET_CORES = a.quiet_cores if a.command == 'run' else load(os.path.join(a.out, 'runs.json')).get('quietCores', QUIET_CORES)
    for number in (signal.SIGTERM, signal.SIGHUP): signal.signal(number, lambda number, _: sys.exit(128 + number))      # so that `watched` ends its reading
    if a.command == 'table':
        write_table(a.out)
        return 0
    SPOILED_BY = a.spoiled_by
    pages = page_count(a.only, a.before)
    common = math.lcm(*SIZES)
    if not pages or pages % common: sys.exit(f'capacity.py: {pages} pages do not divide evenly among {", ".join(map(str, SIZES))} copies: give a multiple of {common}, or a size is no faster only for its last, part-filled round')
    run(os.path.abspath(a.out), a.only, a.before, pages, a.until)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
