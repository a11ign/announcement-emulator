"""What the benchmark concludes from what was measured: the limits on the counts, the verdict on the times and the memory, and what differs in the words. Nothing here runs a side or reads a clock."""
import collections, difflib, json, math, random, statistics

BASE_LIMIT = 1.25      # a count of the candidate over the base's (calibrated: results/performance/a11-1202/calibration.md)
GROWTH_LIMIT = 2.5      # a count at twice the nodes over the count at once: a stage that grows with the square of its page goes to about 4
GROWTH_PAIR = ('mixed-1000', 'mixed-2000')
SAME_GROWTH = 1.01      # a growth over the limit that is within this of the base's is the base's own
METRICS = ('calls', 'nodes', 'bytes')
NOT_WORTH_JUDGING = 0.005      # seconds: a time under this is reported and not judged, as it moves by more than any limit from one run to the next and would set the noise floor for every other figure
SAME_FLOOR = 0.05      # a figure is called the same only where the noise floor is this or less
P95_SAMPLES = 20
LEAST_PAIRS = 3      # pairs under which nothing is called slower, faster or the same: the interval of one or two pairs is narrow by accident (a revision against itself was called slower from one)
RESAMPLES, SEED = 10000, 1202
LOST = ('lostEvents', 'failedSweeps', 'skippedSweeps', 'lostSnapshots')
SLOWER, FASTER, SAME, INCONCLUSIVE, NOT_JUDGED = 'slower', 'faster', 'same', 'inconclusive', 'not judged'
NOTHING_SLOWER, SOMETHING_SLOWER, FAILED, UNDECIDED = 0, 1, 2, 3

# ---- the short comparison (A11-1231): each figure is judged by its own pairs and by no other figure's noise
BETTER, WORSE, NO_DIFFERENCE = 'better', 'worse', 'no difference that can be told'
MEMORY, PROCESSOR, WALL, COUNT = 'memory', 'processor', 'wall', 'count'      # the kinds of figure
# how far from 1 every pair must be (calibrated: results/performance/a11-1231/README.md); a wall time moves with the load of the host
LEAST_DIFFERENCE = {MEMORY: 0.02, PROCESSOR: 0.05, WALL: 0.25, COUNT: 0.01}
ONE_PAIR_OF_MEMORY = 0.05      # the Owner's rule (A11-1204): one pair of peak memory is enough where the halves differ by more than this
DECIDING = (MEMORY, PROCESSOR)      # the kinds a case may stop early on, and whose scatter can hide a change
SCATTER = 0.10
# what processor time needs to be better or worse where the halves ran one after the other: the load changes between them, and one code against itself was worse in all of three pairs by 18%, and in all of five by 5%
ALTERNATED_PAIRS, ALTERNATED_DIFFERENCE = 5, 0.08


# ---- the counts

def unsteady(first, second):
    """What two counts of one side did not agree on, as words."""
    return [f'{case} {stage}: two counts of one side differ' for case, stages in first.items() for stage, found in stages.items() if found != second[case][stage]]


def ratio_of(over, under): return over / under if under else float('inf') if over else 1.0


def limit_for(accepted, kind, case, stage, metric):
    """The limit of one comparison: the usual one, or what a pull request accepted for its case (accepted/<ticket>.json)."""
    usual = BASE_LIMIT if kind == 'base' else GROWTH_LIMIT
    named = [each['limit'] for each in accepted if (each.get('kind', 'base'), each['case'], each['stage'], each.get('metric', 'calls')) == (kind, case, stage, metric)]
    return max([usual, *named])


def compared(accepted, kind, case, stage, metric, over, under, at_least=0.0):
    """One row: a count over another, held to its limit."""
    ratio = ratio_of(over, under)
    limit = max(limit_for(accepted, kind, case, stage, metric), at_least)
    return {'kind': kind, 'case': case, 'stage': stage, 'metric': metric, 'from': under, 'to': over, 'ratio': round(ratio, 3), 'limit': limit, 'passed': ratio <= limit}


def against_base(base, candidate, accepted):
    """(each count of the candidate over the base's, what cannot be compared). A stage that a side lacks is never a pass."""
    rows, missing = [], []
    for case, stages in candidate.items():
        for stage, found in stages.items():
            was = base[case][stage]      # a side that lacks a name the driver calls is never a pass: the driver comes from the candidate, and must call what each side has
            lacking = [f'{name}: {each["missing"]}' for name, each in (('base', was), ('candidate', found)) if 'missing' in each]
            if lacking: missing.append(f'{case} {stage} is not comparable ({"; ".join(lacking)})'); continue
            rows += [compared(accepted, 'base', case, stage, metric, found[metric], was[metric]) for metric in METRICS if metric in found]
    return rows, missing


def growth(base, candidate, accepted):
    """Each count of the larger page of `GROWTH_PAIR` over the smaller's."""
    small, large = GROWTH_PAIR
    if small not in candidate or large not in candidate: return []
    rows = []
    for stage, found in candidate[large].items():
        for metric in METRICS:
            if metric not in found or metric not in candidate[small][stage]: continue
            before = [base[case][stage].get(metric) for case in (small, large)]
            grown = round(ratio_of(before[1], before[0]) * SAME_GROWTH, 3) if None not in before else 0.0      # a growth the base already has, accepted by an earlier change, is not this change's
            rows.append(compared(accepted, 'growth', large, stage, metric, found[metric], candidate[small][stage][metric], grown))
    return rows


def limits(base, candidate, accepted=()):
    """(each comparison of counts with its limit, what cannot be compared)."""
    rows, missing = against_base(base, candidate, accepted)
    return rows + growth(base, candidate, accepted), missing


# ---- the words

def lines_of(answer): return [json.dumps(record, sort_keys=True) for record in answer['records']]


def kinds(lines): return dict(sorted(collections.Counter(json.loads(line).get('kind') for line in lines).items()))


def words(case, was, now):
    """What differs between what two sides predicted for one case, compared exactly and never as a ratio; empty where nothing does."""
    found = []
    before, after = lines_of(was), lines_of(now)
    missing, extra = collections.Counter(before) - collections.Counter(after), collections.Counter(after) - collections.Counter(before)
    if missing: found.append(f'{case}: records missing {kinds(missing.elements())}')
    if extra: found.append(f'{case}: records added {kinds(extra.elements())}')
    if not missing and not extra and before != after: found.append(f'{case}: the same records in another order')
    for name in sorted({*was['stats'], *now['stats']}):
        one, two = was['stats'].get(name), now['stats'].get(name)
        if one != two: found.append(f'{case}: {name} {one} -> {two}' if name in LOST else f'{case}: the total `{name}` differs')
    if before != after:
        changed = [line for line in difflib.unified_diff(before, after, lineterm='', n=0) if line[:1] in '+-' and line[:3] not in ('+++', '---')]
        found.extend(f'  {line[:200]}' for line in changed[:6])
    return found


# ---- the times and the memory

def percentile(samples, share):
    ordered = sorted(samples)
    at = share * (len(ordered) - 1)
    low = int(at)
    return ordered[low] + (ordered[min(low + 1, len(ordered) - 1)] - ordered[low]) * (at - low)


def interval(ratios):
    """The 95% bootstrap interval of the median of the pairs' ratios, the same for the same ratios."""
    pick = random.Random(SEED)
    medians = [statistics.median(pick.choices(ratios, k=len(ratios))) for _ in range(RESAMPLES)]
    return percentile(medians, 0.025), percentile(medians, 0.975)


def ratios_of(pairs, value):
    """The ratio, second side over first, of each pair of runs; a run's figure is `value` of its samples."""
    return [value(two) / value(one) if value(one) else 1.0 for one, two in pairs]


def described(pairs, side):
    samples = [sample for pair in pairs for sample in pair[side]]
    return {'samples': samples, 'count': len(samples), 'median': statistics.median(samples), 'p95': percentile(samples, 0.95) if len(samples) >= P95_SAMPLES else None}


def figure(name, pairs, statistic, unit):
    """One figure of the pairs: `pairs` is [(the base run's samples, the candidate run's)]. `statistic` is what a run's samples come to."""
    ratios = ratios_of(pairs, statistic)
    low, high = interval(ratios)
    base = described(pairs, 0)
    return {'figure': name, 'unit': unit, 'pairs': ratios, 'ratio': statistics.median(ratios), 'interval': [low, high], 'base': base, 'candidate': described(pairs, 1),
            'judged': not (unit == 's' and base['median'] < NOT_WORTH_JUDGING)}


def noise_floor(self_figures):
    """The furthest from 1 that any judged figure's interval reaches when the base is run against itself."""
    return max((abs(end - 1) for each in self_figures if each['judged'] for end in each['interval']), default=0.0)


def verdict(each, floor):
    low, high = each['interval']
    if not each['judged']: return NOT_JUDGED
    if len(each['pairs']) < LEAST_PAIRS: return INCONCLUSIVE
    if low > 1 + floor: return SLOWER
    if high < 1 - floor: return FASTER
    if floor <= SAME_FLOOR and low >= 1 - floor and high <= 1 + floor: return SAME
    return INCONCLUSIVE


def settled(figures, floor):
    """Whether every judged figure is past the noise floor, on one side of it, in every pair so far: what lets a heavy case stop early."""
    judged = [each for each in figures if each['judged']]
    return bool(judged) and all(all(ratio > 1 + floor for ratio in each['pairs']) or all(ratio < 1 - floor for ratio in each['pairs']) for each in judged)


def bar_of(kind, alternated):
    """(the least difference, the pairs needed) of a figure; `alternated`: the halves of its pairs ran one after the other."""
    return (ALTERNATED_DIFFERENCE, ALTERNATED_PAIRS) if alternated and kind == PROCESSOR else (LEAST_DIFFERENCE[kind], LEAST_PAIRS)


def side_of(ratio, least): return WORSE if ratio > 1 + least else BETTER if ratio < 1 - least else NO_DIFFERENCE


def sides_of(ratios, least): return {side_of(ratio, least) for ratio in ratios}


def told(kind, ratios, alternated=False, floor=0.0):
    """`better` or `worse` where every pair is past the figure's least difference on that side; else no difference that can be told. A count is exact, so one pair is enough. `floor`: what a base-against-base run raised the difference to."""
    least, needed = bar_of(kind, alternated)
    least = max(least, floor)
    found = sides_of(ratios, least)
    if len(found) != 1: return NO_DIFFERENCE
    if kind == COUNT or len(ratios) >= needed: return found.pop()
    if kind == MEMORY and all(abs(ratio - 1) > max(ONE_PAIR_OF_MEMORY, floor) for ratio in ratios): return found.pop()
    return NO_DIFFERENCE


def raised_by(kind, ratios, alternated=False):
    """What one code against itself raises a figure's least difference to: where it was told better or worse, which is false, the whole percent that the nearest of its pairs does not pass; else 0."""
    if kind == COUNT or told(kind, ratios, alternated) == NO_DIFFERENCE: return 0.0
    return math.ceil(min(abs(ratio - 1) for ratio in ratios) * 100) / 100


def judged_figure(name, kind, pairs, statistic, unit, alternated=False, floor=0.0):
    """One figure of the short comparison: `pairs` is [(the base run's samples, the candidate run's)]."""
    ratios = ratios_of(pairs, statistic)
    base = described(pairs, 0)
    judged = not (unit == 's' and base['median'] < NOT_WORTH_JUDGING)
    return {'figure': name, 'kind': kind, 'unit': unit, 'pairs': ratios, 'ratio': statistics.median(ratios), 'spread': [min(ratios), max(ratios)], 'base': base, 'candidate': described(pairs, 1),
            'values': [statistics.median(statistic(pair[side]) for pair in pairs) for side in (0, 1)],      # what each side's runs come to by the figure's own statistic
            'judged': judged, 'alternated': alternated, 'least': max(bar_of(kind, alternated)[0], floor), 'verdict': told(kind, ratios, alternated, floor) if judged else NO_DIFFERENCE}


def clear(figures):
    """Whether a case may stop: every figure that decides has three pairs or more, all within its least difference, or all past it on one side and enough of them to say so."""
    deciding = [each for each in figures if each['kind'] in DECIDING and each['judged']]
    return bool(deciding) and all(len(each['pairs']) >= LEAST_PAIRS and sides_of(each['pairs'], each['least']) == {each['verdict']} for each in deciding)


def scattered(figure):
    """Whether the pairs are so far apart on both sides of 1 that a real change could hide between them."""
    low, high = figure['spread']
    return figure['kind'] in DECIDING and low < 1 - SCATTER and high > 1 + SCATTER


def short_of_pairs(figure):
    """Whether processor time is past its least difference on one side in every pair, and the pairs are too few to say so: a real change could hide there."""
    return figure['kind'] == PROCESSOR and figure['judged'] and len(figure['pairs']) >= LEAST_PAIRS and figure['verdict'] == NO_DIFFERENCE and sides_of(figure['pairs'], figure['least']) in ({WORSE}, {BETTER})


def short_status(rows, undecided, figures, hung=()):
    """The exit status of a short comparison. A count that is worse but within its limit fails nothing."""
    worse = any(each['verdict'] == WORSE and each['kind'] != COUNT for each in figures)
    if hung or worse or any(not row['passed'] for row in rows): return SOMETHING_SLOWER
    if undecided or any(scattered(each) for each in figures): return UNDECIDED
    return NOTHING_SLOWER


def status(rows, undecided, figures, hung=()):
    """The exit status of the whole comparison: a slower figure, a limit passed or a case only the candidate does not finish is told before what could not be decided."""
    if hung or any(not row['passed'] for row in rows) or any(each['verdict'] == SLOWER for each in figures): return SOMETHING_SLOWER
    if undecided or any(each['verdict'] == INCONCLUSIVE for each in figures): return UNDECIDED
    return NOTHING_SLOWER
