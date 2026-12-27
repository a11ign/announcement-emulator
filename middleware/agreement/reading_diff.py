"""A11-740: where two readings of the same pages differ, and why. Counts, classes and the name of a cause only: what is read holds third parties' words, and nothing of them is printed (ADR 0047).

    python3 reading_diff.py units <out A> <out B> [--build <chromium build>]
        for each page that moved, its units in each class on each side, and the units that changed class (from -> to, and how many of them have other words on one side)
    python3 reading_diff.py causes <out A> <readings A> <out B> <readings B> [--build <chromium build>]
        the same pages, each with the one cause the records of the two readings give for it (CAUSES)
    python3 reading_diff.py spoken --before <readings> <readings> [--after <readings> <readings>] --build <build>
        A11-1024: every page of the readings told `same`, `unsteady` or `differs` by the lines it was told (told_lines), from two readings of each side. A comparison of one reading with one other cannot tell a change from a
        page that differs from itself; a predictor-only change has `compare_replays.py`, which has no such noise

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

def read_records(readings, build, unplaced=None):
    """{port: the records of its page} of a readings folder, from every worker's `records-<i>.json` of the build. A record of a page names its address, and a worker's page of the same port is one page.
    A record that names another address, or none (a saved page that went on to its site's own `https` address), belongs to the port that the other records of its `page` in the same file name. Into `unplaced`, where it
    is given, goes each (file, page) that told speech and has no record with a port: it is nobody's here."""
    pages = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(readings, build, 'batches', '*', 'records-*.json')) + glob.glob(os.path.join(readings, build, 'pages-*', 'records-*.json'))):      # a replay keeps them in `<out>/replay-work/<build>/pages-*`
        with open(path, encoding='utf-8') as f: records = json.load(f)
        found = [PORT.search(record.get('url') or '') for record in records]
        port_of_page = {record['page']: int(port.group(1)) for record, port in zip(records, found) if port and record.get('page') is not None}
        for record, port in zip(records, found):
            number = int(port.group(1)) if port else port_of_page.get(record.get('page'))
            if number is not None: pages[number].append(record)
            elif unplaced is not None and record.get('kind') == 'speech': unplaced.add((path, record.get('page')))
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
    if nodes_of(a) != nodes_of(b): return 'other', 'page behaviour'      # the moves went to other elements, whether or not they said other words: the page's own timers or ads moved the focus, and the test walked another page
    if words_of(a) != words_of(b):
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


# ---- A11-1024: two readings of each side, by the lines told

VERDICTS = ('same', 'unsteady', 'differs', 'missing')
SWEPT = 'load sweep'      # the kind that says a `load` sweep was made at all, so that a reading without one is not alike with a page whose lists are empty


def told_lines(records):
    """{kind: the lines in the order told} of a page's records, or {} for records that told nothing: the speech of each cause, the causes as they followed each other (`order`), what NVDA+Tab said of each stop (`repeat`),
    and the lists of the last `load` sweep by their names."""
    told = collections.defaultdict(list)
    for record in of_kind(records, 'speech'):
        told[record.get('cause')].append(record.get('text'))
        told['order'].append(record.get('cause'))
        if record.get('repeatFocus') is not None: told['repeat'].append(record['repeatFocus'])
    swept = [sweep for sweep in of_kind(records, 'sweep') if sweep.get('trigger') == 'load']
    if swept:
        told[SWEPT] = ['made']
        told.update(swept[-1].get('lists') or {})
    return dict(told)


def lines_differing(x, y):
    """How many lines two readings of one kind differ by: the lines the one holds and the other does not, or, where they hold the same lines in another order, the places that hold another line."""
    cx, cy = collections.Counter(x), collections.Counter(y)
    return max(sum((cx - cy).values()), sum((cy - cx).values())) or sum(p != q for p, q in zip(x, y))


def lines_changed(before, after):
    """How many lines of one kind tell the two sides apart, from two readings of each: a line that both readings of one side hold another number of times than both of the other. A line that comes and goes within a side
    tells nothing. Where no line does, two sides that each read alike and not like the other differ in the order."""
    counts = [collections.Counter(lines) for lines in before + after]
    changed = sum(1 for line in set().union(*counts) if not {c[line] for c in counts[:2]} & {c[line] for c in counts[2:]})
    if changed or before[0] != before[1] or after[0] != after[1]: return changed
    return lines_differing(before[0], after[0])


def by_kind(readings, count):
    """{kind: count(the kind's lines in each reading)} of the kinds where that is not 0."""
    kinds = sorted(set().union(*readings), key=str)
    found = {kind: count([reading.get(kind, []) for reading in readings]) for kind in kinds}
    return {kind: number for kind, number in found.items() if number}


def judge(sides):
    """The verdict of one page. `sides` is [(the side's name, the records of its two readings)], `before` first and `after` where there is one: (the verdict, the lines the report prints under it)."""
    told = [[told_lines(records) for records in readings] for _, readings in sides]
    absent = [f'{name} {n}' for (name, _), readings in zip(sides, told) for n, reading in enumerate(readings, 1) if not reading]
    if absent: return 'missing', [f'not in: {", ".join(absent)}']
    every = [reading for readings in told for reading in readings]
    if all(reading == every[0] for reading in every): return 'same', []
    lines = []; verdict = 'unsteady'
    if len(sides) == 2:
        changed = by_kind(every, lambda of_readings: lines_changed(of_readings[:2], of_readings[2:]))
        if changed:
            verdict = 'differs'
            lines.append(difference_line(f'{sides[0][0]} against {sides[1][0]}', changed, sides[0][1][0], sides[1][1][0]))
    for (name, records), readings in zip(sides, told):
        within = by_kind(readings, lambda of_readings: lines_differing(*of_readings))
        if within: lines.append(difference_line(f'{name} 1 against 2', within, *records))
    return verdict, lines


def difference_line(name, kinds, records_a, records_b):
    cause, detail = diagnosis(records_a, records_b)
    counted = ', '.join(f'{kind} {number}' for kind, number in kinds.items())
    return f'{name}: {counted}; cause: {cause} ({detail})' if detail else f'{name}: {counted}; cause: {cause}'


def spoken_report(sides, unplaced=()):
    """The lines `spoken` prints. `sides` is [(name, [{port: records} of one reading, of the other])], `unplaced` what read_records could give to no port."""
    ports = sorted(set().union(*(reading for _, readings in sides for reading in readings)))
    verdicts = collections.Counter(); lines = []
    for port in ports:
        verdict, why = judge([(name, [reading.get(port, []) for reading in readings]) for name, readings in sides])
        verdicts[verdict] += 1
        lines.append(f'page {port}: {verdict}')
        lines += [f'    {line}' for line in why]
    lines += [f'not compared: page {page} of {path}, which told speech under no saved page\'s address' for path, page in sorted(unplaced, key=str)]
    lines.append(f'{len(ports)} pages: ' + ', '.join(f'{verdicts[verdict]} {verdict}' for verdict in VERDICTS))
    return lines


def read_sides(before, after, build):
    """(the sides of `spoken` from their readings folders, the pages of theirs that no port could be given to). The run ends on a folder given twice, which would read as two readings that agree, and on a folder with no
    record of a page under the build, which would pass for readings in which every page is missing, or for none that differs."""
    given = [os.path.realpath(folder) for folder in before + (after or [])]
    if len(set(given)) < len(given): sys.exit('reading_diff.py: a readings folder is given twice: each side takes two readings of its own')
    sides = []; unplaced = set()
    for name, folders in (('before', before), ('after', after)):
        if not folders: continue
        readings = [read_records(folder, build, unplaced) for folder in folders]
        for folder, reading in zip(folders, readings):
            if not reading: sys.exit(f'reading_diff.py: no record of a page under {folder} for the build {build}')
        sides.append((name, readings))
    return sides, unplaced


# ---- the command

def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('units'); p.add_argument('out_a'); p.add_argument('out_b'); p.add_argument('--build')
    p = sub.add_parser('causes'); p.add_argument('out_a'); p.add_argument('readings_a'); p.add_argument('out_b'); p.add_argument('readings_b'); p.add_argument('--build', required=True)
    p = sub.add_parser('spoken'); p.add_argument('--before', nargs=2, required=True, metavar='READINGS'); p.add_argument('--after', nargs=2, metavar='READINGS'); p.add_argument('--build', required=True)
    args = ap.parse_args(argv)
    if args.command == 'spoken':
        print('\n'.join(spoken_report(*read_sides(args.before, args.after, args.build))))
        return 0
    a, b = read_units(args.out_a, args.build), read_units(args.out_b, args.build)
    lines = units_report(a, b)
    if args.command == 'causes': lines += ['', 'cause of each page:'] + causes_report(a, b, read_records(args.readings_a, args.build), read_records(args.readings_b, args.build))
    print('\n'.join(lines))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
