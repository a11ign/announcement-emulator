"""A11-1057: the same pages read by 8, 12 and 16 copies on a quiet host, and what each size gives.

    python3 capacity.py run <out dir> --only <ports> --before <out dir of a pass>     reads in the order ORDER, then writes <out dir>/table.md
    python3 capacity.py table <out dir>                                              writes table.md again from what `run` kept

Each reading is `dev_loop.sh --record --no-build` with DEV_LOOP_COPIES, in one Chromium build (160), in the loop home DEV_LOOP_HOME names, whose projects a build made before. The host is sampled every
SAMPLE_SECONDS while it runs, and the figures of a row are of the pages' reading alone (times.json), not of the wait for a turn or of the scoring. A reading during which less than FLOOR_GIB of memory is available for
FLOOR_SECONDS is ended, and that is written down. Where the first reading with 12 copies is no faster than the first with 8, 16 are not read. Nothing is started after LIMIT_SECONDS, and what still runs then is ended.

table.md holds counts alone: the pages' words stay in the readings (ADR 0047). runs.json beside it holds what each reading gave."""
import argparse, calendar, json, math, os, signal, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reading_diff      # noqa: E402

BUILD = '160.0.8195.19'
BUILD_SPEC = f'{BUILD}=1.66.0'
ORDER = (8, 12, 16, 16, 12, 8)
SAMPLE_SECONDS = 5
FLOOR_GIB = 4
FLOOR_SECONDS = 15
LIMIT_SECONDS = 45 * 60
TURN_WAIT_SECONDS = 600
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


def sample(proc='/proc'):
    return {'at': time.time(), 'busy': busy_seconds(proc), 'availableKib': available_kib(proc), 'cpuWait': waited_seconds(proc, 'cpu'), 'ioWait': waited_seconds(proc, 'io')}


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
    """What the host did from `started` to `finished`. The fall in available memory is from the first sample of all, taken before the reading was started."""
    window = [one for one in samples if started <= one['at'] <= finished]
    if len(window) < 2: return {}
    first, last = window[0], window[-1]
    seconds = last['at'] - first['at']
    cores = [(b['busy'] - a['busy']) / (b['at'] - a['at']) for a, b in zip(window, window[1:])]
    return {'cores': (last['busy'] - first['busy']) / seconds, 'cores95': percentile(cores, 95), 'fallGib': (samples[0]['availableKib'] - min(one['availableKib'] for one in window)) / KIB_PER_GIB,
            'cpuWait': (last['cpuWait'] - first['cpuWait']) / seconds, 'ioWait': (last['ioWait'] - first['ioWait']) / seconds}


# ---- one reading

def seconds_of(stamp): return calendar.timegm(time.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ'))


def copy_figures(log):
    """(the sum of the copies' group peaks in GiB, the pages over their limit) from the lines copy_limit.py wrote; (None, []) where no copy wrote one."""
    if not os.path.exists(log): return None, []
    copies = [json.loads(line) for line in read(log).splitlines()]
    return sum(copy['peakMb'] or 0 for copy in copies) / 1024, sorted({address for copy in copies for address in copy['overLimit']})


def reading_of(out):
    """The readings folder a finished dev_loop.sh out dir names, or None for a reading that was not finished."""
    path = os.path.join(out, 'pass.json')
    return load(path)['readings'] if os.path.exists(path) else None


def kept(out, samples):
    """What one reading gave: its figures, and no speed for one that did not end with its pages read."""
    finished_out = reading_of(out)
    copies_out = out if finished_out else f'{out}.unfinished'
    peaks, over = copy_figures(os.path.join(copies_out, 'copies.log'))
    result = {'readings': finished_out, 'peaksGib': peaks, 'over': over}
    times = os.path.join(finished_out, BUILD, 'times.json') if finished_out else None
    if times and os.path.exists(times):
        told = load(times)
        started, finished = seconds_of(told['startedAt']), seconds_of(told['finishedAt'])
        return {**result, 'copies': told['workers'], 'seconds': finished - started, **host_figures(samples, started, finished)}
    return {**result, 'readings': None, **host_figures(samples, samples[0]['at'], samples[-1]['at'])}      # ended: the whole of it, the wait and the start included


def end(child):
    """Ends the reading and all of its process group, so that its traps run."""
    try: os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError: pass
    child.wait()


def watched(command, env, log, deadline):
    """Runs the command, sampling the host: (the samples, why it was ended or None, its exit status)."""
    samples = [sample()]
    with open(log, 'w', encoding='utf-8') as out:
        child = subprocess.Popen(command, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        stop = threading.Event()
        previous = signal.signal(signal.SIGTERM, lambda *_: stop.set())
        ended = None
        try:
            while child.poll() is None and not ended:
                stop.wait(SAMPLE_SECONDS)
                samples.append(sample())
                if stop.is_set(): ended = 'stopped'
                elif short_of_memory(samples): ended = f'under {FLOOR_GIB} GB of memory available for {FLOOR_SECONDS} s'
                elif time.time() >= deadline: ended = f'the {LIMIT_SECONDS // 60} minutes of the measurement were over'
        finally:
            if child.poll() is None: end(child)
            signal.signal(signal.SIGTERM, previous)
    return samples, ended, child.returncode


def command_of(out, name, only, before):
    return ['sh', os.path.join(HERE, 'dev_loop.sh'), out, '--only', only, '--before', before, '--record', '--no-build', '--pass', name, '--wait', str(TURN_WAIT_SECONDS)]


def one_reading(folder, size, number, only, before, deadline):
    name = f'{os.path.basename(folder)}-{size}-{number}'
    out = os.path.join(folder, f'{size}-{number}')
    env = {**os.environ, 'DEV_LOOP_COPIES': str(size), 'DEV_LOOP_BUILDS': BUILD_SPEC}
    for set_by_the_caller in ('SHARDS', 'WORKERS'): env.pop(set_by_the_caller, None)
    print(f'capacity.py: {size} copies, reading {number}', flush=True)
    samples, ended, status = watched(command_of(out, name, only, before), env, os.path.join(folder, f'{size}-{number}.log'), deadline)
    return {'size': size, 'number': number, 'ended': ended, 'status': status, **kept(out, samples)}


# ---- the readings, and which of them are made

def pages_an_hour(run, pages):
    return 3600 * pages / run['seconds'] if run.get('seconds') else None


def left_out(size, runs, pages):
    """Why a reading of `size` is not made after `runs`, or None: 16 copies are not read where the first 12 was no faster than the first 8."""
    if size != 16: return None
    first = {want: next((pages_an_hour(run, pages) for run in runs if run['size'] == want), None) for want in (8, 12)}
    if first[8] is None or first[12] is None: return 'the first reading of 8 or of 12 copies gave no speed'
    return None if first[12] > first[8] else 'the first 12 copies were no faster than the first 8'


def run(folder, only, before, pages):
    os.makedirs(folder)
    deadline = time.time() + LIMIT_SECONDS
    runs, numbers = [], {}

    def keep():
        with open(os.path.join(folder, 'runs.json'), 'w', encoding='utf-8') as f: json.dump({'pages': pages, 'runs': runs}, f, indent=1)

    keep()
    for size in ORDER:
        why = left_out(size, runs, pages)
        if why:
            print(f'capacity.py: {size} copies not read: {why}', flush=True)
            continue
        if time.time() >= deadline: break
        numbers[size] = numbers.get(size, 0) + 1
        runs.append(one_reading(folder, size, numbers[size], only, before, deadline))
        keep()
        if runs[-1]['ended'] == 'stopped': break
    write_table(folder)


# ---- the speech

def spoken_of(run):
    """{port: the lines told} of a run's reading, or None where it was not finished."""
    if not run['readings']: return None
    return reading_diff.read_records(run['readings'], BUILD)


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


def speech_cell(run, spoken, base):
    """For an 8-copy run, the pages it told otherwise than the other 8-copy run; for another, than both."""
    if spoken is None: return '-'
    others = [other for index, other in base if index != run]
    return f'{len(unlike(spoken, others))}' if others else '-'


def table(told):
    runs, pages = told['runs'], told['pages']
    spoken = [spoken_of(one) for one in runs]
    base = [(index, spoken[index]) for index, one in enumerate(runs) if one['size'] == 8 and spoken[index] is not None]
    lines = [f'| copies | pages an hour | minutes | cores, average | cores, 95th percentile | memory fall, GB | copies\' peaks added, GB | waited for the processor | waited for the disk | pages told otherwise than at 8 | pages over the limit | ended early |',
             '|---' * 12 + '|']
    for index, one in enumerate(runs):
        minutes = one['seconds'] / 60 if one.get('seconds') else None
        ended = one['ended'] or (f'not kept (exit {one["status"]})' if not one['readings'] else '')
        lines.append(f'| {one["size"]} | {cell(pages_an_hour(one, pages), "{:.0f}")} | {cell(minutes)} | {cell(one.get("cores"))} | {cell(one.get("cores95"))} | {cell(one.get("fallGib"))} | {cell(one.get("peaksGib"))} | '
                     f'{cell(one.get("cpuWait"), "{:.0%}")} | {cell(one.get("ioWait"), "{:.0%}")} | {speech_cell(index, spoken[index], base)} | {len(one["over"])} | {ended} |')
    for size in (12, 16):
        sized = [spoken[index] for index, one in enumerate(runs) if one['size'] == size and spoken[index] is not None]
        if not sized or len(base) < 2: continue
        verdicts = judged([reading for _, reading in base], sized if len(sized) > 1 else sized * 2)
        lines += ['', f'{size} copies against the two 8-copy readings, {len(sized)} reading(s), {pages} pages: ' + ', '.join(f'{verdicts.get(name, 0)} {name}' for name in reading_diff.VERDICTS)]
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
    if a.command == 'run': run(os.path.abspath(a.out), a.only, a.before, page_count(a.only, a.before))
    else: write_table(a.out)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
