"""A11-798: the exam's 95% interval, by resampling pages.

    python3 exam_interval.py <page-counts.json> [--resamples 10000] [--seed 20261221]

`page-counts.json` is `{page: {"units": n, "agreed": n}}`, one entry for each page compared. Each resample draws as many pages as there are, with replacement; its figure is the agreed units over all the units
of the pages drawn; the interval runs from the 2.5th to the 97.5th percentile of the figures. With a fixed seed anyone can recompute it from the committed counts."""
import argparse, json, random, sys

RESAMPLES, SEED = 10000, 20261221


def figure(counts):
    units = sum(c['units'] for c in counts)
    return sum(c['agreed'] for c in counts) / units if units else None


def percentile(sorted_values, share):
    """The value at `share` (0 to 1) of an ascending list, by linear interpolation between the neighbours."""
    at = share * (len(sorted_values) - 1)
    low = int(at)
    high = min(low + 1, len(sorted_values) - 1)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (at - low)


def interval(pages, resamples=RESAMPLES, seed=SEED):
    """{figure, low, high, pages, units} from `pages` ({page: {units, agreed}}); pages with no units are left out."""
    counts = [c for _, c in sorted(pages.items()) if c['units']]
    if not counts: raise ValueError('no page has any unit')
    rng = random.Random(seed)
    figures = sorted(figure([counts[rng.randrange(len(counts))] for _ in counts]) for _ in range(resamples))
    return {'figure': figure(counts), 'low': percentile(figures, 0.025), 'high': percentile(figures, 0.975), 'pages': len(counts), 'units': sum(c['units'] for c in counts), 'resamples': resamples, 'seed': seed}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('counts'); ap.add_argument('--resamples', type=int, default=RESAMPLES); ap.add_argument('--seed', type=int, default=SEED)
    a = ap.parse_args(argv)
    with open(a.counts, encoding='utf-8') as f: found = interval(json.load(f), a.resamples, a.seed)
    print(json.dumps(found, indent=1))
    print(f"{100 * found['figure']:.1f}% of {found['units']} units on {found['pages']} pages, 95% interval {100 * found['low']:.1f}% to {100 * found['high']:.1f}%")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
