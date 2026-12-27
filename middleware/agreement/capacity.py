"""A11-1057: the same pages read by 8, 12 and 16 copies on a quiet host, and what each size gives.

    python3 capacity.py run <out dir> --only <ports> --before <out dir of a pass>     reads in the order ORDER, then writes <out dir>/table.md
    python3 capacity.py table <out dir>                                              writes table.md again from what `run` kept

Each reading is `dev_loop.sh --record --no-build` with DEV_LOOP_COPIES, in one Chromium build (160), in the loop home DEV_LOOP_HOME names, whose projects a build made before. The host is sampled every
SAMPLE_SECONDS while it runs, and the figures of a row are of the pages' reading alone (times.json), not of the wait for a turn or of the scoring. Once its copies are started, a reading during which less than FLOOR_GIB of
memory is available for FLOOR_SECONDS is ended, and that is written down. Where the first reading with 12 copies is no faster than the first with 8, 16 are not read. 
The host is quiet when what is not the measurement's uses at most QUIET_CORES cores on average (the ticket's decision of 2026-12-27). That is waited for over BEFORE_SECONDS with nothing held, and then one turn is taken for one reading:
both slots as a full pass takes them, only where they are free at that moment, so that nobody waits behind a wait of this script. The same mark decides whether a reading is counted: one during which the others used more is made
again, at most ATTEMPTS times. Each size is read once first, in ORDER's order, and table.md is written after every reading; that first round has TURN_WAIT_SECONDS. The second follows only inside LIMIT_SECONDS from the first reading,
and a reading still running at the end of its time is ended.
A reading whose copies are not started within START_SECONDS is ended too, so that no slot is held by one that waits, and it is not counted.

table.md holds counts alone: the pages' words stay in the readings (ADR 0047). runs.json beside it holds what each reading gave."""
import argparse, calendar, contextlib, json, math, os, signal, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reading_diff      # noqa: E402
import reading_turn      # noqa: E402

BUILD = '160.0.8195.19'
BUILD_SPEC = f'{BUILD}=1.66.0'
STARTED_LINE = ' reading in '      # dev_loop.sh's opening line of a build's reading: the copies are started after it
ORDER = (8, 12, 16, 16, 12, 8)
SAMPLE_SECONDS = 5
FLOOR_GIB = 4
FLOOR_SECONDS = 15
LIMIT_SECONDS = 45 * 60
TURN_WAIT_SECONDS = 2 * 3600
START_SECONDS = 5 * 60      # from taking the turn to starting the copies: a reading that waits for its lease or a server holds both slots
FIRST_ROUND = 3
BEFORE_SECONDS = 30
ATTEMPTS = 3
QUIET_CORES = 1.5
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
    """{pid: (parent, processor seconds, those of its ended children included)} of the processes there now."""
    found = {}
    for pid in filter(str.isdigit, os.listdir(proc)):
        try:
            stat = read(os.path.join(proc, pid, 'stat')).rsplit(')', 1)[1].split()
        except OSError: continue      # it ended
        found[int(pid)] = (int(stat[1]), sum(map(int, stat[11:15])) / os.sysconf('SC_CLK_TCK'))
    return found


def own_seconds(proc, own):
    """The processor seconds of `own` and all under it, with those of the children each has waited for: what this measurement used. A process that left the tree is counted as another's."""
    tree = tree_of(proc)
    def under(pid):
        while pid in tree and pid != own: pid = tree[pid][0]
        return pid == own
    return sum(seconds for pid, (_, seconds) in tree.items() if under(pid))


def device_of(path):
    number = os.stat(path).st_dev
    return os.major(number), os.minor(number)


def sample(proc='/proc', device=None):
    return {'at': time.time(), 'busy': busy_seconds(proc), 'availableKib': available_kib(proc), 'cpuWait': waited_seconds(proc, 'cpu'), 'ioWait': waited_seconds(proc, 'io'), 'ioFull': stalled_seconds(proc),
            'load': float(read(os.path.join(proc, 'loadavg')).split()[0]), 'own': own_seconds(proc, os.getpid()), **disk_counts(proc, device or device_of(HERE))}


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
            'cpuWait': (last['cpuWait'] - first['cpuWait']) / seconds, 'ioWait': (last['ioWait'] - first['ioWait']) / seconds, **drive_figures(window), 'others': others_cores(first, last)}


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


# ---- one reading

def seconds_of(stamp): return calendar.timegm(time.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ'))


def copy_figures(log):
    """(the sum of the copies' group peaks in GiB, the pages over their limit) from the lines copy_limit.py wrote; (None, None) where no copy wrote one."""
    if not os.path.exists(log): return None, None
    copies = [json.loads(line) for line in read(log).splitlines()]
    return sum(copy['peakMb'] or 0 for copy in copies) / 1024, sorted({address for copy in copies for address in copy['overLimit']})


def readings_of(name):
    """The readings folder of the pass `name` in the loop home, which dev_loop.sh gives that name once every page was read, before it scores them."""
    home = os.environ.get('DEV_LOOP_HOME') or os.path.expanduser(os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop'))
    return os.path.join(home, 'readings', f'pass-{name}')


def kept(out, name, samples):
    """What one reading gave. Where its pages were not all read there is no speed, and no count of peaks or of pages over the limit: a copy writes those as it ends, so they would be of some copies only."""
    readings = readings_of(name)
    times = os.path.join(readings, BUILD, 'times.json')
    if not os.path.exists(times):
        return {'readings': None, 'peaksGib': None, 'over': None, **host_figures(samples, samples[0]['at'], samples[-1]['at'])}      # the whole of it, the wait and the start included
    told = load(times)
    started, finished = seconds_of(told['startedAt']), seconds_of(told['finishedAt'])
    logs = [os.path.join(folder, 'copies.log') for folder in (out, f'{out}.unfinished')]      # dev_loop.sh makes `out` at once and works beside it until the pass is finished
    peaks, over = copy_figures(next((log for log in logs if os.path.exists(log)), logs[0]))
    return {'readings': readings, 'peaksGib': peaks, 'over': over, 'copies': told['workers'], 'seconds': finished - started, **host_figures(samples, started, finished)}


def end(child):
    """Ends the reading and all of its process group, so that its traps run."""
    try: os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError: pass
    child.wait()


TIME_OVER = 'the time of the measurement was over'
NOT_STARTED = 'its copies were not started in time'


def watched(command, env, log, deadline):
    """Runs the command, sampling the host: (the samples, why it was ended or None, its exit status)."""
    samples, copies_from = [sample()], None
    began = time.time()
    with open(log, 'w', encoding='utf-8') as out:
        child = subprocess.Popen(command, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        ended = None
        try:
            while child.poll() is None and not ended:
                time.sleep(SAMPLE_SECONDS)
                samples.append(sample())
                if copies_from is None and STARTED_LINE in read(log): copies_from = len(samples) - 1
                if copies_from is not None and short_of_memory(samples[copies_from:]): ended = f'under {FLOOR_GIB} GB of memory available for {FLOOR_SECONDS} s'
                elif time.time() >= deadline: ended = TIME_OVER
                elif copies_from is None and time.time() - began >= START_SECONDS: ended = NOT_STARTED
        finally:
            if child.poll() is None: end(child)      # also where this script is being ended: the reading is in a process group of its own, which no signal to this one reaches
    return samples, ended, child.returncode


def command_of(out, name, only, before):
    return ['sh', os.path.join(HERE, 'dev_loop.sh'), out, '--only', only, '--before', before, '--record', '--no-build', '--pass', name, '--wait', str(TURN_WAIT_SECONDS)]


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
    """Both slots, where they are free now, taken as a full pass takes them and held while the block runs, and the readings started in it told so. Gives False, holding nothing, where a slot is held."""
    lock = os.path.expanduser(reading_turn.SHARED_LOCK)
    with reading_turn.every_slot(lock) as taken:
        if taken:
            os.environ[reading_turn.TURN_HELD] = str(os.getpid())
            try: yield True
            finally: del os.environ[reading_turn.TURN_HELD]
            return
    yield False      # outside `every_slot`, which keeps the first slot where only the second was another's


# ---- the readings, and which of them are made

def counted(run): return run.get('ended') != NOT_STARTED and quiet(run)


def pages_an_hour(run, pages):
    return 3600 * pages / run['seconds'] if run.get('seconds') else None


def left_out(size, runs, pages):
    """Why a reading of `size` is not made after `runs`, or None: 16 copies are not read where the first 12 was no faster than the first 8."""
    if size != 16: return None
    first = {want: next((pages_an_hour(run, pages) for run in runs if run['size'] == want and counted(run)), None) for want in (8, 12)}
    if first[8] is None or first[12] is None: return 'the first reading of 8 or of 12 copies gave no speed'
    return None if first[12] > first[8] else 'the first 12 copies were no faster than the first 8'


def run(folder, only, before, pages):
    os.makedirs(folder)
    runs, numbers, not_read = [], {}, []
    first_reading = None

    def keep():
        with open(os.path.join(folder, 'runs.json'), 'w', encoding='utf-8') as f: json.dump({'pages': pages, 'runs': runs, 'notRead': not_read}, f, indent=1)

    def read_in_turn(size, deadline):
        """A reading of `size` in a turn of its own, on a host that was quiet just before; False where the time is over first."""
        nonlocal first_reading
        while (host := quiet_host(deadline)) is not None:
            with the_turn() as taken:
                if taken:
                    first_reading = first_reading or time.time()
                    numbers[size] = numbers.get(size, 0) + 1
                    runs.append({**one_reading(folder, size, numbers[size], only, before, deadline), 'before': host})
                    return True
            print('capacity.py: another reading holds a slot: waiting, with nothing held', flush=True)
            time.sleep(SAMPLE_SECONDS)
        return False

    def read_one(size, deadline):
        """A counted reading of `size`, made again while the others used too much of the processor: or why none was made."""
        for _ in range(ATTEMPTS):
            if not read_in_turn(size, deadline()): return TIME_OVER
            keep()
            write_table(folder)
            if counted(runs[-1]): return None
            why = runs[-1]['ended'] if runs[-1]['ended'] == NOT_STARTED else f'others used {runs[-1]["others"]:.1f} cores'
            print(f'capacity.py: {why}: read again', flush=True)
        return f'none of {ATTEMPTS} readings was counted: the others used more than {QUIET_CORES} cores, or its copies were not started'

    keep()
    started = time.time()
    for place, size in enumerate(ORDER):
        if place < FIRST_ROUND: deadline = lambda: started + TURN_WAIT_SECONDS
        else: deadline = lambda: min(started + TURN_WAIT_SECONDS, (first_reading or started) + LIMIT_SECONDS)
        why = left_out(size, runs, pages) or read_one(size, deadline)
        if why:
            not_read.append(f'{size} copies not read: {why}')
            print(f'capacity.py: {not_read[-1]}', flush=True)
            keep()
    write_table(folder)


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
    ended = one['ended'] or ('' if one['readings'] else f'not kept (exit {one["status"]})')
    if not quiet(one) and one['ended'] != NOT_STARTED: ended = f'others used more than {QUIET_CORES} cores: not counted'
    cells = [str(one['size']), cell(pages_an_hour(one, pages), '{:.0f}'), cell(minutes), cell(one.get('cores')), cell(one.get('cores95')), cell(one.get('others')), cell(one.get('fallGib')), cell(one.get('peaksGib')),
             cell(one.get('cpuWait'), '{:.0%}'), cell(one.get('ioWait'), '{:.0%}'), speech, '-' if one['over'] is None else str(len(one['over'])), ended]
    return f'| {" | ".join(cells)} |'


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


def table(told):
    runs, pages = told['runs'], told['pages']
    spoken = [spoken_of(one) if counted(one) else None for one in runs]
    base = [(index, spoken[index]) for index, one in enumerate(runs) if one['size'] == 8 and spoken[index] is not None]
    lines = [f'| copies | pages an hour | minutes | cores, average | cores, 95th percentile | cores of others | memory fall, GB | copies\' peaks added, GB | waited for the processor | waited for the disk | pages told otherwise than at 8 | pages over the limit | ended early |',
             '|---' * 13 + '|']
    lines += [row(one, speech_cell(index, spoken[index], base), pages) for index, one in enumerate(runs)]
    for size in (12, 16):
        sized = [spoken[index] for index, one in enumerate(runs) if one['size'] == size and spoken[index] is not None]
        if not sized or len(base) < 2: continue
        verdicts = judged([reading for _, reading in base], sized if len(sized) > 1 else sized * 2)
        lines += ['', f'{size} copies against the two 8-copy readings, {len(sized)} reading(s), {pages} pages: ' + ', '.join(f'{verdicts.get(name, 0)} {name}' for name in reading_diff.VERDICTS)]
    for why in told.get('notRead', []): lines += ['', why]
    lines += host_table(runs)
    return '\n'.join(lines) + '\n'


def write_table(folder):
    text = table(load(os.path.join(folder, 'runs.json')))
    with open(os.path.join(folder, 'table.md'), 'w', encoding='utf-8') as f: f.write(text)
    print(text, end='', flush=True)


def page_count(only, before):
    done = subprocess.run([sys.executable, os.path.join(HERE, 'only_pages.py'), 'count', only, '--before', before], capture_output=True, text=True, check=True)
    return int(done.stdout)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    r = sub.add_parser('run'); r.add_argument('out'); r.add_argument('--only', required=True); r.add_argument('--before', required=True)
    sub.add_parser('table').add_argument('out')
    a = ap.parse_args(argv)
    for number in (signal.SIGTERM, signal.SIGHUP): signal.signal(number, lambda number, _: sys.exit(128 + number))      # so that `watched` ends its reading
    if a.command == 'table':
        write_table(a.out)
        return 0
    pages = page_count(a.only, a.before)
    if pages < max(ORDER): sys.exit(f'capacity.py: {pages} pages are fewer than {max(ORDER)} copies: no more copies are started than there are pages')
    run(os.path.abspath(a.out), a.only, a.before, pages)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
