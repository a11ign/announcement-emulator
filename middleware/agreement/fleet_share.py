"""A11-908: how much of what the fleet said can be compared, from the fleet's records alone, before Foresay reads anything. set_aside.py's coverage needs a reading.

    python3 fleet_share.py count <pages.json> <records dir> <out fleet-share.json>
    python3 fleet_share.py table <name>=<fleet-share.json> ...

Every unit of the first capture of each page is in exactly one of `LINES`, by measure.py's own functions. It is not the coverage of a figure: whether a consent banner differs between the fleet and Foresay, or a page was
another page, is known only once Foresay has read, so the coverage can be lower than the comparable share. The file holds counts and page addresses, never page text (ADR 0047)."""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure       # noqa: E402
import round2_records as records       # noqa: E402

LEFT_OPEN, PROBE_FAILED, UNFINISHED, OUTSIDE, DIFFER, COMPARABLE = 'left open', 'probe failed', 'sweep not finished', 'outside the page or a second lap', 'the two captures disagree', 'comparable'
LINES = (LEFT_OPEN, PROBE_FAILED, UNFINISHED, OUTSIDE, DIFFER, COMPARABLE)


def unwalkable(record):
    """The lists that stopped on `budget` whose forward walk the model does not make: measure.py sets them aside whatever Foresay reads."""
    plan = measure.sweep_plans.step_plan(record)
    return [channel for channel, stops in measure.budget_sweeps(record, plan).items() if not measure.sweep_plans.walks_forward(plan, channel, stops)]


def channel_counts(record, first, second, second_record=None):
    """{channel: Counter of line: units} of the first capture's lists. `first` and `second` are its and the second capture's `fleet_channels` (`second` None where that capture failed)."""
    walk = measure.FleetWalk(first['stops'])
    first = {**first, 'stops': walk.phrases()}
    if second is not None: second = {**second, 'stops': measure.FleetWalk(second['stops']).phrases()}
    open_disclosures, unfinished = measure.left_open(record), {*measure.unfinished_sweeps(record), *unwalkable(record)}
    failed, failed_second = measure.failed_channels(record), measure.failed_channels(second_record)
    after_a_press = measure.read_after_a_press(measure.READ_AFTER_A_PRESS, measure.sweep_order(record))
    found = {}
    for channel in measure.CHANNELS:
        units, counts = first[channel], collections.Counter()
        if open_disclosures and channel in after_a_press: counts[LEFT_OPEN] = len(units)
        elif channel in failed: counts[PROBE_FAILED] = len(units)
        elif channel in unfinished: counts[UNFINISHED] = len(units)
        else:
            differ = sum(not row['ok'] for row in measure.compare(channel, units, second[channel])) if second is not None and channel not in failed_second else 0
            counts[DIFFER], counts[COMPARABLE] = differ, len(units) - differ
        if channel == 'stops': counts[OUTSIDE] = len(walk.outside) + len(walk.second_lap)
        if +counts: found[channel] = dict(+counts)
    return found


def count(addresses, record_of):
    """The share of the pages' units in each line. `record_of(address, k)` is the record of pass `k` (0, 1) of a page, or None."""
    pages = {}
    for address in addresses:
        first_record = record_of(address, 0)
        first = measure.fleet_channels(first_record)
        if first is None: raise ValueError(f'no first capture of {address}')
        second_record = record_of(address, 1)
        pages[address] = channel_counts(first_record, first, measure.fleet_channels(second_record), second_record)
    lines = {}
    for line in LINES:
        by_page = {address: sum(c.get(line, 0) for c in channels.values()) for address, channels in pages.items()}
        lines[line] = {'units': sum(by_page.values()), 'pages': sum(n > 0 for n in by_page.values())}
    return {'units': sum(line['units'] for line in lines.values()), 'pageCount': len(pages), 'lines': lines, 'pages': pages}


def records_in_dir(folder):
    def record_of(address, k):
        path = os.path.join(folder, records.names_of(address)[k])
        if not os.path.exists(path): return None
        with open(path, encoding='utf-8') as f: return json.load(f)
    return record_of


def table(found):
    """A markdown table of {name: fleet-share}, side by side."""
    rows = ['| line | ' + ' | '.join(found) + ' |', '|---' * (len(found) + 1) + '|']
    rows.append('| all units | ' + ' | '.join(f"{f['units']}, {f['pageCount']} pages" for f in found.values()) + ' |')
    for line in LINES:
        if line == PROBE_FAILED and not any(f['lines'][line]['units'] for f in found.values()): continue      # A11-1122: the tables made before it have no such line
        cells = [f"{f['lines'][line]['units']} ({100 * f['lines'][line]['units'] / f['units']:.1f}%), {f['lines'][line]['pages']} pages" for f in found.values()]
        rows.append(f'| {line} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(rows)


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def main(argv):
    if len(argv) == 4 and argv[0] == 'count':
        found = count([p['url'] for p in load(argv[1])['sample']], records_in_dir(argv[2]))
        with open(argv[3], 'w', encoding='utf-8') as f: json.dump(found, f, indent=1); f.write('\n')
        print(table({'units': found}))
        return 0
    if len(argv) >= 2 and argv[0] == 'table':
        print(table({name: load(path) for name, path in (pair.split('=', 1) for pair in argv[1:])}))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
