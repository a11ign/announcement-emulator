"""A11-833: what became of the first element a sweep reads when it walks from the top of the page (A11-810).

    python3 first_elements.py <dev_loop.sh out dir>      needs the pass, which stays on the host

A sweep whose backward walk stopped on `budget` goes on `fromTop`, and its mark's `head` says whether the element there was read (`read`), was not one of the list's (`notFirst`) or is not known. A `read` one is the row at the
mark's `prevCount`: the backward walk's rows come first. Not where the backward walk had listed the element already: the worker drops the repeat, the mark does not say so, and the row there is the next element or none (18112 and
18155 in A11-833's pass). First captures only. Counts only, never page text (ADR 0047)."""
import collections, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'agreement')]
import causes, sweep_plans       # noqa: E402

LISTS = {label: channel for channel, label in sweep_plans.LABELS.items()}


def port_of(text): return re.search(r'(?::|host-)(\d+)', text).group(1)


def marks(out):
    """(port, list, mark) of each sweep of a first capture that went on from the top."""
    for path in sorted(glob.glob(os.path.join(out, 'work', '*', 'records', '*.f1.json'))):
        for event in (causes.load(path).get('capture') or {}).get('diagnostics') or []:
            if event.get('event') == 'sweep' and event.get('forward') == 'fromTop': yield port_of(os.path.basename(path)), LISTS[event['type']], event


def units_by_build(out):
    """{build: {(port, list, index): row}} of the fleet's units."""
    found = collections.defaultdict(dict)
    for reading, agreement in causes.agreements(out).items():
        for r in agreement['rows']:
            if r['kind'] in sweep_plans.UNIT_KINDS: found[reading.split('/')[0]][port_of(r['address']), r['channel'], r['i']] = r
    return found


def fate(row):
    if row is None: return 'no scored row'
    if row['kind'] != sweep_plans.IN_FIGURE: return 'not in the figure: ' + row['kind']
    return 'in the figure, agrees' if row['ok'] else f"in the figure, missed: {row['class']}"


def main(argv):
    if len(argv) != 1: sys.exit(__doc__)
    found = list(marks(argv[0]))
    for (channel, head), n in sorted(collections.Counter((channel, mark.get('head', 'no head')) for _, channel, mark in found).items()): print(f'{n:4}  {channel}  {head}')
    for build, units in units_by_build(argv[0]).items():
        fates = collections.Counter(fate(units.get((port, channel, mark['prevCount']))) for port, channel, mark in found if mark.get('head') == 'read')
        for what, n in fates.most_common(): print(f'{build}  {n:4}  {what}')


if __name__ == '__main__': main(sys.argv[1:])
