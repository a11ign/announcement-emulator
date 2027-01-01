"""Compares two revisions of Foresay over the same made inputs and made pages, with no live site and no Windows machine (A11-1202):

    python3 middleware/benchmark/compare.py <base> [<candidate>] [--quick | --full] [--half replay|browser] [--counts-only] [--case <name>]... [--pairs <n>] [--layout <folder>] [--base-layout <folder>] [--out <folder>]

<base> and <candidate> are each a commit or the folder of a checkout; the candidate is this checkout as it is now when it is not given. The tool is always this checkout's, whatever the sides hold. It writes
`result.json` and `result.md` into --out (default `middleware/test-results/benchmark`).

The counts (calls, nodes and bytes of each stage) are the same for the same input on a busy machine and a quiet one, and are held by ratios: to the base's, and at 2,000 nodes to those at 1,000. `--counts-only` stops there, which is
what a pull request's check runs. Without it the base is also run against itself, for the noise floor, and then the two sides in alternated pairs, for times and memory: in the replay half (no browser), and in the browser
half (browser.py), on made pages in a real local Chromium. `--quick` (the default) runs the small cases; `--full` the heavy ones too, which takes hours.

Exit status: 0 nothing slower, 1 something slower or a limit passed, 2 a side failed, 3 inconclusive."""
import argparse, concurrent.futures, json, os, platform, shutil, statistics, subprocess, sys, tempfile, traceback

import browser, judge, report, sides
from bundle_store import hashes_under      # on the path `sides` added

DEFAULT_PAIRS = 7
HALVES = ('replay', 'browser')
HEAVY_REPLAY = {'nodes-10000': 900, 'nodes-100000': 1800}      # cases recorded by the base on the day, too large to commit: {case: seconds one run of it is given}
QUICK_LIMIT = 900      # seconds one run of a committed case is given
SETTLE_MS = {'nodes-10000': 4000, 'nodes-100000': 30000}      # what the runtime is given after each action while they are recorded


def cases_of(inputs):
    with open(os.path.join(inputs, 'index.json'), encoding='utf-8') as f: return json.load(f)


def machine():
    processor = platform.processor() or platform.machine()
    try:
        with open('/proc/cpuinfo', encoding='utf-8') as f: processor = next((line.split(':', 1)[1].strip() for line in f if line.startswith('model name')), processor)
    except OSError: pass
    return {'processor': processor, 'cores': os.sysconf('SC_NPROCESSORS_ONLN'), 'memoryBytes': os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES'), 'system': platform.platform(), 'load': [round(each, 2) for each in os.getloadavg()]}


def counts(both, cases, inputs):
    """Each side counted twice, the four runs side by side: a count does not move with the load."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        runs = {name: [pool.submit(sides.drive, 'count', side, cases, inputs) for _ in range(2)] for name, side in both.items()}
        return {name: [run.result()['cases'] for run in pair] for name, pair in runs.items()}


def alternated(first, second, cases, args, say, unfinished, stop=None, hung=None):
    """{case: [(the run of `first`, the run of `second`)]}. Each run is a process of one case, so that its cold figures are a first pass. Which side goes first changes from pair to pair, so that what drifts on the machine
    falls on both. A case that does not finish in its time is told in `unfinished`, and in `hung` where it was `second`'s run; `stop(case, pairs so far)` ends a heavy case early."""
    found = {case: [] for case in cases}
    for case, inputs in cases.items():
        for n in range(args.pairs):
            order = (first, second) if n % 2 == 0 else (second, first)
            runs, side = [], None
            try:
                for side in order: runs.append(sides.drive('time', side, [case], inputs, HEAVY_REPLAY.get(case, QUICK_LIMIT)))
            except sides.DidNotFinish as e:
                unfinished.append(f'{case} replay did not finish in {e.args[0]} s')
                if hung is not None and side is second: hung.append(f'{case} replay')
                break
            found[case].append(tuple(runs if n % 2 == 0 else reversed(runs)))
            say(f'  {case}: pair {n + 1} of {args.pairs}')
            if stop and case in HEAVY_REPLAY and stop(case, found[case]): break
    return {case: pairs for case, pairs in found.items() if pairs}


def recorded_by(side, cases, args, say, unfinished):
    """{case: the folder of its inputs} for the heavy cases, recorded once by `side` into --out and read by both sides."""
    found = {}
    for case in cases:
        into = os.path.join(os.path.abspath(args.out), 'recorded', case)
        say(f'== recording {case}, once, with the base')
        command = ['node', os.path.join(sides.HERE, 'make-inputs.mjs'), side.layout, '--tree', side.tree, '--out', into, '--case', case, '--settle', str(SETTLE_MS[case])]
        try: done = subprocess.run(command, capture_output=True, text=True, timeout=HEAVY_REPLAY[case])
        except subprocess.TimeoutExpired:
            unfinished.append(f'{case} replay could not be recorded in {HEAVY_REPLAY[case]} s')
            continue
        if done.returncode: raise sides.Failed(f'{case} could not be recorded: {done.stderr[-2000:]}')
        found[case] = into
    return found


def replay_stop(floor):
    def stop(case, pairs):
        if len(pairs) < browser.TAKE_WITH_FEWER: return False
        judged = [each for each in figures_of({case: pairs})[0] if each['judged']]
        return bool(judged) and all(all(ratio > 1 + floor for ratio in each['pairs']) or all(ratio < 1 - floor for ratio in each['pairs']) for each in judged)
    return stop


def samples_of(run, case, stage, temperature, measure):
    found = run['cases'][case][stage]
    if 'missing' in found: return None
    return found[temperature][measure] if measure else found[temperature]


def p95(samples): return judge.percentile(samples, 0.95)


WANTED = (('conversion', None, statistics.median, ''), ('transport', None, statistics.median, ''), ('replay', 'wall', statistics.median, ''), ('replay', 'latency', statistics.median, ' event to prediction, median'),
          ('replay', 'latency', p95, ' event to prediction, p95'), ('replay', 'cpuPerAnnouncement', statistics.median, ' CPU per announcement'))


def figures_of(timed):
    """(the figures of each case's pairs of timed runs, what one side cannot give)."""
    figures, missing = [], []
    for case, pairs in timed.items():
        for stage, measure, statistic, words in WANTED:
            for temperature in ('cold', 'warm'):
                name = f'{case} {stage}{words}, {temperature}'
                samples = [tuple(samples_of(run, case, stage, temperature, measure) for run in pair) for pair in pairs]
                if any(not one or not two for one, two in samples): missing.append(f'{name} is not comparable'); continue
                if statistic is p95 and min(len(each) for pair in samples for each in pair) < judge.P95_SAMPLES: continue      # no p95 of fewer
                figures.append(judge.figure(name, samples, statistic, 's'))
        figures.append(judge.figure(f'{case} peak memory of the process tree', [([one['peakBytes']], [two['peakBytes']]) for one, two in pairs], statistics.median, 'bytes'))
    return figures, missing


def words_of(found): return found.get('answer')


def words_between(base, candidate, mark=''):
    """What differs between two sides' predictions of each case, `base` and `candidate` being {case: its replay}."""
    return [line for case in base if words_of(base[case]) and words_of(candidate[case]) for line in judge.words(f'{case}{mark}', words_of(base[case]), words_of(candidate[case]))]


def counted_comparison(args, both, cases):
    """What the counts alone say."""
    counted = counts(both, cases, args.inputs)
    base, candidate = counted['base'][0], counted['candidate'][0]
    accepted = sides.accepted(args.base, args.candidate)
    unsteady = [*judge.unsteady(*counted['base']), *judge.unsteady(*counted['candidate'])]      # before the words are taken from the counts
    rows, missing = judge.limits(base, candidate, accepted)
    differences = words_between({case: base[case]['replay'] for case in cases}, {case: candidate[case]['replay'] for case in cases})
    for stages in (*base.values(), *candidate.values()):
        for found in stages.values(): found.pop('answer', None)      # the words are in `differences`
    return {'differences': differences, 'undecided': [*unsteady, *missing], 'limits': rows, 'accepted': accepted, 'counts': {'base': base, 'candidate': candidate}}


def timed_comparison(args, both, chosen, say):
    """What the times and the memory say, and what differs in the words the timed runs gave. Every case is run first with the base against itself, for the noise floor, and then with the base against the candidate."""
    unfinished = []
    replayed = {case: args.inputs for case in chosen['replay']}
    replayed.update(recorded_by(both['base'], chosen['heavy'], args, say, unfinished))
    live, table = chosen['browser'], chosen['table']
    with tempfile.TemporaryDirectory(prefix='benchmark-prepared-') as work:
        ready = {name: browser.prepare(side, os.path.join(work, name)) for name, side in both.items()} if live else {}
        say('== the base against itself, for the noise floor')
        same_replay = alternated(both['base'], both['base'], replayed, args, say, unfinished)
        same_live, stuck = browser.runs([ready.get('base')] * 2, live, table, args.pairs, say) if live else ({}, {})
        unfinished.extend(f'{line} (the base against itself)' for _, line in stuck.values())
        hung = []
        same_figures, missing_same = figures_of(same_replay)
        same_browser, missing_same_browser = browser.figures_of(same_live)
        floor = judge.noise_floor(same_figures + same_browser)
        say(f'== the base against the candidate (noise floor {floor:.3f})')
        timed = alternated(both['base'], both['candidate'], {case: inputs for case, inputs in replayed.items() if case in same_replay}, args, say, unfinished, replay_stop(floor), hung)
        able = [case for case in live if case not in stuck]
        seen, stuck = browser.runs([ready.get('base'), ready.get('candidate')], able, table, args.pairs, say, browser.decided(floor)) if able else ({}, {})
        unfinished.extend(line for _, line in stuck.values())
        hung.extend(case for case, (side, _) in stuck.items() if side == 1)
    figures, missing = figures_of(timed)
    browser_figures, browser_missing = browser.figures_of(seen)
    figures += browser_figures
    for each in figures: each['verdict'] = judge.verdict(each, floor)
    replays = [{case: timed[case][0][side]['cases'][case]['replay'] for case in timed} for side in (0, 1)]
    differences, undecided, varied = browser.words_between(same_live, seen)
    nodes = {**{case: found[0][0]['cases'][case]['conversion'].get('nodes', 0) for case, found in timed.items()}, **{f'{case} (in the browser)': count for case, count in browser.node_counts(seen).items()}}
    return {'figures': figures, 'noiseFloor': floor, 'hung': hung, 'differences': words_between(*replays, ' (with sweeps)') + differences, 'varied': varied, 'nodes': nodes,
            'undecided': sorted({*missing_same, *missing, *missing_same_browser, *browser_missing, *browser.missing_names(seen), *undecided, *unfinished}),
            'pairsRun': {case: len(pairs) for case, pairs in [*timed.items(), *seen.items()]}}


def chosen_cases(args):
    """What is to be run: {replay: the committed cases, heavy: those recorded on the day, browser: the cases of real pages, table: what each of those is}."""
    index, table = cases_of(args.inputs), browser.cases()
    heavy = list(HEAVY_REPLAY) if args.full else []
    live = [case for case, made in table.items() if args.full or made['quick']]
    if args.case:
        known = {*index['cases'], *HEAVY_REPLAY, *table}
        unknown = [case for case in args.case if case not in known]
        if unknown: raise sides.Failed(f'no such case: {", ".join(unknown)}; there are {", ".join(sorted(known))}')
        heavy = [case for case in HEAVY_REPLAY if case in args.case]
        live = [case for case in table if case in args.case]
    replay = [case for case in index['cases'] if not args.case or case in args.case]
    if args.half == 'browser' or args.counts_only: replay, heavy = replay if args.counts_only else [], []
    if args.half == 'replay' or args.counts_only: live = []
    if not (replay or heavy or live): raise sides.Failed('nothing to measure: no case asked for is in the half asked for')
    return {'replay': replay, 'heavy': heavy, 'browser': live, 'table': table}


def measure(args, both, chosen, say):
    """What was found, as `result.json` holds it."""
    found = {'figures': [], 'noiseFloor': None, 'differences': [], 'undecided': [], 'limits': [], 'accepted': [], 'counts': {}}
    if chosen['replay']:
        say('== counting each side twice')
        found.update(counted_comparison(args, both, chosen['replay']))
    if not args.counts_only:
        timed = timed_comparison(args, both, chosen, say)
        found.update({**timed, 'differences': found['differences'] + timed['differences'], 'undecided': found['undecided'] + timed['undecided']})
    return {**found, 'sameAsBase': 'no' if found['differences'] else 'yes', 'exit': judge.status(found['limits'], found['undecided'], found['figures'], found.get('hung', []))}


def compare(args, say=print):
    layout = sides.find_layout(args.layout)
    layouts = {'base': sides.find_layout(args.base_layout) if args.base_layout else layout, 'candidate': layout}
    index = cases_of(args.inputs)
    chosen = chosen_cases(args) if not args.counts_only else {'replay': args.case or index['cases'], 'heavy': [], 'browser': [], 'table': {}}
    unknown = [case for case in chosen['replay'] if case not in index['cases']]
    if unknown: raise sides.Failed(f'no such case: {", ".join(unknown)}; there are {", ".join(index["cases"])}')
    result = {'machine': machine(), 'settings': {'cases': [*chosen['replay'], *chosen['heavy']], 'browserCases': {case: chosen['table'][case] for case in chosen['browser']}, 'suite': 'full' if args.full else 'quick', 'half': args.half,
                                                 'pairs': None if args.counts_only else args.pairs, 'hashSeed': 0, 'layouts': layouts, 'nvda': {name: sides.layout_nvda(path) for name, path in layouts.items()},
                                                 'baseLimit': judge.BASE_LIMIT, 'growthLimit': judge.GROWTH_LIMIT}, 'memoryMethod': sides.memory_method(), 'agreementWithNvda': 'not measured'}
    result['inputs'] = {'index': index, 'files': hashes_under(args.inputs)}
    node = subprocess.run(['node', '--version'], capture_output=True, text=True).stdout.strip() if shutil.which('node') else None
    result['versions'] = {'python': platform.python_version(), 'node': node, 'chromium': index['chromium']}
    with tempfile.TemporaryDirectory(prefix='benchmark-sides-') as work:
        both = {name: sides.export(spec, os.path.join(work, name), layouts[name]) for name, spec in (('base', args.base), ('candidate', args.candidate))}
        result['sides'] = {name: sides.identity(side) for name, side in both.items()}
        try: result.update(measure(args, both, chosen, say))
        except Exception as e:      # whatever ends it, the exit status must not read as "something slower", and what was found so far is written
            failure = str(e) if isinstance(e, sides.Failed) else traceback.format_exc()[-3000:]
            result.update({'failure': failure, 'exit': judge.FAILED, 'sameAsBase': 'not measured'})
    recorded = os.path.join(os.path.abspath(args.out), 'recorded')
    if os.path.isdir(recorded): result['inputs']['recorded'] = hashes_under(recorded)
    return result


def write(result, out):
    os.makedirs(out, exist_ok=True)
    text = report.markdown(result)
    with open(os.path.join(out, 'result.json'), 'w', encoding='utf-8') as f: json.dump(result, f, indent=1)
    with open(os.path.join(out, 'result.md'), 'w', encoding='utf-8') as f: f.write(text)
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as f: f.write(text)
        if result['exit'] == judge.UNDECIDED: print('::warning::the benchmark is inconclusive, which is not a pass: see the summary')


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('base'); ap.add_argument('candidate', nargs='?', default=sides.REPO)
    ap.add_argument('--counts-only', action='store_true'); ap.add_argument('--case', action='append'); ap.add_argument('--pairs', type=int, default=DEFAULT_PAIRS)
    suite = ap.add_mutually_exclusive_group(); suite.add_argument('--quick', action='store_true', help='the small cases (the default)'); suite.add_argument('--full', action='store_true', help='the heavy cases too')
    ap.add_argument('--half', choices=HALVES, help='one half alone; both when not given')
    ap.add_argument('--layout'); ap.add_argument('--base-layout', help='the layout the base runs with, where the candidate moved NVDA\'s pin'); ap.add_argument('--inputs', default=sides.INPUTS); ap.add_argument('--out', default=os.path.join(sides.REPO, 'middleware', 'test-results', 'benchmark'))
    return ap


def main(argv):
    args = parser().parse_args(argv)
    args.inputs = os.path.abspath(args.inputs)
    try: result = compare(args, say=lambda line: print(line, flush=True))
    except sides.Failed as e:
        print(f'compare: {e}', file=sys.stderr)
        return judge.FAILED
    write(result, os.path.abspath(args.out))
    print(f"{report.NAMES[result['exit']]}: {os.path.join(os.path.abspath(args.out), 'result.md')}")
    return result['exit']


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
