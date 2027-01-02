"""The browser half of the benchmark (A11-1202): made pages in a real local Chromium, as Playwright alone (the control), with Foresay and with Foresay without sweeps.

Each side gets a private copy of the runtime bundle with its own code in it, whose three entry files are wrappers that load live_probe.py, and its own build of the Foresay package. The harness (browser/) is the
checkout's, whatever the sides hold. Nothing here judges: judge.py does."""
import collections, glob, json, os, shutil, signal, socket, subprocess, tempfile, threading, time

import judge, sides

HARNESS = os.path.join(sides.HERE, 'browser')
MIDDLEWARE = os.path.join(sides.REPO, 'middleware')
ENTRIES = ('main', 'page_reader', 'sweeper')
PACKAGE = ('package.json', 'pins.json', 'supported-versions.json', 'rslib.config.ts', 'tsconfig.build.json', 'src')
ADD_ON = 'foresay-playwright'      # Foresay's Playwright add-on, a folder beside middleware/ from A11-1208 on
CONTROL, FORMS = 'control', ('sweeps', 'nosweeps')
REPORTING = 'reporting-1000'      # no browser: report-load.mjs
REPORTING_LOAD = {'tests': 1000, 'workers': 4}
LOSSES = ('lostEvents', 'failedSweeps', 'skippedSweeps', 'lostSnapshots', 'unheardKeys')
PARTS = ('capture', 'conversion', 'transport', 'matching', 'speech', 'sweeps', 'reporting')
GONE_LIMIT = 30      # seconds the processes of a run are given to end after Playwright has
TAKE_WITH_FEWER = 3      # pairs a heavy case needs before it may be stopped early

Prepared = collections.namedtuple('Prepared', 'side bundle package')


def cases():
    """{case: {quick, tests, workers, timeoutMs}}, read from the harness's own table."""
    script = 'const { BROWSER_CASES } = await import(process.argv[1]); console.log(JSON.stringify(Object.fromEntries(Object.entries(BROWSER_CASES).map(([name, { quick, tests, workers, timeoutMs }]) => [name, { quick: !!quick, tests, workers, timeoutMs: timeoutMs ?? 120000 }]))));'
    done = subprocess.run(['node', '--input-type=module', '-e', script, os.path.join(HARNESS, 'cases.mjs')], capture_output=True, text=True)
    if done.returncode: raise sides.Failed(f'the cases could not be read: {done.stderr[-2000:]}')
    return {**json.loads(done.stdout), REPORTING: {'quick': False, 'tests': REPORTING_LOAD['tests'], 'workers': REPORTING_LOAD['workers'], 'timeoutMs': 120000}}


# ---- a side, made ready

def bundle_of(side, into):
    """The layout of `side` with the side's own code in it: the Python and NVDA are linked to, the code is copied."""
    os.makedirs(into)
    copied = {folder.split('/')[0] for folder in sides.compare_replays.COUNTED}
    for entry in os.listdir(side.layout):
        if entry not in copied: os.symlink(os.path.join(side.layout, entry), os.path.join(into, entry))
    for folder in sides.compare_replays.COUNTED: shutil.copytree(os.path.join(side.tree, folder), os.path.join(into, folder))
    runtime = os.path.join(into, 'middleware', 'runtime')
    shutil.copyfile(os.path.join(sides.HERE, 'live_probe.py'), os.path.join(runtime, 'bench_probe.py'))
    for role in ENTRIES:
        entry = os.path.join(runtime, f'{role}.py')
        if not os.path.exists(entry): continue      # the side has no such process
        os.rename(entry, os.path.join(runtime, f'_bench_{role}.py'))
        with open(entry, 'w', encoding='utf-8') as f:
            f.write(f'import os, sys\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport bench_probe\nimport _bench_{role} as real\n'
                    f'if __name__ == "__main__":\n    bench_probe.install({role!r}, real)\n    real.main()\nelse: sys.modules[__name__] = real\n')
    return into


def has_add_on(side):
    """Whether `side` keeps its Playwright files in the add-on. A side from before it is one package."""
    if os.path.isdir(side.spec): return os.path.isdir(os.path.join(side.spec, ADD_ON))
    return bool(sides.git(sides.REPO, 'ls-tree', side.commit, '--', ADD_ON))


def copy_of(side, folder, into):
    """What a build reads of the package in `folder` of `side`, copied into `into`."""
    os.makedirs(into)
    if os.path.isdir(side.spec):
        for name in PACKAGE:
            source = os.path.join(side.spec, folder, name)
            if os.path.isdir(source): shutil.copytree(source, os.path.join(into, name))
            elif os.path.exists(source): shutil.copyfile(source, os.path.join(into, name))
        return into
    present = [f'{folder}/{name}' for name in PACKAGE if sides.git(sides.REPO, 'ls-tree', side.commit, '--', f'{folder}/{name}')]
    archive = subprocess.run(['git', '-C', sides.REPO, 'archive', side.commit, '--', *present], capture_output=True, check=True).stdout
    subprocess.run(['tar', '-x', '-C', into, '--strip-components=1'], input=archive, check=True)
    return into


def build(side, package, modules):
    built = subprocess.run([os.path.join(modules, '.bin', 'rslib'), 'build'], cwd=package, capture_output=True, text=True)
    if built.returncode: raise sides.Failed(f'{side.spec}: the package does not build: {(built.stdout + built.stderr)[-2000:]}')
    return package


def modules_for_add_on(modules, core, into):
    """The add-on's `node_modules`: this checkout's, with `@a11ign/foresay` the side's own `core`, so that an add-on is never measured over another side's Foresay."""
    os.makedirs(os.path.join(into, '@a11ign'))
    for name in os.listdir(modules):
        if name != '@a11ign': os.symlink(os.path.join(modules, name), os.path.join(into, name))
    scope = os.path.join(modules, '@a11ign')
    for name in os.listdir(scope):
        if name != 'foresay': os.symlink(os.path.join(scope, name), os.path.join(into, '@a11ign', name))
    os.symlink(core, os.path.join(into, '@a11ign', 'foresay'))


def package_of(side, into):
    """The folder of the built package of `side` that a Playwright config imports, built with this checkout's toolchain: the add-on, over the side's own Foresay, or Foresay itself for a side from before the add-on."""
    modules = os.path.join(MIDDLEWARE, 'node_modules')
    if not os.path.isdir(modules): raise sides.Failed('no middleware/node_modules: run `pnpm install --frozen-lockfile` in middleware first')
    core = copy_of(side, 'middleware', os.path.join(into, 'middleware'))
    os.symlink(modules, os.path.join(core, 'node_modules'))
    build(side, core, modules)
    if not has_add_on(side): return core
    add_on = copy_of(side, ADD_ON, os.path.join(into, ADD_ON))
    modules_for_add_on(modules, core, os.path.join(add_on, 'node_modules'))
    return build(side, add_on, modules)


def prepare(side, into):
    return Prepared(side, bundle_of(side, os.path.join(into, 'bundle')), package_of(side, os.path.join(into, 'package')))


# ---- the processes of one run

def command_of(pid):
    try:
        with open(f'/proc/{pid}/cmdline', 'rb') as f: return f.read().decode(errors='replace').replace('\0', ' ')
    except OSError:
        return subprocess.run(['ps', '-o', 'command=', '-p', str(pid)], capture_output=True, text=True).stdout


def kind_of(pid, root, command, bundle):
    """Whose memory and time a process is: Foresay's (its runtimes and Playwright's main process, where its reporter is), the browser's, or a Playwright worker's."""
    if pid == root or (bundle and bundle in command): return 'foresay'
    if 'chrom' in command.split(' ')[0] or 'headless_shell' in command: return 'browser'
    return 'other'


def ticks_of(pid):
    try:
        with open(f'/proc/{pid}/stat', encoding='utf-8', errors='replace') as f: fields = f.read().rsplit(')', 1)[1].split()
        return int(fields[11]) + int(fields[12]), fields[19], fields[0]
    except (OSError, IndexError, ValueError): return None


class Watch:
    """The tree of processes under `root`, sampled every 50 ms: the most each kind held at once, and the processor time each process had used when last seen."""
    def __init__(self, root, bundle):
        self.root, self.bundle = root, bundle
        self.peak, self.ticks, self.seen, self.ended = collections.Counter(), {}, {}, threading.Event()
        self.anonymous = 0      # the most Foresay's processes held of memory that is no file's, which no process beside them changes
        self.thread = threading.Thread(target=self._sample, daemon=True); self.thread.start()

    def _sample(self):
        while not self.ended.is_set():
            children, held = sides.processes()
            now, anonymous = collections.Counter(), 0
            for pid in sides.tree_of(self.root, children):
                found = ticks_of(pid)
                kind = self.note(pid, command_of(pid), found)
                if held is None:
                    shared, own = sides.held_and_own(pid)
                    now[kind] += shared
                    if kind == 'foresay': anonymous += own
                else: now[kind] += held.get(pid, 0)
            for kind, value in now.items(): self.peak[kind] = max(self.peak[kind], value)
            self.anonymous = max(self.anonymous, anonymous)
            self.ended.wait(sides.SAMPLE_SECONDS)

    def note(self, pid, command, found):
        """Keeps what one sample saw of a process and gives its kind. A process that has ended and is not yet reaped has no command line: it stays what it was."""
        before = self.ticks.get(pid)
        kind = before[0] if before and not command.strip() else kind_of(pid, self.root, command, self.bundle)
        self.seen[pid] = found[1] if found else None
        if found: self.ticks[pid] = (kind, found[0], pid == self.root)
        return kind

    def stop(self): self.ended.set(); self.thread.join()

    def alive(self):
        """The processes seen that have not ended; a number taken again by another process has another start."""
        found = []
        for pid, began in self.seen.items():
            if pid == self.root: continue
            if began is None:
                try: os.kill(pid, 0); found.append(pid)
                except OSError: pass
            else:
                now = ticks_of(pid)
                if now and now[1] == began and now[2] != 'Z': found.append(pid)
        return found

    def cpu_of_runtimes(self):
        """The processor seconds of Foresay's processes but Playwright's own, or None without /proc."""
        if not self.ticks: return None
        return sum(ticks for kind, ticks, is_root in self.ticks.values() if kind == 'foresay' and not is_root) / os.sysconf('SC_CLK_TCK')


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def harness_in(folder):
    """The harness copied into `folder`: Foresay writes its files beside the config, and no two runs share one."""
    shutil.copytree(HARNESS, os.path.join(folder, 'browser'))
    shutil.copyfile(os.path.join(sides.HERE, 'made-pages.mjs'), os.path.join(folder, 'made-pages.mjs'))
    os.symlink(os.path.join(MIDDLEWARE, 'node_modules'), os.path.join(folder, 'node_modules'))


def run_once(case, made, prepared, form, within=None):
    """One run of `case` in `form`; `prepared` is None for the control. What the run left is read by `summary_of`. `within`: seconds it is ended after, where that is sooner than the case's own limit."""
    with tempfile.TemporaryDirectory(prefix='benchmark-browser-') as work:
        harness_in(work)
        probe, report, log_path = os.path.join(work, 'probe'), os.path.join(work, 'report.json'), os.path.join(work, 'log')
        os.makedirs(probe)
        environ = {name: value for name, value in os.environ.items() if not name.startswith(('ANNOUNCEMENT_EMULATOR', 'AE_', 'BENCH_', 'PLAYWRIGHT_TEST', 'CI', 'GITHUB_STEP'))}
        environ.update({'BENCH_CASE': case, 'BENCH_FORM': CONTROL if prepared is None else form, 'BENCH_PORT': str(free_port()), 'BENCH_REPORT': report, 'BENCH_PROBE': probe, 'PYTHONHASHSEED': '0'})
        if prepared:
            environ.update({'ANNOUNCEMENT_EMULATOR_BUNDLE': prepared.bundle, 'BENCH_PACKAGE': os.path.join(prepared.package, 'dist', 'index.mjs'), 'AE_PROFILE': os.path.join(probe, 'profile.jsonl')})
        command = ['node', os.path.join(work, 'node_modules', '@playwright', 'test', 'cli.js'), 'test', '--config', os.path.join(work, 'browser', 'playwright.config.mjs')]
        limit = made['tests'] * made['timeoutMs'] / 1000 + 60
        if within is not None: limit = min(limit, within)
        began = time.time()
        with open(log_path, 'w+', encoding='utf-8') as log:
            child = subprocess.Popen(command, cwd=os.path.join(work, 'browser'), env=environ, stdout=log, stderr=log, start_new_session=True)
            watch = Watch(child.pid, prepared.bundle if prepared else None)
            try:
                try: code = child.wait(timeout=limit)
                except subprocess.TimeoutExpired: raise sides.DidNotFinish(round(limit)) from None
                ended = time.time()
                while watch.alive() and time.time() - ended < GONE_LIMIT: time.sleep(0.01)
                gone, left = time.time(), watch.alive()
            finally:
                watch.stop()
                for pid in [child.pid, *watch.alive()]:
                    try: os.kill(pid, signal.SIGKILL)
                    except OSError: pass
            log.seek(0)
            output = log.read()
        if code:
            if 'Test timeout of' in output: raise sides.DidNotFinish(round(made['timeoutMs'] / 1000))
            raise sides.Failed(f'{case} ({environ["BENCH_FORM"]}): Playwright exited {code}:\n{output[-3000:]}')
        if not os.path.exists(report): raise sides.Failed(f'{case}: Playwright wrote no report:\n{output[-3000:]}')
        with open(report, encoding='utf-8') as f: timing = json.load(f)
        return summary_of(work, prepared, timing, watch, {'wall': ended - began, 'gone': gone, 'left': len(left)})


# ---- what a run left

def lines_of(path):
    if not os.path.exists(path): return []
    with open(path, encoding='utf-8') as f: return [json.loads(line) for line in f if line.endswith('\n')]      # a process ended in the middle of a line leaves half of one


def probed(folder, side):
    """What the probes of a run's processes wrote, put together, refused where a process loaded a file that is not the side's."""
    found = {'runtimes': [], 'unmatched': 0, 'latency': [], 'spoken': 0, 'depth': 0, 'sent': 0, 'bytes': 0, 'matching': 0.0, 'transport': 0.0, 'waited': [], 'missing': set(), 'loaded': {}}
    for path in glob.glob(os.path.join(folder, '*-*.jsonl')):
        totals, counted, spoke = {}, 0, []
        for row in lines_of(path):
            if 'spoke' in row:
                found['spoken'] += 1
                if row['latency'] is not None: spoke.append((row['spoke'], row['latency']))
                else: found['unmatched'] += 1
            if 'depth' in row: found['depth'] = max(found['depth'], row['depth'])
            if 'waited' in row: found['waited'].append(row['waited'])
            if 'sent' in row:
                found['sent'] += row['sent']; found['transport'] += row['transport']; counted = row['bytes']
            if 'missing' in row: found['missing'].add(row['missing'])
            if 'totals' in row:
                totals = row['totals']; found['loaded'].update(row['loaded'])
        if spoke: found['runtimes'].append(spoke)
        found['latency'] += spoke
        found['bytes'] += max(totals.get('bytes', 0), counted)
        for name in ('matching', 'transport'): found[name] += totals.get(name, 0.0)
    sides.check_loaded(side, {'loaded': found['loaded'], 'elsewhere': []})
    return found


def by_temperature(runtimes, ends):
    """The latencies of each runtime's first test (cold) and of its later ones (warm): a runtime is one worker's, and its first test is the first to end after its first prediction."""
    cold, warm = [], []
    for spoke in runtimes:
        first = min(at for at, _ in spoke)
        cold_until = min((end for end in ends if end >= first), default=first)
        for at, seconds in spoke: (cold if at <= cold_until else warm).append(seconds)
    return {'cold': cold, 'warm': warm}


def losses_of(run):
    """The losses a run's summary tells: its own totals where it has them (they are the sum over its workers already), else the sum of the workers'. A count that is not written is None, never zero."""
    workers = run.get('workers') or []
    def summed(name):
        values = [each.get(name) for each in workers]
        return None if not values or None in values else sum(values)
    return {name: run[name] if name in run else summed(name) for name in LOSSES}


def total(rows, name, scale=1.0):
    """The sum of `name` over `rows`, or None where there are no rows to sum or none of them says it."""
    values = [row[name] for row in rows if name in row]
    return sum(values) * scale if values else None


def run_json(work):
    with open(os.path.join(work, 'browser', 'test-results', 'announcement-emulator', 'run.json'), encoding='utf-8') as f: return json.load(f)


def summary_of(work, prepared, timing, watch, clock):
    tests = timing['tests']
    last = max(test['end'] for test in tests) / 1000
    summary = {'wall': clock['wall'], 'drain': timing['reportedAt'] / 1000 - last, 'shutdown': clock['gone'] - last, 'leftRunning': clock['left'], 'peakBytes': watch.peak['foresay'], 'peakAnonBytes': watch.anonymous or None, 'browserPeakBytes': watch.peak['browser'],
               'words': [[test['title'], test['words']] for test in sorted(tests, key=lambda test: test['title'])], 'failedTests': [test['title'] for test in tests if test['status'] != 'passed']}
    if prepared is None: return summary
    found, run = probed(os.path.join(work, 'probe'), prepared.side), run_json(work)
    reads = lines_of(os.path.join(work, 'probe', 'profile.jsonl'))
    cpu = watch.cpu_of_runtimes()
    workers = run.get('workers') or []
    swept = [{'sweepMs': sum(each['sweepMs'])} for each in workers if 'sweepMs' in each]
    losses = losses_of(run)
    summary.update({
        'latency': by_temperature(found['runtimes'], [test['end'] / 1000 for test in tests]), 'unmatched': found['unmatched'],
        'announcements': found['spoken'], 'cpuPerAnnouncement': None if cpu is None else cpu / max(found['spoken'], 1), 'transferBytes': found['bytes'], 'nodes': max((read.get('nodes', 0) for read in reads), default=None),
        'nodesSent': found['sent'], 'fallbacks': sum(read.get('how') == 'full' and read.get('reason') not in ('first', 'document') for read in reads) if reads else None, 'queueDepth': found['depth'], 'handlingDelay': found['waited'],
        'parts': {'capture': total(reads, 'fetchMs', 0.001), 'conversion': total(reads, 'convertMs', 0.001), 'transport': found['transport'], 'matching': found['matching'],
                  'speech': total(workers, 'speechMs', 0.001), 'sweeps': total(swept, 'sweepMs', 0.001), 'reporting': max(summary['drain'] - run['drainMs'] / 1000, 0.0) if 'drainMs' in run else None},
        'losses': losses, 'missing': sorted(found['missing'] | {f'the count {name}' for name, value in losses.items() if value is None})})
    return summary


def reporting_once(prepared, within=None):
    """The end of a run of a thousand tests through the side's reporter, with no browser."""
    with tempfile.TemporaryDirectory(prefix='benchmark-report-') as work:
        done = subprocess.run(['node', os.path.join(sides.HERE, 'report-load.mjs'), os.path.join(prepared.package, 'dist', 'reporter.mjs'), prepared.bundle, work, str(REPORTING_LOAD['tests']), str(REPORTING_LOAD['workers'])],
                              capture_output=True, text=True, env={**os.environ, 'GITHUB_STEP_SUMMARY': ''}, timeout=within)
        if done.returncode: return {'missing': [f'the side\'s reporter could not be driven: {done.stderr.strip()[-600:]}']}
        found = json.loads(done.stdout.strip().splitlines()[-1])
        return {'drain': found['seconds'], 'peakBytes': found['peakBytes'], 'reported': found['reported'], 'missing': []}


# ---- the pairs

def pair_of(case, made, both, order):
    """One pair of `case`: {form: [the run of each of `order`]}, the control once for both. `order` says which side goes first."""
    if case == REPORTING: return {'report': [reporting_once(both[side]) for side in order]}
    found = {CONTROL: run_once(case, made, None, CONTROL)}
    for form in FORMS: found[form] = [of_side(side, run_once, case, made, both[side], form) for side in order]
    return found


def one_run(case, made, prepared, form, within):
    """One run of `case` for the short comparison: one form, no control."""
    if case != REPORTING: return run_once(case, made, prepared, form, within)
    try: return reporting_once(prepared, within)
    except subprocess.TimeoutExpired: raise sides.DidNotFinish(round(within)) from None


def of_side(side, run, *args):
    """`run(*args)`, a run that does not finish saying which side's it was."""
    try: return run(*args)
    except sides.DidNotFinish as e:
        e.side = side
        raise


def runs(both, names, table, pairs, say, stop=None):
    """({case: [pair]}, {case: (which of `both` did not finish, why)}). `both` is [first, second]; which goes first changes from pair to pair. `stop(case, pairs so far)` ends a case early."""
    found, unfinished = {}, {}
    for case in names:
        found[case] = []
        for n in range(pairs):
            order = (0, 1) if n % 2 == 0 else (1, 0)
            began = time.monotonic()
            try: pair = pair_of(case, table[case], both, order)
            except sides.DidNotFinish as e:
                unfinished[case] = (getattr(e, 'side', None), f'{case} did not finish in {e.args[0]} s')
                break
            if n % 2: pair = {form: value if form == CONTROL else value[::-1] for form, value in pair.items()}
            found[case].append(pair)
            say(f'  {case}: pair {n + 1} of {pairs}, {time.monotonic() - began:.0f} s')
            if stop and n + 1 < pairs and stop(case, found[case]):
                say(f'  {case}: stopped, every judged figure is on one side of the noise floor in all {n + 1} pairs')
                break
    return found, unfinished


# ---- the figures

def statistic_p95(samples): return judge.percentile(samples, 0.95)


def value_of(run, *path):
    for name in path:
        run = None if run is None else run.get(name)
    return run


def listed(value): return value if isinstance(value, list) else [value]


def figure_of(name, pairs, path, unit, judged, statistic=None):
    """(the figure of one measure over the pairs, what cannot be compared). A measure a side does not give is never zero and never a pass."""
    samples = [tuple(value_of(run, *path) for run in pair) for pair in pairs]
    if any(value is None or value == [] for pair in samples for value in pair): return None, f'{name} is not comparable'
    samples = [tuple(listed(value) for value in pair) for pair in samples]
    if statistic is statistic_p95 and min(len(each) for pair in samples for each in pair) < judge.P95_SAMPLES: return None, None
    figure = judge.figure(name, samples, statistic or judge.statistics.median, unit)
    figure['judged'] = figure['judged'] and judged
    return figure, None


def measures():
    """(words, path in a run's summary, unit, judged, statistic) of what a run with Foresay gives."""
    latency = [(f' event to prediction, {words}, {temperature}', ('latency', temperature), 's', True, statistic)
               for temperature in ('cold', 'warm') for words, statistic in (('median', None), ('p95', statistic_p95))]
    return [*latency, (' CPU per announcement', ('cpuPerAnnouncement',), 's', True, None), (' peak memory of the process tree', ('peakBytes',), 'bytes', True, None),
            (' peak memory of Chromium', ('browserPeakBytes',), 'bytes', False, None), (' Playwright wall time', ('wall',), 's', True, None), (' last test to finished reports', ('drain',), 's', True, None),
            (' last test to the last process gone', ('shutdown',), 's', True, None), (' browser transfer', ('transferBytes',), 'bytes', True, None), (' nodes sent to the runtime', ('nodesSent',), 'count', False, None),
            (' full reads fallen back to', ('fallbacks',), 'count', False, None), (' predictions with no event to time them from', ('unmatched',), 'count', False, None), (' deepest queue', ('queueDepth',), 'count', False, None), (' arrival to handling', ('handlingDelay',), 's', False, None),
            *((f' part: {part}', ('parts', part), 's', False, None) for part in PARTS)]


def figures_of(found):
    """(the figures of `runs`' pairs, what cannot be compared)."""
    figures, missing = [], []

    def add(*args):
        figure, lacking = figure_of(*args)
        if figure: figures.append(figure)
        if lacking: missing.append(lacking)
    for case, pairs in found.items():
        if not pairs: continue
        if case == REPORTING:
            reports = [pair['report'] for pair in pairs]
            add(f'{case} end of run in the reporter', reports, ('drain',), 's', True)
            add(f'{case} peak memory of the reporter', reports, ('peakBytes',), 'bytes', True)
            continue
        for form in FORMS:
            name = f'{case} {form}'
            for words, path, unit, judged, statistic in measures(): add(f'{name}{words}', [pair[form] for pair in pairs], path, unit, judged, statistic)
            for side, words in enumerate(('base', 'candidate')):
                add(f'{case} {form} Playwright overhead of the {words} (against the control)', [({'wall': pair[CONTROL]['wall']}, pair[form][side]) for pair in pairs], ('wall',), 's', False)
    return figures, sorted(set(missing))


def decided(floor):
    """`stop` for `runs`."""
    def stop(case, pairs):
        return len(pairs) >= TAKE_WITH_FEWER and judge.settled(figures_of({case: pairs})[0], floor)
    return stop


# ---- the words, the losses and the node counts

def runs_of(found, case, form, side): return [pair[form][side] for pair in found.get(case, [])]


def spoken(run): return json.dumps(run['words'])


def compared(base_runs, candidate_runs, name):
    """(differences, undecided, varied) between what two sides predicted and lost in one case and form. A live run is not a replay: where the base's own runs differ, its words are no measure of the candidate's."""
    differences, undecided, varied = [], [], []
    words = {spoken(run) for run in base_runs}
    if len(words) > 1: varied.append(f'{name}: the base\'s own {len(base_runs)} runs gave {len(words)} different predictions')
    others = [run for run in candidate_runs if spoken(run) not in words]
    if others and len(words) == 1:
        was, now = json.loads(next(iter(words))), others[0]['words']
        changed = [title for (title, before), (_, after) in zip(was, now) if before != after]
        differences.append(f'{name}: the predicted words, or the test they belong to, differ from the base\'s in {changed or "the tests run"}, in {len(others)} of {len(candidate_runs)} runs')
    elif others and len(others) == len(candidate_runs): undecided.append(f'{name}: the predictions vary from run to run, and none of the candidate\'s is one of the base\'s')
    elif others: varied.append(f'{name}: {len(others)} of {len(candidate_runs)} runs of the candidate gave predictions no run of the base gave')
    for loss in LOSSES:
        counted = [[run['losses'][loss] for run in side] for side in (base_runs, candidate_runs)]
        if any(value is None for side in counted for value in side): undecided.append(f'{name}: {loss} is not comparable')
        elif max(counted[1]) > max(counted[0]): differences.append(f'{name}: {loss} {max(counted[0])} -> {max(counted[1])}')
    before, after = max(len(run['failedTests']) for run in base_runs), max(len(run['failedTests']) for run in candidate_runs)
    if after != before: differences.append(f'{name}: failed tests {before} -> {after}')
    return differences, undecided, varied


def words_between(same, timed):
    """(differences, undecided, varied) over every case: `same` is the base against itself, `timed` the base against the candidate."""
    differences, undecided, varied = [], [], []
    for case, pairs in timed.items():
        if not pairs: continue
        if case == REPORTING:
            before, after = ({pair['report'][side].get('reported') for pair in pairs} for side in (0, 1))
            if before != after: differences.append(f'{case}: reports with their predictions {sorted(before, key=str)} -> {sorted(after, key=str)}')
            elif before != {REPORTING_LOAD['tests']}: undecided.append(f'{case}: {sorted(before, key=str)} of {REPORTING_LOAD["tests"]} reports held their predictions')
            continue
        for form in FORMS:
            base = runs_of(same, case, form, 0) + runs_of(same, case, form, 1) + runs_of(timed, case, form, 0)
            for found, more in zip((differences, undecided, varied), compared(base, runs_of(timed, case, form, 1), f'{case} {form}')): found.extend(more)
    return differences, undecided, varied


def node_counts(timed):
    return {case: max(run.get('nodes', 0) for form in FORMS for pair in pairs for run in pair[form]) for case, pairs in timed.items() if pairs and case != REPORTING}


def missing_names(timed):
    names = {(case, name) for case, pairs in timed.items() for pair in pairs for form, value in pair.items() if form != CONTROL for run in value for name in run.get('missing', ())}
    return [f'{case}: {name} is not there to be measured, so what it feeds is not comparable' for case, name in sorted(names)]
