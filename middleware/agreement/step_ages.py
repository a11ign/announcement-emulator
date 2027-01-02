"""The page's age at each step of the walk, the box against Foresay (A11-1230).

    python3 step_ages.py --round <round dir>... --reading <name>=<report.json>[,<report.json>...]... [--ports <n,n,...>] --out <table.md>

A round dir holds the box's records (`fleet-records.tar.gz`). A reading is the Playwright reports of one pass (`work/<round>/report-<build>.json` of a dev-loop pass), named as its columns are to be, the "after" one
last: each of its walks attached `test-moments.json` (sample-suite/tests/corpus/moments.ts). The box's ages are of its first capture, with the second beside it (capture_viewport.py `recorded_moments`). Each row of the
last reading that is more than TOLERANCE_MS from the first capture says why, and the rows of one reason are counted together. No page's text is read or written."""
import argparse, collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))      # q3 last: it has a measure.py of its own
import capture_fleet       # noqa: E402
import capture_viewport    # noqa: E402
import sweep_plans         # noqa: E402
import round2_records      # noqa: E402
import silent_readings     # noqa: E402

TOLERANCE_MS = 100
RECORD = re.compile(r'capture-host-(\d+)-.*\.f(\d+)\.json')      # capture_fleet.py file_name of a saved page: its port is the page's number
KINDS = {f'{label} list': label for label in ('heading', 'landmark', 'link', 'formField', 'list', 'frame', 'graphic')}      # in the order the lists are walked
STEPS = {'lists': 'lists', **KINDS, 'first Tab': 'tab', 'later Tabs': 'tab', 'Escape': 'escape', 'typing': 'typing'}      # a row's kind of step, and what a walk and `moments` call it
REPORTED = 'predicted-nvda-speech.json'      # the attachment of a test that holds its sweeps (foresay-playwright/src/format.ts)
LATE, EARLY, NOT_MADE = 'the walk came to the step after its age', 'the step was made before its age, with no wait for it', 'the walk did not make the step'
AGAIN = 'Pages whose paced walk ran out of its step plan (the ages are of that walk; the kinds it did not finish are listed by a second one, which waits for none)'


def box_ages(round_dir):
    """{port: [the moments of the first capture, of the second]} of the pages of one round."""
    held = round2_records.records_in(round_dir)
    found = collections.defaultdict(lambda: [None] * capture_fleet.PASSES)
    for name, body in held.items():
        named = RECORD.fullmatch(name)
        if named: found[int(named[1])][int(named[2]) - 1] = box_moments(json.loads(body))
    return dict(found)


def box_moments(record):
    """capture_viewport.py `recorded_moments` of a record, with the age at which it began each kind of list under that kind (`KINDS`)."""
    moments = capture_viewport.recorded_moments(record)
    return moments and {**moments, **sweep_plans.start_ages(record)}


def kind_ages(result):
    """The page's ages at which one walk began each kind of list, as its report says (`kindAges`: the box's age and its own). None with `scrollAsNvda` off."""
    report = silent_readings.attachment(result, REPORTED)
    asked = [sweep for sweep in (report or {}).get('sweeps', []) if sweep.get('trigger') == 'asked' and 'kindAges' in (sweep.get('planned') or {})]
    if not asked: return []
    planned = asked[-1]['planned']
    again = {'again': True} if planned.get('listedAgain') else {}
    return [{'step': kind, 'age': own, **again} for kind, (_, own) in planned['kindAges'].items()]


def walk_ages(reports):
    """{(port, build): [the ages one walk attached]}, the last result of a page that was read again."""
    found = {}
    for path in reports:
        build = os.path.basename(path).removeprefix('report-').removesuffix('.json')
        with open(path, encoding='utf-8') as f: report = json.load(f)
        for suite in report.get('suites', []):
            for title, _, result in silent_readings.results(suite):
                ages = silent_readings.attachment(result, 'test-moments.json')
                if ages is not None: found[(silent_readings.page_of(title), build)] = ages + kind_ages(result)
    return found


def box_cell(moments, kind, press):
    """The box's age at `kind`, or at its press `press`, in ms; None where it has none."""
    if moments is None: return None
    if STEPS[kind] == 'tab':
        tabs = moments.get('tabs') or []
        return tabs[press] if press < len(tabs) else None
    return moments.get(STEPS[kind])


def box_press(made):
    """The box's press that a step of a walk is: the walk's own number, unless the walk found that it started elsewhere than the box's (moments.ts `Pace.landed`, A11-1234)."""
    return made.get('box', made.get('press', 0))


def age_at(ages, kind, press):
    """One walk's age at `kind`, or at the box's press `press` of Tab; None where it made no such step."""
    return next((a['age'] for a in ages if a['step'] == STEPS[kind] and box_press(a) == press), None)


def worst_press(ages, box):
    """The press after the first at which one walk is furthest from the box's; the second where it pressed none the box did."""
    off = {p: abs(a['age'] - box_cell(box, 'later Tabs', p)) for a in ages if a['step'] == 'tab' and (p := box_press(a)) > 0 and box_cell(box, 'later Tabs', p) is not None}
    return max(off, key=off.get) if off else 1


def reason(age, asked):
    if age is None: return NOT_MADE
    if abs(age - asked) <= TOLERANCE_MS: return ''
    return LATE if age > asked else EARLY


def rows(boxes, readings, ports=None):
    """[{page, build, kind, press, box, second, ages: {reading: ms}, reason}] for each step the box's first capture made, of each page the last reading walked. Every reading of a row is of one step: of the later
    Tabs, the press at which the last reading is furthest from the box's."""
    last = list(readings)[-1]
    found = []
    for port, build in sorted(readings[last]):
        if port not in boxes or (ports and port not in ports): continue
        first, second = boxes[port]
        for kind in STEPS:
            press = worst_press(readings[last][(port, build)], first) if kind == 'later Tabs' else 0
            box = box_cell(first, kind, press)
            if box is None: continue
            ages = {name: age_at(walks.get((port, build), []), kind, press) for name, walks in readings.items()}
            if kind in KINDS and set(ages.values()) == {None}: continue      # no reading walked the kinds one by one
            again = kind in KINDS and any(a.get('again') for a in readings[last].get((port, build), []))
            found.append({'page': port, 'build': build, 'kind': kind, 'press': press, 'box': box, 'second': box_cell(second, kind, press), 'ages': ages, 'reason': reason(ages[last], box), **({'again': True} if again else {})})
    return found


def seconds(ms): return '' if ms is None else f'{ms / 1000:.1f}'


def table(found, names):
    lines = [f"| Page | Build | Step | Box f1, s | Box f2, s | {' | '.join(f'{name}, s' for name in names)} | Why over {TOLERANCE_MS} ms |", '|' + '---|' * (6 + len(names))]
    for row in found:
        step = f"Tab {row['press'] + 1}" if row['kind'] == 'later Tabs' else row['kind']
        lines.append(f"| {row['page']} | {row['build']} | {step} | {seconds(row['box'])} | {seconds(row['second'])} | {' | '.join(seconds(row['ages'][name]) for name in names)} | {row['reason']} |")
    within = {name: sum(1 for row in found if row['ages'][name] is not None and abs(row['ages'][name] - row['box']) <= TOLERANCE_MS) for name in names}
    lines += ['', f"Within {TOLERANCE_MS} ms of the first capture, of {len(found)} rows: " + ', '.join(f'{name} {n}' for name, n in within.items()) + '.']
    for why, count in collections.Counter(row['reason'] for row in found if row['reason']).most_common(): lines.append(f'Over, {why}: {count} rows.')
    again = sorted({row['page'] for row in found if row.get('again')})
    if again: lines.append(f"{AGAIN}: {', '.join(map(str, again))}.")
    return '\n'.join(lines) + '\n'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('--round', action='append', required=True); ap.add_argument('--reading', action='append', required=True)
    ap.add_argument('--ports'); ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    boxes = {}
    for round_dir in a.round: boxes.update(box_ages(round_dir))
    readings = {name: walk_ages(reports.split(',')) for name, reports in (spec.split('=', 1) for spec in a.reading)}
    found = rows(boxes, readings, {int(port) for port in a.ports.split(',')} if a.ports else None)
    with open(a.out, 'w', encoding='utf-8') as f: f.write(table(found, list(readings)))
    print(f'{len(found)} rows in {a.out}')
    return 0 if found else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
