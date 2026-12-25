"""A11-961's rule for nine pages captured again, from the fleet's records alone: whether a page's new pair of captures replaces its stored pair. Fixed and committed before the first of those captures.

    python3 recapture_verdict.py --stored <records dir> [--stored <records dir> ...] --new <records dir> [--out <file>] <port> ...

A page is `http://capture-host:<port>/`. `--stored` holds the records a round had before any replacement (`round2_records.py unpack`), `--new` the records `frozen_pages.py collect` wrote, its `.fleet-jobs` among them. No
argument takes a reading of Foresay's. The output holds counts, list names and versions, and no words of a page.

For one page, over every list of `measure.CHANNELS`, of the Tab walk its first lap:
  unsettled    the units the two new captures disagree on (`measure.compare`, both directions, the larger for each list);
  difference   a unit the two new captures agree on that neither stored capture has, or one the stored two agree on that neither new one has (the larger of the two for each list);
  cut short    a list whose sweep gave up (`measure.unfinished_sweeps`) in either new capture is left out and named; one that gave up in a stored capture and in neither new one is a difference.
The verdict: `varies` where more than VARIES_PERCENT of the page's units are unsettled, else `replace` where there is a difference, else `stays`; `no verdict` where a capture is void."""
import argparse, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))
import capture_fleet      # noqa: E402
import measure      # noqa: E402
import served_by      # noqa: E402

VARIES_PERCENT = 5
VARIES, REPLACE, STAYS, NO_VERDICT = 'varies', 'replace', 'stays', 'no verdict'
EXPECTED = {'workerCode': 'e0750baae1d7c498', 'screenReaderVersion': '2026.3.2', 'browserVersion': '156.0.4314.42', 'windowsBuild': '26300.9711'}


def channels_of(record):
    """The record's lists as the rule reads them, or None where the capture did not succeed."""
    channels = measure.fleet_channels(record)
    if channels is not None: channels['stops'] = [phrase for _, phrase in measure.first_lap(channels['stops'])[0]]
    return channels


# ---- a capture that does not count

def title_of(channels): return measure.norm((channels['title'] or [''])[0])


def void_reason(record, served, stored_titles, expected):
    """Why a new capture does not count, or None. `served` is what the page server's log says served it, `stored_titles` the stored captures' titles in `measure.norm`'s form."""
    channels = channels_of(record)
    if channels is None: return 'the capture is not done'
    if title_of(channels) not in stored_titles: return "the title is not the page's"
    environment = record['capture'].get('environment') or {}
    for key, value in expected.items():
        if environment.get(key) != value: return f'{key} is {environment.get(key)}, not {value}'
    if not served or served['served'] == served_by.UNKNOWN: return "the server's log does not say which page was served throughout"
    return None


# ---- the two pairs

def missed(channel, oracle, other): return [row['i'] for row in measure.compare(channel, oracle, other) if not row['ok']]


def agreed_units(channel, first, second):
    """The units of `first` that `second` has too."""
    left_out = set(missed(channel, first, second))
    return [unit for i, unit in enumerate(first) if i not in left_out]


def in_neither(channel, units, pair):
    return len(set(missed(channel, units, pair[0])) & set(missed(channel, units, pair[1])))


def list_counts(channel, stored, new):
    """(units, unsettled, difference) of one list, `stored` and `new` each the two captures' units."""
    unsettled = max(len(missed(channel, new[0], new[1])), len(missed(channel, new[1], new[0])))
    difference = max(in_neither(channel, agreed_units(channel, *new), stored), in_neither(channel, agreed_units(channel, *stored), new))
    return max(map(len, new)), unsettled, difference


def cut_lists(records): return {ch for record in records for ch in measure.unfinished_sweeps(record)}


def compare_pairs(stored, new):
    """The counts of one page, `stored` and `new` each two records."""
    before, after = [channels_of(r) for r in stored], [channels_of(r) for r in new]
    cut_new, cut_stored = cut_lists(new), cut_lists(stored)
    lists = {}
    for ch in measure.CHANNELS:
        if ch in cut_new: continue
        units, unsettled, difference = list_counts(ch, [c[ch] for c in before], [c[ch] for c in after])
        if ch in cut_stored: difference = max(difference, 1)
        if unsettled or difference: lists[ch] = {'units': units, 'unsettled': unsettled, 'difference': difference}
    return {'units': sum(max(len(c[ch]) for c in after) for ch in measure.CHANNELS if ch not in cut_new),
            'unsettled': sum(x['unsettled'] for x in lists.values()), 'difference': sum(x['difference'] for x in lists.values()),
            'lists': lists, 'leftOut': sorted(cut_new), 'cutInStoredOnly': sorted(cut_stored - cut_new)}


def verdict_of(counts, percent=VARIES_PERCENT):
    if 100 * counts['unsettled'] > percent * counts['units']: return VARIES
    return REPLACE if counts['difference'] else STAYS


def judge(stored, new, served, expected=EXPECTED):
    """One page's entry: `stored` and `new` its two records each, None for one that is not there, `served` what served each new one."""
    if any(record is None or channels_of(record) is None for record in stored): return {'verdict': NO_VERDICT, 'reasons': ['a stored capture is not there or not done']}
    titles = {title_of(channels_of(record)) for record in stored}
    reasons = [f'pass {k}: {reason}' for k, (record, by) in enumerate(zip(new, served), 1)
               if (reason := 'there is no record' if record is None else void_reason(record, by, titles, expected))]
    if not reasons and new[0].get('worker') == new[1].get('worker'): reasons = ['both new captures were made on one box']
    if reasons: return {'verdict': NO_VERDICT, 'reasons': reasons}
    counts = compare_pairs(stored, new)
    return {'verdict': verdict_of(counts), 'strict': verdict_of(counts, 0), **counts, 'boxes': [record['worker'] for record in new]}


# ---- the folders

def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def record_in(folders, name):
    return next((load(path) for folder in folders if os.path.exists(path := os.path.join(folder, name))), None)


def served_in(folder):
    """{page: {pass: what served it}} from the folder's pending jobs, a later job's pass in place of an earlier one's."""
    jobs = [load(path) for path in glob.glob(os.path.join(folder, '.fleet-jobs', 'fj-*.json')) if not path.endswith('.manifest.json')]
    found = {}
    for job in sorted(jobs, key=lambda job: (job['submittedAt'], job['job'])):
        for page, passes in job['names'].items():
            for k in passes: found.setdefault(page, {})[k] = job.get('servedBy', {}).get(page, {}).get(k)
    return found


def judge_page(address, stored_dirs, new_dir, served):
    passes = range(1, capture_fleet.PASSES + 1)
    names = [capture_fleet.file_name(address, k) for k in passes]
    return judge([record_in(stored_dirs, n) for n in names], [record_in([new_dir], n) for n in names], [served.get(address, {}).get(str(k)) for k in passes])


def line_of(port, entry):
    if entry['verdict'] == NO_VERDICT: return f"{port}: {NO_VERDICT} ({'; '.join(entry['reasons'])})"
    lists = ', '.join(f"{ch} {x['unsettled']} unsettled {x['difference']} different of {x['units']}" for ch, x in entry['lists'].items())
    left = f"; left out, cut short: {', '.join(entry['leftOut'])}" if entry['leftOut'] else ''
    cut = f"; cut short in a stored capture only: {', '.join(entry['cutInStoredOnly'])}" if entry['cutInStoredOnly'] else ''
    return (f"{port}: {entry['verdict']} (strictly {entry['strict']}): {entry['unsettled']} of {entry['units']} units unsettled, {entry['difference']} settled differences, "
            f"on {' and '.join(entry['boxes'])}{'; ' + lists if lists else ''}{left}{cut}")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('--stored', action='append', required=True); ap.add_argument('--new', required=True)
    ap.add_argument('--out'); ap.add_argument('ports', nargs='+', type=int)
    a = ap.parse_args(argv)
    served = served_in(a.new)
    entries = {port: judge_page(f'http://capture-host:{port}/', a.stored, a.new, served) for port in a.ports}
    for port, entry in entries.items(): print(line_of(port, entry))
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f: json.dump({'variesAbovePercent': VARIES_PERCENT, 'pages': entries}, f, indent=1); f.write('\n')
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
