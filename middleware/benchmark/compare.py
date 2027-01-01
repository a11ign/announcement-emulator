"""Compares two revisions of Foresay over the same made inputs, with no browser and no live site (A11-1202):

    python3 middleware/benchmark/compare.py <base> [<candidate>] [--counts-only] [--case <name>]... [--pairs <n>] [--layout <folder>] [--base-layout <folder>] [--out <folder>]

<base> and <candidate> are each a commit or the folder of a checkout; the candidate is this checkout as it is now when it is not given. The tool is always this checkout's, whatever the sides hold. It writes
`result.json` and `result.md` into --out (default `middleware/test-results/benchmark`).

The counts (calls, nodes and bytes of each stage) are the same for the same input on a busy machine and a quiet one, and are held by ratios: to the base's, and at 2,000 nodes to those at 1,000. `--counts-only` stops there, which is
what a pull request's check runs. Without it the base is also run against itself, for the noise floor, and then the two sides in alternated pairs, for times and memory.

Exit status: 0 nothing slower, 1 something slower or a limit passed, 2 a side failed, 3 inconclusive."""
import argparse, concurrent.futures, json, os, platform, shutil, statistics, subprocess, sys, tempfile

import judge, report, sides
from bundle_store import hashes_under      # on the path `sides` added

DEFAULT_PAIRS = 7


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


def alternated(first, second, cases, args, say):
    """{case: [(the run of `first`, the run of `second`)]}. Each run is a process of one case, so that its cold figures are a first pass. Which side goes first changes from pair to pair, so that what drifts on the machine
    falls on both."""
    found = {case: [] for case in cases}
    for n in range(args.pairs):
        for case in cases:
            order = (first, second) if n % 2 == 0 else (second, first)
            runs = [sides.drive('time', side, [case], args.inputs) for side in order]
            found[case].append(tuple(runs if n % 2 == 0 else reversed(runs)))
        say(f'  pair {n + 1} of {args.pairs}')
    return found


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


def timed_comparison(args, both, cases, say):
    """What the times and the memory say, with the words the replays with sweeps gave: the same input gives the same records in every run, so one pair's are compared."""
    say('== the base against itself, for the noise floor')
    same, missing_same = figures_of(alternated(both['base'], both['base'], cases, args, say))
    floor = judge.noise_floor(same)
    say('== the base against the candidate')
    timed = alternated(both['base'], both['candidate'], cases, args, say)
    figures, missing = figures_of(timed)
    for each in figures: each['verdict'] = judge.verdict(each, floor)
    replays = [{case: timed[case][0][side]['cases'][case]['replay'] for case in cases} for side in (0, 1)]
    return {'figures': figures, 'noiseFloor': floor, 'differences': words_between(*replays, ' (with sweeps)'), 'undecided': sorted({*missing_same, *missing})}


def measure(args, both, cases, say):
    """What was found, as `result.json` holds it."""
    say('== counting each side twice')
    found = {'figures': [], 'noiseFloor': None, **counted_comparison(args, both, cases)}
    if not args.counts_only:
        timed = timed_comparison(args, both, cases, say)
        found.update({**timed, 'differences': found['differences'] + timed['differences'], 'undecided': found['undecided'] + timed['undecided']})
    return {**found, 'sameAsBase': 'no' if found['differences'] else 'yes', 'exit': judge.status(found['limits'], found['undecided'], found['figures'])}


def compare(args, say=print):
    layout = sides.find_layout(args.layout)
    layouts = {'base': sides.find_layout(args.base_layout) if args.base_layout else layout, 'candidate': layout}
    index = cases_of(args.inputs)
    cases = args.case or index['cases']
    unknown = [case for case in cases if case not in index['cases']]
    if unknown: raise sides.Failed(f'no such case: {", ".join(unknown)}; there are {", ".join(index["cases"])}')
    result = {'machine': machine(), 'settings': {'cases': cases, 'pairs': None if args.counts_only else args.pairs, 'workers': 1, 'hashSeed': 0, 'layouts': layouts, 'nvda': {name: sides.layout_nvda(path) for name, path in layouts.items()},
                                                 'baseLimit': judge.BASE_LIMIT, 'growthLimit': judge.GROWTH_LIMIT}, 'memoryMethod': sides.memory_method(), 'agreementWithNvda': 'not measured'}
    result['inputs'] = {'index': index, 'files': hashes_under(args.inputs)}
    node = subprocess.run(['node', '--version'], capture_output=True, text=True).stdout.strip() if shutil.which('node') else None
    result['versions'] = {'python': platform.python_version(), 'node': node, 'chromium': index['chromium']}
    with tempfile.TemporaryDirectory(prefix='benchmark-sides-') as work:
        both = {name: sides.export(spec, os.path.join(work, name), layouts[name]) for name, spec in (('base', args.base), ('candidate', args.candidate))}
        result['sides'] = {name: sides.identity(side) for name, side in both.items()}
        try: result.update(measure(args, both, cases, say))
        except sides.Failed as e: result.update({'failure': str(e), 'exit': judge.FAILED, 'sameAsBase': 'not measured'})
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
