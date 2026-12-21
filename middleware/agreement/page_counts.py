"""A11-798: each compared page's counts, for the exam's interval (`exam_interval.py`).

    python3 page_counts.py <agreement.json> <out page-counts.json>

`agreement.json` is what `measure.py --out` wrote for one reading. A unit is a `fleet-vs-passive` row, as the figure counts it, so the pages' units add up to the figure's units. Changes no figure."""
import json, sys


def page_counts(rows):
    """{page: {units, agreed}} over the `fleet-vs-passive` rows."""
    out = {}
    for row in rows:
        if row['kind'] != 'fleet-vs-passive': continue
        count = out.setdefault(row['address'], {'units': 0, 'agreed': 0})
        count['units'] += 1
        count['agreed'] += bool(row['ok'])
    return out


def main(argv):
    if len(argv) != 2: sys.exit(__doc__)
    with open(argv[0], encoding='utf-8') as f: counts = page_counts(json.load(f)['rows'])
    with open(argv[1], 'w', encoding='utf-8') as f: json.dump(counts, f, indent=1, sort_keys=True); f.write('\n')
    print(f"{sum(c['agreed'] for c in counts.values())} of {sum(c['units'] for c in counts.values())} units on {len(counts)} pages")


if __name__ == '__main__': main(sys.argv[1:])
