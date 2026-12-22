"""A11-740: where two readings of the same pages differ, and why. Counts, classes and the name of a cause only: the table of units holds third parties' words, and nothing of them is printed (ADR 0047).

    python3 reading_diff.py units <out A> <out B> [--build <chromium build>]
        for each page that moved, its units in each class on each side, and the units that changed class (from -> to, and how many of them have other words on one side)
    python3 reading_diff.py causes <out A> <readings A> <out B> <readings B> [--build <chromium build>]
        the same pages, each with the one cause the records of the two readings give for it (CAUSES)

`<out X>` is a `dev_loop.sh` out dir (its `units/units.jsonl` is every unit with its class, `in_figure` and the two sides' words), `<readings X>` the readings folder of the same pass
(`<readings>/<build>/batches/*/records-<i>.json`, what the runtimes sent, kept by `dev_loop.sh --record`; of a replay, `<out>/replay-work`). Scoring is deterministic, so an out dir that is gone is made again from the readings with
`dev_loop.sh <out> --primary-only --score-only <readings> devtools-linux`. The load of a reading, and where the readings are, are what the cause is told from: a recording is not needed.
"""
import argparse, collections, glob, json, os, re, sys

CAUSES = ('sweep deadline', 'read-through deadline', 'state quiet', 'settle / await / late focus', 'drain limit', 'sweep wait', 'tree content', 'event order', 'lost snapshot', 'other')      # the plan's closed list (A11-740 step 1); 'read-through deadline' is told from a sweep's `readThrough` (A11-816), which a record made before it does not have
BROWSER_PAGE = ('tree content', 'page behaviour', 'tree in force', 'ignored element')      # the test browser's page and not Foresay's: the cause `tree content` (the browser told another tree), and the details beside an `other` (A11-740, the Owner's 22:30 decision: a cause outside the list is `other` and its detail goes beside it): the focus went to other elements, the trees around a move were read at other moments of a smooth scroll, the browser called an element ignored in one reading
UNITS = os.path.join('units', 'units.jsonl')
WORDS = ('foresay_text', 'fleet_text_1', 'fleet_text_2')      # of a unit: what each side says there
NO_CLASS = 'not in the figure'
LEFT_OUT = (18143, 18321, 18115)      # the pages this ticket's loop leaves out (A11-740): none may be among the pages a figure compares
PORT = re.compile(r':(\d+)/')


# ---- the units of two scored readings

def read_units(out, build=None):
    """{(round, build, port, channel, i): the unit's row} of an out dir, for one build where it is given."""
    units = {}
    with open(os.path.join(out, UNITS), encoding='utf-8') as f:
        for line in f:
            row = json.loads(line)
            if build and row['build'] != build: continue
            units[(row['round'], row['build'], row['port'], row['channel'], row['i'])] = row
    return units


def class_of(row): return row['class'] if row and row['in_figure'] else NO_CLASS


def words_differ(a, b): return any(a.get(name) != b.get(name) for name in WORDS)


def compare_units(a, b):
    """{port: {'a': {class: units}, 'b': {class: units}, 'moved': {(class in a, class in b): units}, 'words': units that moved and say other words on one side}} of the pages with at least one unit that moved."""
    pages = collections.defaultdict(lambda: {'a': collections.Counter(), 'b': collections.Counter(), 'moved': collections.Counter(), 'words': 0})
    for key in sorted(set(a) | set(b)):
        row_a, row_b = a.get(key), b.get(key)
        before, after = class_of(row_a), class_of(row_b)
        page = pages[key[2]]
        if before != NO_CLASS: page['a'][before] += 1
        if after != NO_CLASS: page['b'][after] += 1
        if before == after: continue
        page['moved'][(before, after)] += 1
        if row_a and row_b and words_differ(row_a, row_b): page['words'] += 1
    return {port: page for port, page in pages.items() if page['moved']}


def moved_count(page): return sum(page['moved'].values())


def figure_of(units):
    """(units in the figure, of them agreed) of a read table."""
    counted = [row for row in units.values() if row['in_figure']]
    return len(counted), sum(1 for row in counted if row['class'] == 'agree')


def left_out_in(units):
    """The pages that are left out and have a unit in the figure of a table: the ones that must not be."""
    return sorted({row['port'] for row in units.values() if row['in_figure'] and row['port'] in LEFT_OUT})


def units_report(a, b):
    """The lines `units` prints."""
    pages = compare_units(a, b)
    lines = []
    for name, units in (('A', a), ('B', b)):
        counted, agreed = figure_of(units)
        lines.append(f'{name}: {agreed} of {counted} units agree = {100 * agreed / counted:.1f}%' if counted else f'{name}: no unit in the figure')
    for name, units in (('A', a), ('B', b)):
        found = left_out_in(units)
        lines.append(f'{name}: pages {", ".join(map(str, LEFT_OUT))} left out: ' + (f'NOT left out, in the figure: {", ".join(map(str, found))}' if found else 'none of them is in the figure'))
    total = sum(moved_count(page) for page in pages.values())
    lines.append(f'{total} units changed class, on {len(pages)} pages')
    for port, page in sorted(pages.items(), key=lambda item: (-moved_count(item[1]), item[0])):
        lines.append(f'  page {port}: {moved_count(page)} units moved ({page["words"]} with other words on one side)')
        for (before, after), count in page['moved'].most_common(): lines.append(f'      {count:4d}  {before}  ->  {after}')
    return lines


# ---- what the runtimes sent, for the pages that moved

def read_records(readings, build):
    """{port: the records of its page} of a readings folder, from every worker's `records-<i>.json` of the build. A record of a page names its address, and a worker's page of the same port is one page."""
    pages = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(readings, build, 'batches', '*', 'records-*.json')) + glob.glob(os.path.join(readings, build, 'pages-*', 'records-*.json'))):      # a replay keeps them in `<out>/replay-work/<build>/pages-*`
        with open(path, encoding='utf-8') as f: records = json.load(f)
        for record in records:
            found = PORT.search(record.get('url') or '')
            if found: pages[int(found.group(1))].append(record)
    return pages


def of_kind(records, kind): return [r for r in records if r.get('kind') == kind]


def marks_of(sweep):
    """The reasons the sweep's walks ended (`stops`: the two ends of each channel's walk), and those of its planned sweep's (`walks`), which the same clock ends."""
    planned = (sweep.get('planned') or {}).get('walks') or {}
    return [mark for ends in (sweep.get('stops') or {}).values() for mark in ends] + [walk.get(end) for walk in planned.values() for end in ('prevStop', 'nextStop')]


def reading_ran_out(sweep):
    """Whether the clock ended the reading of the page that the sweep, or its planned sweep, began from (`readThrough`)."""
    return any((made.get('readThrough') or {}).get('stop') == 'deadline' for made in (sweep, sweep.get('planned') or {}))


def deadline_of(sweeps):
    """'read-through deadline' if a sweep of the list began from a reading that ran out of time, else 'sweep deadline' if a walk of one ended at its time guard, else None. In that order: the two share one guard,
    so a reading that runs out takes the sweeps with it."""
    if any(map(reading_ran_out, sweeps)): return 'read-through deadline'
    return 'sweep deadline' if any(mark == 'deadline' for sweep in sweeps for mark in marks_of(sweep)) else None


def shape_of(sweep):
    """What of a sweep says which state of the page it is of and what it was made from, with nothing of the load's timing in it but how the state ended."""
    tree = sweep.get('tree') or {}
    return {'trigger': sweep.get('trigger'), 'late': bool(sweep.get('late')), 'endedBy': sweep.get('endedBy'), 'nodes': tree.get('nodes'), 'content': tree.get('content')}


def sweeps_differ(a, b):
    """(the way two lists of sweeps first differ: 'state quiet' where a state was swept at another time or in another number, 'tree content' where the same state was swept from another tree, 'other' where the
    same tree gave other lists), or None for lists that agree."""
    swept_a, swept_b = of_kind(a, 'sweep'), of_kind(b, 'sweep')
    if len(swept_a) != len(swept_b): return 'state quiet'
    for x, y in zip(swept_a, swept_b):
        sx, sy = shape_of(x), shape_of(y)
        if (sx['trigger'], sx['late'], sx['endedBy']) != (sy['trigger'], sy['late'], sy['endedBy']): return 'state quiet'
        if (sx['nodes'], sx['content']) != (sy['nodes'], sy['content']): return 'state quiet' if abs((x.get('treeAt') or 0) - (x.get('t') or 0) - ((y.get('treeAt') or 0) - (y.get('t') or 0))) > 1500 else 'tree content'
        if x.get('lists') != y.get('lists'): return 'other'
    return None


def words_of(records):
    return [r.get('text') for r in of_kind(records, 'speech') if r.get('cause') == 'focus']


def nodes_of(records):
    """The element each focus move was told of (its role and name): what the browser's page did, before Foresay said anything of it."""
    return [((r.get('node') or {}).get('role'), (r.get('node') or {}).get('name')) for r in of_kind(records, 'speech') if r.get('cause') == 'focus']


def geometry_of(records):
    """What of a focus move tells which tree it was answered from: the words it would say again (`repeatFocus`) and where the tree had the node."""
    return [(r.get('repeatFocus'), (r.get('focusGeometry') or {}).get('staysOffScreen')) for r in of_kind(records, 'speech') if r.get('cause') == 'focus']


def lost_events(records, ignored):
    """The `lost` records of a page (events that got no tell) with the browser's `ignored` cause, or all the others, each as (cause, event), sorted."""
    return sorted(str((r.get('cause'), r.get('event'))) for r in of_kind(records, 'lost') if (r.get('cause') == 'ignored') == ignored)


def lost_for_want_of_a_node(records): return lost_events(records, ignored=False)      # `no-tree`, `no-node`, `undelivered`, ...


def lost_as_ignored(records): return lost_events(records, ignored=True)      # the browser called the element ignored (not rendered at that moment)


def skipped_reasons(records): return sorted(str(r.get('reason')) for r in of_kind(records, 'sweep-skipped'))


def diagnosis(a, b):
    """(the one cause of the closed list (CAUSES) that two readings' records of a page give for its difference, its detail) : the first cause that holds, in the order the run decides: what ended the sweeps (a deadline), when and
    from which tree each state was swept, whether a sweep was waited for, and last the words and trees of the focus moves. A difference the list has no name for is `other`, and the detail says which (one of BROWSER_PAGE); the detail is '' elsewhere."""
    deadline = deadline_of(of_kind(a, 'sweep') + of_kind(b, 'sweep'))
    if deadline: return deadline, ''
    sweeps = sweeps_differ(a, b)
    if sweeps: return sweeps, ''
    errors = ' '.join(str(r.get('message')) for r in of_kind(a, 'error') + of_kind(b, 'error'))
    if 'no sweep result came' in errors or 'no sweep result came' in ' '.join(skipped_reasons(a) + skipped_reasons(b)): return 'sweep wait', ''
    if 'drain' in errors: return 'drain limit', ''
    if lost_for_want_of_a_node(a) != lost_for_want_of_a_node(b): return 'lost snapshot', ''
    if lost_as_ignored(a) != lost_as_ignored(b): return 'other', 'ignored element'      # in one reading the browser called the element ignored and in the other it did not
    if words_of(a) != words_of(b):
        if nodes_of(a) != nodes_of(b): return 'other', 'page behaviour'      # the moves went to other elements: the page's own timers or ads moved the focus, and the test walked another page
        return ('event order' if sorted(map(str, words_of(a))) == sorted(map(str, words_of(b))) else 'settle / await / late focus'), ''
    if geometry_of(a) != geometry_of(b): return 'other', 'tree in force'      # the trees around a move were read at other moments of the page's own scroll
    return ('tree content', '') if page_facts_differ(a, b) else ('other', '')


def cause_of(a, b): return diagnosis(a, b)[0]


def detail_of(a, b): return diagnosis(a, b)[1]


def page_facts_differ(a, b):
    """Whether the two readings' page-facts records differ, and in the width of the viewport: the page was read at another size."""
    return of_kind(a, 'page-facts') != of_kind(b, 'page-facts') and [r.get('viewportWidth') for r in of_kind(a, 'page-facts')] != [r.get('viewportWidth') for r in of_kind(b, 'page-facts')]


def causes_report(units_a, units_b, records_a, records_b):
    """The lines `causes` prints: each moved page with the units that moved and its cause, and the units of each cause."""
    pages = compare_units(units_a, units_b)
    by_cause = collections.Counter(); lines = []
    for port, page in sorted(pages.items(), key=lambda item: (-moved_count(item[1]), item[0])):
        cause, detail = diagnosis(records_a.get(port, []), records_b.get(port, []))
        named = f'{cause} ({detail})' if detail else cause
        by_cause[named] += moved_count(page)
        lines.append(f'  page {port}: {moved_count(page):4d} units moved, cause: {named}')
    lines.append('units moved by cause:')
    lines += [f'  {count:4d}  {cause}' for cause, count in by_cause.most_common()]
    return lines


# ---- the command

def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('units'); p.add_argument('out_a'); p.add_argument('out_b'); p.add_argument('--build')
    p = sub.add_parser('causes'); p.add_argument('out_a'); p.add_argument('readings_a'); p.add_argument('out_b'); p.add_argument('readings_b'); p.add_argument('--build', required=True)
    args = ap.parse_args(argv)
    a, b = read_units(args.out_a, args.build), read_units(args.out_b, args.build)
    lines = units_report(a, b)
    if args.command == 'causes': lines += ['', 'cause of each page:'] + causes_report(a, b, read_records(args.readings_a, args.build), read_records(args.readings_b, args.build))
    print('\n'.join(lines))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
