"""A11-833: the counts of each page in the recapture's pass and in the baseline's, side by side: what README.md's comparisons are counted from.

    python3 pages.py count <new dev_loop.sh out dir> <baseline out dir> <pages.json>      needs the two passes, which stay on the host
    python3 pages.py show <pages.json>                                                    the comparisons, from the committed counts

`pages.json` is {build: {port: {"set", "new": side, "old": side}}}, a side being {"status", "all", "inFigure", "agreed"}, or null where the pass did not hold the page. Counts and ports only, never page text (ADR 0047)."""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'agreement')]
import causes, sweep_plans       # noqa: E402

FROZEN_PAGE_MODE = '18115'      # the one page captured with another setting than the rest
SETS = (('frozen-pages', 'development'), ('production-exam-4', 'exam 4'), ('production-exam-5', 'exam 5'))


def set_of(round_name):
    return next(name for prefix, name in SETS if round_name.startswith(prefix))


def sides(out):
    """{build: {port: (set, side)}} of a pass."""
    found = {}
    for reading, agreement in causes.agreements(out).items():
        build, round_name = reading.split('/')
        for address, status in agreement['status'].items():
            rows = [r for r in agreement['rows'] if r['address'] == address]
            agreed, in_figure = sweep_plans.figure({'rows': rows}, every_unit=False)
            side = {'status': status['status'], 'all': sum(r['kind'] in sweep_plans.UNIT_KINDS for r in rows), 'inFigure': in_figure, 'agreed': agreed}
            found.setdefault(build, {})[re.search(r':(\d+)', address).group(1)] = (set_of(round_name), side)
    return found


def count(new_out, old_out):
    new, old = sides(new_out), sides(old_out)
    return {build: {port: {'set': (new[build].get(port) or old[build][port])[0], 'new': new[build].get(port, (None, None))[1], 'old': old[build].get(port, (None, None))[1]}
                    for port in sorted(new[build].keys() | old[build].keys())} for build in sorted(new, reverse=True)}


def total(pages, side):
    held = [p[side] for p in pages if p[side]]
    agreed, in_figure, every = (sum(s[k] for s in held) for k in ('agreed', 'inFigure', 'all'))
    compared = sum(s['inFigure'] > 0 for s in held)
    return f'{agreed} / {in_figure} = {100 * agreed / in_figure:.1f}%; {in_figure} of {every} units in the figure = {100 * in_figure / every:.1f}%; {compared} pages compared'


def show(builds):
    for build, pages in builds.items():
        held = pages.values()
        groups = {'all pages': held, 'without 18115': [p for port, p in pages.items() if port != FROZEN_PAGE_MODE]}
        groups.update({name: [p for p in held if p['set'] == name] for _, name in SETS})
        groups['compared in both'] = [p for p in held if p['new'] and p['old'] and p['new']['inFigure'] and p['old']['inFigure']]
        for name, group in groups.items():
            for side in ('old', 'new'): print(f'{build}  {name:18} {side}  {total(list(group), side)}')


def main(argv):
    if len(argv) == 4 and argv[0] == 'count':
        with open(argv[3], 'w', encoding='utf-8') as f: json.dump(count(argv[1], argv[2]), f, indent=1); f.write('\n')
        return show(causes.load(argv[3]))
    if len(argv) == 2 and argv[0] == 'show': return show(causes.load(argv[1]))
    sys.exit(__doc__)


if __name__ == '__main__': main(sys.argv[1:])
