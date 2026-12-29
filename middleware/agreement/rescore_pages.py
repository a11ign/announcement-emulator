"""A listed reading's `unexplained, stops` class with some pages read again (A11-622, middleware/results/round-3-causes/a11-622-tab-stops.md).

    python3 rescore_pages.py <round dir> <build>/<reading>=<agreement.json> ...

e.g. `rescore_pages.py results/agreement-round-3 160.0.8195.19/devtools-linux=/x/160/devtools-linux/agreement.json`. `<round dir>` is a round's committed figures (`held-out/<build>/<reading>/{misses,rates}.json`),
and each `agreement.json` is what `measure.py ... --out` wrote for the pages that were read again in that reading (`measure_round.sh` makes it). For each reading it puts the new rows of those pages in place of the
committed ones and prints the class's share of the reading's units against 2% (round2_records.CLASS_BAR), before and after, and each page's count in both.

* **The class** is the unexplained misses of the Tab stops: `unexplained, stops` of `round2_records.causes`. A committed miss is in it by the cause round.py gave it. A new row is in it by the class `measure.py`
  gave it, the only one a lone reading has: round.py's other causes (`page moved`, `chromium build` ...) need the second capture and the control reading, which a page read again has not. So the share after is an upper
  bound of what round.py would give, and the share before is the committed one.
* **The population is the reading's compared pages in the round.** A page that the round compared and that is `comparable` again is replaced, its units as they were committed (the fleet's units of a page do not
  change: the same records). A page the round did not compare (its runs were silent, A11-619) and that is comparable now is `newly compared`: its class count is told apart and stays out of the share, and so does
  a page that is not comparable in the new reading.
* The units are the committed ones: a page that now has more or fewer stops scored (a longer predicted walk) changes the units of the figure, which this does not count. The count of each page's new units is printed beside
  its committed class, so that a difference can be seen."""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import round2_records as records      # noqa: E402

CLASS = ('unexplained', 'stops')      # (the cause round.py gave a miss, its channel): `unexplained, stops`
COMPARED = 'comparable'


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def committed(round_dir, build, reading):
    """(misses.json, the reading's units in its figure) as the round committed them."""
    folder = os.path.join(round_dir, 'held-out', build, reading)
    return load(os.path.join(folder, 'misses.json')), load(os.path.join(folder, 'rates.json'))['headline']['units']


def in_class(miss): return (miss['cause'], miss['channel']) == CLASS


def committed_by_page(figure):
    """{address: how many of the committed misses are in the class}, for every page the round compared."""
    found = {address: 0 for address, status in figure['status'].items() if status['status'] == COMPARED}
    for miss in figure['misses']:
        if in_class(miss) and miss['address'] in found: found[miss['address']] += 1
    return found


def new_by_page(agreement):
    """({address: the unexplained stops of the page's first reading}, {address: its stops scored}) for each page that is `comparable` in the new reading: a row `measure.py` kept as `fleet-vs-passive`."""
    compared = {address for address, status in agreement['status'].items() if status['status'] == COMPARED and 'focusOrder' not in status.get('failedProbes', ())}      # A11-1122: a walk we failed to read recovers nothing
    stops = [row for row in agreement['rows'] if row['kind'] == 'fleet-vs-passive' and row['channel'] == 'stops' and row['address'] in compared]
    missed = collections.Counter(row['address'] for row in stops if not row['ok'] and row['class'] == CLASS[0])
    return {address: missed[address] for address in compared}, dict(collections.Counter(row['address'] for row in stops))


def rescore(round_dir, build, reading, agreement):
    """The class before and after, for one reading."""
    figure, units = committed(round_dir, build, reading)
    was = committed_by_page(figure)
    now, scored = new_by_page(agreement)
    replaced = sorted(address for address in now if address in was)
    newly = sorted(address for address in now if address not in was)
    not_read = sorted(address for address in was if address not in now)
    before = sum(was.values())
    after = before - sum(was[a] for a in replaced) + sum(now[a] for a in replaced)
    return {'build': build, 'reading': reading, 'units': units, 'before': before, 'after': after, 'bar': records.CLASS_BAR * units / 100,
            'pages': [{'address': a, 'was': was[a], 'now': now[a], 'stopsScored': scored.get(a, 0)} for a in replaced],
            'newlyCompared': [{'address': a, 'now': now[a], 'stopsScored': scored.get(a, 0)} for a in newly],
            'notRead': not_read}


def share(count, units): return f'{100 * count / units:.2f}%'


def text(found):
    """One reading's lines: the class against the bar, then each page that was read again and each that was only told."""
    bar = found['bar']
    lines = [f"{found['build']} {found['reading']}: `unexplained, stops` {found['before']} of {found['units']} units = {share(found['before'], found['units'])} as committed ({'over' if found['before'] > bar else 'under'} 2% = {bar:.1f}); "
             f"{found['after']} = {share(found['after'], found['units'])} with the pages read again ({'over' if found['after'] > bar else 'under'})"]
    lines += [f"  {p['address']}: {p['was']} -> {p['now']} ({p['stopsScored']} stops scored now)" for p in found['pages']]
    lines += [f"  newly compared, in no share: {p['address']}: {p['now']} of {p['stopsScored']} stops scored" for p in found['newlyCompared']]
    lines += [f"  not read again, as committed: {', '.join(found['notRead'])}"] if found['notRead'] else []
    return '\n'.join(lines)


def main(argv):
    if len(argv) < 3: sys.exit(__doc__)
    round_dir, found = argv[1], []
    for spec in argv[2:]:
        where, path = spec.split('=', 1)
        build, reading = where.split('/', 1)
        found.append(rescore(round_dir, build, reading, load(path)))
    print('\n'.join(text(f) for f in found))
    return found


if __name__ == '__main__': main(sys.argv)
