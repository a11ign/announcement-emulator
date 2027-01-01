"""What the benchmark concludes from what was measured: the limits on the counts, the verdict on the times and the memory, and what differs in the words. Nothing here runs a side or reads a clock."""
import collections, difflib, json, random, statistics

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


def status(rows, undecided, figures, hung=()):
    """The exit status of the whole comparison: a slower figure, a limit passed or a case only the candidate does not finish is told before what could not be decided."""
    if hung or any(not row['passed'] for row in rows) or any(each['verdict'] == SLOWER for each in figures): return SOMETHING_SLOWER
    if undecided or any(each['verdict'] == INCONCLUSIVE for each in figures): return UNDECIDED
    return NOTHING_SLOWER
