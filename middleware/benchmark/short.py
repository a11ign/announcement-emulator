"""The short comparison (A11-1231), the default of compare.py: an answer within `--minutes`, on a busy host.

Each pair runs the base and the candidate once (replay_driver.py `once`), at the same moment where there are two jobs, so that both meet the same load; a case ends as soon as its processor time and memory are clear. Every figure is
judged by its own pairs (judge.py). The base is not run against itself. Nothing starts that the remaining time does not hold, every run is ended at the clock, and what was not measured is listed by name. `say` tells each finished
pair at once, and `save` writes what is found so far."""
import concurrent.futures, os, statistics, tempfile, time

import browser, judge, kept_base, sides
from bundle_store import hashes_under, tree_hash      # on the path `sides` added

MINUTES = 10
MOST_PAIRS = 5
CASES = ('form-100', 'mixed-1000')      # smallest first
LIVE_CASE = 'form-100'      # the browser half's, where no case is named
HEADROOM = 1.2      # a run is started only where the remaining time holds the last one of its kind and a fifth more
WRITING = 5      # seconds of the clock kept for the writing of the result
HUNG = 3      # a candidate's run that was ended after this many times the base's did not finish; one ended sooner was only out of time
BASE, CANDIDATE = 0, 1
NAMES = ('base', 'candidate')


class Clock:
    def __init__(self, minutes, now=time.monotonic):
        self.now, self.began, self.seconds = now, now(), minutes * 60

    def spent(self): return self.now() - self.began

    def left(self): return self.seconds - WRITING - self.spent()


def jobs_of(asked, environ=os.environ):
    """How many runs may be under way at once: never more than the host's budget gave, and one where nothing says."""
    given = environ.get('ATOMAUT_BUDGET_JOBS')
    if given: return max(1, min(int(given), asked or int(given)))
    return max(1, asked or 1)


def chosen_cases(args, committed, heavy, table):
    """{replay, heavy, browser, table} as compare.chosen_cases gives it. The browser half and the large cases run only when asked for."""
    named = args.case or []
    unknown = [case for case in named if case not in {*committed, *heavy, *table}]
    if unknown: raise sides.Failed(f'no such case: {", ".join(unknown)}; there are {", ".join(sorted({*committed, *heavy, *table}))}')
    replayed = [case for case in (*committed, *heavy) if case in (named or CASES)]
    live = []
    if args.only == 'memory':
        if args.half == 'browser' or set(named) - set(replayed): raise sides.Failed('--only memory measures the replay half alone, of its cases')
    elif args.half == 'browser':
        replayed, live = [], [case for case in table if case in (named or [LIVE_CASE])]
    elif not args.half:
        live = [case for case in table if case in named and case not in replayed]
    if not (replayed or live): raise sides.Failed('nothing to measure: no case asked for is in the half asked for')
    return {'replay': [case for case in replayed if case in committed], 'heavy': [case for case in replayed if case in heavy], 'browser': live, 'table': table}


# ---- one comparison under way

class Comparison:
    def __init__(self, args, both, clock, say, save, accepted, processor):
        self.args, self.both, self.clock, self.say, self.save = args, both, clock, say, save
        self.jobs, self.anonymous = jobs_of(args.jobs), sides.gives_anonymous()
        self.store = kept_base.Store(fresh=args.fresh)
        self.self_runs = kept_base.SelfRuns(processor)
        self.history = self.self_runs.read()
        self.processor, self.layouts, self.tool = processor, {}, None
        self.figures, self.counted, self.compared = {}, ({}, {}), set()
        self.pending, self.skipped, self.seconds = [], [], {}      # `seconds`: the base's last run of each case
        self.found = {'accepted': accepted, 'limits': [], 'differences': [], 'incomparable': [], 'varied': [], 'nodes': {}, 'hung': [], 'pairsRun': {}, 'kept': [], 'raised': {}}

    # what is found

    def publish(self):
        """What is found so far, as `result.json` holds it. What is still to be measured is named as not measured, so that a run ended from outside does not read as a pass."""
        figures = [each for found in self.figures.values() for each in found]
        not_measured = [*self.skipped, *(f'{item}: not measured' for item in self.pending)]
        few = [f'{each["figure"]}: past its least difference in all {len(each["pairs"])} pairs, which are too few to say' for each in figures if judge.short_of_pairs(each)]
        not_measured += few
        undecided = [*self.found['incomparable'], *not_measured]
        cases = {case for case, _ in self.cases}
        same = 'no' if self.found['differences'] else 'yes' if cases <= self.compared else 'not measured'
        self.save({**self.found, 'figures': figures, 'notMeasured': not_measured, 'undecided': undecided, 'noiseFloor': None, 'sameAsBase': same,
                   'counts': {'base': self.counted[BASE], 'candidate': self.counted[CANDIDATE]}, 'seconds': round(self.clock.spent()),
                   'exit': judge.short_status(self.found['limits'], undecided, figures, self.found['hung'])})

    def words(self, case, was, now, mark=''):
        self.compared.add(case)
        self.found['differences'] += [line for line in judge.words(f'{case}{mark}', was, now) if line not in self.found['differences']]

    # one code against itself

    def judged(self, name, kind, pairs, statistic, unit, alternated=False):
        """A figure judged, with the least difference that the runs of one code against itself have raised it to."""
        floor = 0.0
        for each in self.history:
            if (each['figure'], each['alternated']) != (name, alternated): continue
            raised = judge.raised_by(kind, each['pairs'], alternated)
            if raised > floor: floor, when = raised, each['when']
        if floor > judge.bar_of(kind, alternated)[0]: self.found['raised'][name] = f'{floor:.0%}, as one code against itself was told better or worse on {when}'
        return judge.judged_figure(name, kind, pairs, statistic, unit, alternated, floor)

    def one_code(self, browser_half):
        """Whether the two sides are the same code. The browser half also builds the package, which the hash of a side does not hold: only one clean commit is the same there."""
        base, candidate = (self.both[name] for name in NAMES)
        if browser_half: return bool(base.commit) and base.commit == candidate.commit and not base.commit.endswith('+changes')
        return (base.hashes, base.layout) == (candidate.hashes, candidate.layout)

    def keep_if_one_code(self, key, browser_half=False):
        if self.one_code(browser_half) and key in self.figures: self.self_runs.add(self.figures[key])

    # the runs

    def run(self, mode, side, case, inputs):
        """(the run, its seconds). Ended at the clock."""
        left = self.clock.left()
        if left <= 0: raise sides.DidNotFinish(0)
        began = self.clock.now()
        found = sides.drive(mode, self.both[NAMES[side]], [case], inputs, left)
        return found, self.clock.now() - began

    def attempt(self, mode, side, case, inputs):
        """`run`, with the DidNotFinish that ended it as what it gives, so that a run beside it is still read."""
        try: return self.run(mode, side, case, inputs)
        except sides.DidNotFinish as e: return e

    def both_runs(self, mode, case, inputs, order, side_by_side):
        """{side: (the run, its seconds) or the DidNotFinish that ended it} of the sides of `order`."""
        def one(side): return self.attempt(mode, side, case, inputs)
        if side_by_side and len(order) > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(order)) as pool: return dict(zip(order, pool.map(one, order)))
        found = {}
        for side in order:
            found[side] = one(side)
            if isinstance(found[side], sides.DidNotFinish): break
        return found

    def ended(self, what, found, earlier_seconds):
        """Says why a run did not finish: the candidate alone does not, or the time ran out. `earlier_seconds`: what the base took before, where it was not run with this one."""
        base = found.get(BASE)
        base_seconds = base[1] if isinstance(base, tuple) else earlier_seconds
        late = [side for side, each in found.items() if isinstance(each, sides.DidNotFinish)]
        limit = found[late[0]].args[0]
        own = getattr(found[late[0]], 'own', False)      # a run that reached its case's own limit, and not the clock
        if late == [CANDIDATE] and base_seconds is not None and (own or limit >= HUNG * base_seconds): self.found['hung'].append(f'{what}: only the candidate did not finish, in {limit:.0f} s')
        else: self.skipped.append(f'{what}: the time ran out during a run of the {" and the ".join(NAMES[side] for side in late)}')

    # the kept base

    def key(self, kind, case, inputs):
        side = self.both['base']
        if side.layout not in self.layouts: self.layouts[side.layout] = kept_base.layout_hash(side.layout)
        if self.tool is None: self.tool = tree_hash({path: digest for path, digest in hashes_under(sides.HERE).items() if path.endswith('.py') and not path.startswith('test_')})
        files = {name: digest for name, digest in hashes_under(inputs).items() if name.startswith(f'{case}.')}
        return kept_base.key_of(kind=kind, case=case, tree=tree_hash(side.hashes), bundle=self.layouts[side.layout], inputs=files, tool=self.tool, processor=self.processor,
                                memory=[sides.memory_method(), self.anonymous])

    def kept(self, kind, case, inputs, what):
        entry = self.store.read(self.key(kind, case, inputs))
        if entry is None: return None
        self.found['kept'].append(f'{case}: {what} of the base, measured {entry["when"]}')
        return entry['value']

    # the counts

    def counts(self, case, inputs):
        was = self.kept(kept_base.COUNTS, case, inputs, 'the counts')
        order = (CANDIDATE,) if was else (BASE, CANDIDATE)
        found = self.both_runs('count', case, inputs, order, self.jobs > 1)
        if any(isinstance(each, sides.DidNotFinish) for each in found.values()):
            self.ended(f'{case} counts', found, was and was['seconds'])
            return
        if was is None:
            was = {'stages': found[BASE][0]['cases'][case], 'seconds': found[BASE][1]}
            self.store.write(self.key(kept_base.COUNTS, case, inputs), was)
        was = was['stages']
        now = found[CANDIDATE][0]['cases'][case]
        if 'answer' in was['replay'] and 'answer' in now['replay']: self.words(case, was['replay']['answer'], now['replay']['answer'])
        for side, stages in ((BASE, was), (CANDIDATE, now)):
            self.counted[side][case] = {stage: {name: value for name, value in each.items() if name != 'answer'} for stage, each in stages.items()}
        rows, missing = judge.limits(*self.counted, self.found['accepted'])
        self.found['limits'] = rows
        self.found['incomparable'] += [line for line in missing if line not in self.found['incomparable']]
        self.found['nodes'][case] = now['conversion'].get('nodes', 0)
        self.figures[case, 'counts'] = [judge.judged_figure(f'{case} {row["stage"]} {row["metric"]}', judge.COUNT, [([row['from']], [row['to']])], statistics.median, 'count')
                                        for row in rows if row['case'] == case and row['kind'] == 'base']

    # the pairs

    def pairs(self, what, case, one_pair, figures_of, together):
        """The pairs of one case, until its answer is clear, its most pairs are run, or the next does not fit. `one_pair(order)` gives {side: (run, seconds) or DidNotFinish}."""
        done, last = [], {}
        for n in range(self.args.pairs):
            if last and self.clock.left() < HEADROOM * (max if together else sum)(last.values()): break
            began = self.clock.now()
            found = one_pair((BASE, CANDIDATE) if n % 2 == 0 else (CANDIDATE, BASE))
            if any(isinstance(each, sides.DidNotFinish) for each in found.values()):
                self.ended(what, found, last.get(BASE))
                break
            last = {side: seconds for side, (_, seconds) in found.items()}
            self.seconds[case] = last[BASE]
            done.append((found[BASE][0], found[CANDIDATE][0]))
            figures = figures_of(done)
            if figures is None: break      # a side lacks what is measured: told as not comparable
            self.figures[case, what] = figures
            self.found['pairsRun'][what] = len(done)
            self.say(f'  {what}: pair {n + 1} of at most {self.args.pairs}, {self.clock.now() - began:.0f} s, {told_of(figures)}')
            self.publish()
            if judge.clear(figures):
                if n + 1 < self.args.pairs: self.say(f'  {what}: stopped, processor time and memory are clear after {n + 1} pairs')
                break
        if len(done) < judge.LEAST_PAIRS: self.skipped.append(f'{what}: {len(done)} pairs, and fewer than {judge.LEAST_PAIRS} tell nothing')
        return done

    def memory_of(self, run): return run['peakAnonBytes'] if self.anonymous else run['peakBytes']

    def replay_figures(self, case, done, together):
        lacking = [f'{case} replay is not comparable ({NAMES[side]}: {run["cases"][case]["replay"]["missing"]})' for pair in done for side, run in enumerate(pair) if 'missing' in run['cases'][case]['replay']]
        if lacking:
            self.found['incomparable'] += sorted(set(lacking))
            return None
        replays = [[run['cases'][case]['replay'] for run in pair] for pair in done]
        self.words(case, replays[-1][BASE]['answer'], replays[-1][CANDIDATE]['answer'], ' (with sweeps)')
        def cold(name): return [tuple(side['cold'][name] for side in pair) for pair in replays]
        figures = [self.judged(f'{case} processor time', judge.PROCESSOR, cold('cpu'), statistics.median, 's', alternated=not together),
                   self.judged(f'{case} peak memory', judge.MEMORY, [tuple([self.memory_of(run)] for run in pair) for pair in done], statistics.median, 'bytes'),
                   self.judged(f'{case} replay wall time', judge.WALL, cold('wall'), statistics.median, 's')]
        latency = cold('latency')
        fewest = min(len(samples) for pair in latency for samples in pair)
        if fewest: figures.append(self.judged(f'{case} event to prediction, median', judge.WALL, latency, statistics.median, 's'))
        if fewest >= judge.P95_SAMPLES: figures.append(self.judged(f'{case} event to prediction, p95', judge.WALL, latency, p95, 's'))
        return figures

    def replayed(self, case, inputs):
        self.counts(case, inputs)
        self.pending.remove(f'{case} counts')
        self.publish()
        together = self.jobs > 1 and self.anonymous      # without anonymous memory, a run beside another would change what each is said to hold
        what = f'{case} replay'
        done = self.pairs(what, case, lambda order: self.both_runs('once', case, inputs, order, together), lambda done: self.replay_figures(case, done, together), together)
        self.pending.remove(what)
        self.keep_if_one_code((case, what))
        if done and (case, what) in self.figures:
            self.store.write(self.key(kept_base.RUN, case, inputs), {'bytes': statistics.median(self.memory_of(pair[BASE]) for pair in done), 'answer': done[-1][BASE]['cases'][case]['replay']['answer'], 'seconds': self.seconds[case]})
        self.publish()

    # memory alone

    def memory_alone(self, inputs_of):
        """One run a case of the candidate, and of the base only where none is kept; the cases side by side, up to the jobs."""
        was = {case: self.kept(kept_base.RUN, case, inputs, 'peak memory and words') for case, inputs in inputs_of.items()}
        runs = [(case, side) for case in inputs_of for side in (BASE, CANDIDATE) if side == CANDIDATE or not was[case]]
        found = {case: {} for case in inputs_of}

        with concurrent.futures.ThreadPoolExecutor(max_workers=self.jobs if self.anonymous else 1) as pool:
            started = {pool.submit(self.attempt, 'once', side, case, inputs_of[case]): (case, side) for case, side in runs}
            for future in concurrent.futures.as_completed(started):
                case, side = started[future]
                found[case][side] = future.result()
                if len(found[case]) == (1 if was[case] else 2): self.one_of_memory(case, inputs_of[case], found[case], was[case])

    def one_of_memory(self, case, inputs, found, was):
        what = f'{case} memory'
        self.pending.remove(what)
        if any(isinstance(each, sides.DidNotFinish) for each in found.values()):
            self.ended(what, found, was and was['seconds'])
            return
        replays = {side: run['cases'][case]['replay'] for side, (run, _) in found.items()}
        lacking = [f'{case} replay is not comparable ({NAMES[side]}: {replay["missing"]})' for side, replay in replays.items() if 'missing' in replay]
        if lacking:
            self.found['incomparable'] += lacking
            return
        if not was:
            was = {'bytes': self.memory_of(found[BASE][0]), 'answer': replays[BASE]['answer'], 'seconds': found[BASE][1]}
            self.store.write(self.key(kept_base.RUN, case, inputs), was)
        now = self.memory_of(found[CANDIDATE][0])
        self.words(case, was['answer'], replays[CANDIDATE]['answer'], ' (with sweeps)')
        figure = self.judged(f'{case} peak memory', judge.MEMORY, [([was['bytes']], [now])], statistics.median, 'bytes')
        self.figures[case, what] = [figure]
        self.keep_if_one_code((case, what))
        self.say(f'  {what}: {told_of([figure])}')
        self.publish()

    # the browser half

    def live(self, cases, table):
        """One form, no control, one run at a time."""
        with tempfile.TemporaryDirectory(prefix='benchmark-prepared-') as work:
            ready = [browser.prepare(self.both[name], os.path.join(work, name)) for name in NAMES]
            for case in cases:
                what = f'{case} (browser)'
                done = self.pairs(what, case, lambda order: self.live_pair(case, table[case], ready, order), lambda done: self.live_figures(case, done), False)
                self.pending.remove(what)
                if done: self.live_words(case, done)
                self.keep_if_one_code((case, what), browser_half=True)
                self.publish()

    def live_pair(self, case, made, ready, order):
        found = {}
        for side in order:
            left, began = self.clock.left(), self.clock.now()
            try:
                if left <= 0: raise sides.DidNotFinish(0)
                found[side] = (browser.one_run(case, made, ready[side], self.args.form, left), self.clock.now() - began)
            except sides.DidNotFinish as e:
                e.own = bool(e.args[0]) and e.args[0] < left - 1
                found[side] = e
                break
        return found

    def live_figures(self, case, done):
        reporting = case == browser.REPORTING
        figures = []
        for words, path, kind, unit, statistic in (LIVE_REPORTING if reporting else LIVE):
            samples = [tuple(browser.value_of(run, *path) for run in pair) for pair in done]
            name = f'{case} {"" if reporting else self.args.form + " "}{words}'
            if any(value is None or value == [] for pair in samples for value in pair):
                if f'{name} is not comparable' not in self.found['incomparable']: self.found['incomparable'].append(f'{name} is not comparable')
                continue
            samples = [tuple(browser.listed(value) for value in pair) for pair in samples]
            if statistic is p95 and min(len(each) for pair in samples for each in pair) < judge.P95_SAMPLES: continue
            figures.append(self.judged(name, kind, samples, statistic, unit, alternated=True))      # one run at a time in this half
        return figures

    def live_words(self, case, done):
        base, candidate = ([pair[side] for pair in done] for side in (BASE, CANDIDATE))
        if case == browser.REPORTING:
            before, after = ({run.get('reported') for run in runs} for runs in (base, candidate))
            if before != after: self.found['differences'].append(f'{case}: reports with their predictions {sorted(before, key=str)} -> {sorted(after, key=str)}')
            elif before != {browser.REPORTING_LOAD['tests']}:
                self.found['incomparable'].append(f'{case}: {sorted(before, key=str)} of {browser.REPORTING_LOAD["tests"]} reports held their predictions')
                return
            self.compared.add(case)
            return
        differences, undecided, varied = browser.compared(base, candidate, f'{case} {self.args.form}')
        self.found['differences'] += differences
        self.found['incomparable'] += [*undecided, *browser.missing_names({case: [{self.args.form: pair} for pair in done]})]
        self.found['varied'] += varied
        self.found['nodes'][f'{case} (in the browser)'] = max(run.get('nodes') or 0 for run in base + candidate)
        self.compared.add(case)


def p95(samples): return judge.percentile(samples, 0.95)


LIVE = (('CPU per announcement', ('cpuPerAnnouncement',), judge.PROCESSOR, 's', statistics.median), ('peak memory', ('peakAnonBytes',), judge.MEMORY, 'bytes', statistics.median),
        *((f'event to prediction, {words}, {temperature}', ('latency', temperature), judge.WALL, 's', statistic) for temperature in ('cold', 'warm') for words, statistic in (('median', statistics.median), ('p95', p95))),
        ('Playwright wall time', ('wall',), judge.WALL, 's', statistics.median), ('last test to finished reports', ('drain',), judge.WALL, 's', statistics.median),
        ('last test to the last process gone', ('shutdown',), judge.WALL, 's', statistics.median), ('browser transfer', ('transferBytes',), judge.WALL, 'bytes', statistics.median))      # a live transfer differs by some 5% between runs of one code: no exact count
LIVE_REPORTING = (('end of run in the reporter', ('drain',), judge.WALL, 's', statistics.median), ('peak memory of the reporter', ('peakBytes',), judge.MEMORY, 'bytes', statistics.median))


def told_of(figures):
    """The ratios a finished pair's line tells: processor time and memory, the latest pair's."""
    return ', '.join(f'{words} x{each["pairs"][-1]:.3f}' for words, kind in (('processor', judge.PROCESSOR), ('memory', judge.MEMORY)) for each in figures if each['kind'] == kind)


def measure(args, both, chosen, say, save, clock, record, accepted, processor):
    """Runs the short comparison and hands `save` what is found, as it is found. `record(case)` records a heavy case's inputs with the base and gives their folder, or None."""
    run = Comparison(args, both, clock, say, save, accepted, processor)
    cases = [*chosen['replay'], *chosen['heavy']]
    run.cases = [(case, 'replay') for case in cases] + [(case, 'browser') for case in chosen['browser']]
    steps = ('memory',) if args.only == 'memory' else ('counts', 'replay')
    run.pending = [*(f'{case} {step}' for case in cases for step in steps), *(f'{case} (browser)' for case in chosen['browser'])]
    say(f'== the short comparison: {args.minutes:g} minutes, {run.jobs} at once')
    run.publish()

    def inputs_of(case):
        if case in chosen['replay']: return args.inputs
        folder = record(case) if clock.left() > 0 else None
        if folder is None:
            run.skipped.append(f'{case}: its inputs could not be recorded in the time left')
            run.pending = [item for item in run.pending if not item.startswith(f'{case} ')]
        return folder

    if args.only == 'memory':
        run.memory_alone({case: folder for case in cases if (folder := inputs_of(case))})
    else:
        for case in cases:
            folder = inputs_of(case)
            if folder: run.replayed(case, folder)
    if chosen['browser']: run.live(chosen['browser'], chosen['table'])
    run.publish()
