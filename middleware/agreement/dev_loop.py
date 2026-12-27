"""A11-627: the development loop's pure parts. One pass reads the development set (the pages of the committed agreement rounds, SEEN pages) with this working tree's runtime, scores each round with the current measure
(measure_round.sh, round.py, round2_records.py: unchanged) and adds the rounds' figures up. Everything printed here is a DEVELOPMENT figure on seen pages: never the production figure (that is a fresh held-out round).

    python3 dev_loop.py pages  <out.json> <round dir> ...        the union of the rounds' held-out-pages.json `sample`, each page tagged with its round and given the `viewport` its round's records recorded (A11-644)
    python3 dev_loop.py split  <report.json> <pages.json> <out.json>   the page entries of one combined report that are the pages file's
    python3 dev_loop.py pages-file <round dir>                   the round's pages file: frozen-pages.json where it has one, else held-out-pages.json
    python3 dev_loop.py figure <out dir> <round>=<scored dir> ... [--secondary <round> ...] [--set <round>=<label> ...]      sums the rounds' listed readings into <out dir>/dev-figure.json and .txt, the secondary rounds apart, and prints them; exits 3 where a page of a primary round was lost in one build and compared in another (A11-945, lost_pages.py);
                                                                    a round given a --set label (A11-761: a retired exam's) is also summed with the others of its label, so that the figure of each set is printed beside the combined one
    python3 dev_loop.py snapshots <rounds.txt> <round dir>       the folder a round's saved pages are served from (its line's `snapshots=<folder>` under ~/.local/share/a11ign), or nothing where the line has none
    python3 dev_loop.py sweep-plans <pages.json> <out.json> <round dir> ... [--bind <address>]   the step plan the fleet made of each page of these rounds, for AE_SWEEP_PLANS; no file where none of them has one (A11-809)
    python3 dev_loop.py units  <work/held-out> <out.json>        every unit of the fleet's first capture in each reading's agreement.json, in the figure or not (A11-809), and page-status.json beside <out.json>: each page's status there (A11-945)
    python3 dev_loop.py keep   <before dev-figure.json> <after dev-figure.json> [<second run's>]   the keep rule: exit 0 to keep a fix, 1 to drop it; with a second run, on the mean of the two
    python3 dev_loop.py tidy   [--apply | --after-pass] [--area home|tickets|exams]      what the passes of $DEV_LOOP_HOME, the ticket folders and the exam homes keep, and the removal of the rest (A11-904, A11-907, tidy_passes.py)
    python3 dev_loop.py free-space                               says so where the drive of $DEV_LOOP_HOME is low (A11-904)
    python3 dev_loop.py row    <pass> <cause> <pr> <after dev-figure.json> [--before <dev-figure.json>] [--workers n] [--wall t]   one row of the running table

A `<scored dir>` is what `round.py report --out` and `round2_records.py bars` read: it holds held-out-pages.json, the round's records and passive-runs.json, and held-out/<build>/<reading>/{misses,rates}.json.
The shell script (dev_loop.sh) orders the steps; this file holds no step that reads a browser. The measure is not changed here: a class is round2_records' own (`causes`), the figure is round.py's headline."""
import argparse, collections, glob, json, os, shutil, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_viewport             # noqa: E402
import lost_pages                   # noqa: E402
import own_page                     # noqa: E402
import round as scoring            # noqa: E402
import round2_records as records   # noqa: E402
import sweep_plans                 # noqa: E402
try: from monitor import events      # A11-1062: what a pass reports, where it does
except ImportError: events = None

FIGURE_BAR = 93        # percent of units: this ticket's, a margin over the 90% production bar (seen pages flatter the figure)
CLASS_BAR = 1.5        # percent of a reading's units: this ticket's, a margin over the 2% production bar
PRODUCTION_CLASS_BAR = 2
BAND = scoring.BAND    # points: what the same pages moved with nothing changed but the run (round.py)
TOP_CAUSES = 10
DEFAULT_HOME = os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop')      # where DEV_LOOP_HOME names none, as dev_loop.sh has it
DEVELOPMENT = 'development'      # the label of the rounds that no --set names (A11-761 puts a retired exam's rounds under a label of their own)
LINUX = 'devtools-linux'
NARROW = 0.3      # points: a pass decided by less is read twice (the ticket's Decisions)
HEADLINE = 'Development figure on SEEN pages (rounds the fleet read before this loop began), never the production figure; the final exam is a fresh held-out round.'


def report(event, **fields):
    if events: events.emit(event, **fields)


def figure_row(build, label, part):
    """The figure, coverage and misses of `part`, {agreed, units, allUnits?}, as the monitoring keeps them."""
    units = part['units']
    return {'chromium': build, 'set': label, 'percent': 100 * part['agreed'] / units if units else None,
            'coverage': 100 * units / part['allUnits'] if part.get('allUnits') else None, 'misses': units - part['agreed']}


def exam_rows(score_dir, exam):
    """A11-1062: an exam's score as `figure_rows` gives a pass's, for each build: the frozen Linux reading, which the verdict is judged on. Totals alone: nothing of a page or a word is read out of the score."""
    counted = all_units(os.path.join(score_dir, 'frozen', 'work', 'held-out'))
    return [figure_row(build, exam, {**load(os.path.join(score_dir, 'frozen', 'round', 'held-out', build, LINUX, 'rates.json'))['headline'], 'allUnits': readings[LINUX]})
            for build, readings in sorted(counted.items())]


def figure_rows(figure):
    """A11-1062: what the monitoring keeps of a dev-figure.json: for each Linux reading the figure, coverage and misses of each set and of them combined (the secondary rounds as the set `secondary`), and for each
    build whether the figure is valid (no page of it lost)."""
    rows, valid = [], {}
    for r in figure['readings']:
        if r['reading'] != LINUX: continue
        rows += [figure_row(r['build'], label, part) for label, part in r.get('sets', {}).items()] + [figure_row(r['build'], 'combined', r)]
        valid[r['build']] = not any(lost['build'] == r['build'] for lost in figure.get('lostPages', []))
    rows += [figure_row(r['build'], 'secondary', r) for r in figure.get('secondary', []) if r['reading'] == LINUX]
    return rows, valid


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write_json(path, value):
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1); f.write('\n')


# ---- the development pages

def round_name(round_dir): return os.path.basename(os.path.normpath(round_dir))


FROZEN_PAGES = 'frozen-pages.json'      # a round of saved pages (A11-630, frozen_pages.py): its addresses name the snapshot server, which the loop starts for the reading


def round_pages_file(round_dir):
    frozen = os.path.join(round_dir, FROZEN_PAGES)
    return frozen if os.path.exists(frozen) else os.path.join(round_dir, records.PAGES)


def dev_pages(round_dirs):
    """{rule, rounds, sample}: the union of each round's pages file (`round_pages_file`) `sample`, in the order the rounds are given, each page tagged with its round. An address that two rounds hold is refused: a page
    read twice would count twice in the figure."""
    sample, seen = [], {}
    for round_dir in round_dirs:
        name = round_name(round_dir)
        for page in capture_viewport.with_viewports(load(round_pages_file(round_dir)), capture_viewport.records_in_round(round_dir))['sample']:
            if page['address'] in seen: raise ValueError(f"{page['address']} is in {seen[page['address']]} and in {name}")
            seen[page['address']] = name
            sample.append({**page, 'round': name})
    return {'rule': HEADLINE, 'rounds': [round_name(d) for d in round_dirs], 'sample': sample}


def pages_of_round(pages, name): return {'sample': [p for p in pages['sample'] if p['round'] == name]}


# ---- the fleet's step plan of each page (A11-805): without it a list the fleet's sweep stopped on `budget` is compared with nothing, and leaves the figure

def plans_of_rounds(pages, round_dirs, bind=None):
    """{address: plan} of the pages of these rounds whose fleet records give a plan, by the address the browser opens: `bind` in place of `capture-host`, as the pages file it reads names them."""
    found = {}
    for round_dir in round_dirs:
        plans = sweep_plans.plans_for(pages_of_round(pages, round_name(round_dir)), capture_viewport.records_in_round(round_dir))
        found.update({address.replace('//capture-host:', f'//{bind}:') if bind else address: plan for address, plan in plans.items()})
    return found


# ---- every unit the fleet's first capture has, so that the share of them that is in the figure can be told

ALL_UNITS = 'all-units.json'      # beside a scored round's bars: {build: {reading: units}}
PAGE_STATUS = 'page-status.json'  # beside them too (A11-945): {build: {reading: {address: status}}}
LOST_PAGE_EXIT = 3


def agreements(held_out):
    """(build, reading, agreement.json) of each reading under `held_out`. The second run of a reading is not counted again."""
    for path in sorted(glob.glob(os.path.join(held_out, '*', '*', 'agreement.json'))):
        folder = os.path.dirname(path)
        reading = os.path.basename(folder)
        if not reading.endswith('-second'): yield os.path.basename(os.path.dirname(folder)), reading, load(path)


def all_units(held_out):
    """{build: {reading: n}}: the rows of each reading's agreement.json that are a unit of the fleet's first capture (sweep_plans.UNIT_KINDS), in the figure or kept out of it."""
    found = {}
    for build, reading, agreement in agreements(held_out):
        found.setdefault(build, {})[reading] = sum(r['kind'] in sweep_plans.UNIT_KINDS for r in agreement['rows'])
    return found


def page_statuses(held_out):
    """{build: {reading: {address: status}}}: what each reading's agreement.json says of every page."""
    found = {}
    for build, reading, agreement in agreements(held_out):
        found.setdefault(build, {})[reading] = {address: page['status'] for address, page in agreement['status'].items()}
    return found


def with_all_units(bars, scored_dir):
    """The bars of a scored round, each with `allUnits` where the round's count of every unit is beside them (a round scored before A11-809 has none)."""
    path = os.path.join(scored_dir, ALL_UNITS)
    if not os.path.exists(path): return bars
    counts = load(path)
    return [{**b, 'allUnits': counts[b['build']][b['reading']]} for b in bars]


def statuses_beside(scored_dir):
    """A scored round's page-status.json, or None for a round scored before A11-945."""
    path = os.path.join(scored_dir, PAGE_STATUS)
    return load(path) if os.path.exists(path) else None


def with_pages_expected(bars, statuses):
    """The bars of a scored round, each with `expectedPages` where the round's page statuses are known."""
    if statuses is None: return bars
    return [{**b, 'expectedPages': lost_pages.pages_expected(statuses, b['build'], b['reading'])} for b in bars]


# ---- where a round's saved pages are served from

SNAPSHOT_TOKEN = 'snapshots='      # on a line of rounds.txt: `<round dir> [secondary] snapshots=<folder>`; the folder is one under ~/.local/share/a11ign


def snapshot_home(rounds_file, round_dir):
    """The folder name that the line of `rounds_file` for `round_dir` gives as `snapshots=<folder>`, or None where the line has none (the round is served from FROZEN_HOME). A folder name is one path segment: a path is refused."""
    want = os.path.normpath(round_dir)
    with open(rounds_file, encoding='utf-8') as f:
        for line in f:
            fields = line.split()
            if not fields or fields[0].startswith('#') or not (want == os.path.normpath(fields[0]) or want.endswith(os.sep + os.path.normpath(fields[0]))): continue
            for field in fields[1:]:
                if not field.startswith(SNAPSHOT_TOKEN): continue
                folder = field[len(SNAPSHOT_TOKEN):]
                if not folder or folder in ('.', '..') or '/' in folder: raise ValueError(f'{field}: a snapshot folder is one name under ~/.local/share/a11ign')
                return folder
    return None


# ---- a combined report, split by round

def narrowed(report, keep):
    """The report with only the specs `keep` says yes to, and no suite that is left with none."""
    def narrow(suite):
        specs = [s for s in suite.get('specs', []) if keep(s)]
        suites = [n for n in (narrow(s) for s in suite.get('suites', [])) if n]
        return {**suite, 'specs': specs, 'suites': suites} if specs or suites else None
    return {**report, 'suites': [n for n in (narrow(s) for s in report.get('suites', [])) if n]}


def split_report(report, addresses):
    """The report with only the page entries of `addresses`. A Playwright JSON report holds suites, specs and tests; a corpus test is titled `keyboard walk of <address>`, and its attachments name the page too, so the
    entries are kept by the address the test's title ends with."""
    wanted = set(addresses)
    return narrowed(report, lambda spec: spec.get('title', '').removeprefix('keyboard walk of ') in wanted)


# ---- the figure

def sum_readings(rounds):
    """{(build, reading): {agreed, units, pages, rounds: {round: {agreed, units}}, classes: {group: {count, pages}}}} summed over the rounds. `rounds` is [(name, [bars of the round])], the bars `round2_records.bars` gives."""
    out = {}
    for name, found in rounds:
        for b in found:
            row = out.setdefault((b['build'], b['reading']), {'build': b['build'], 'reading': b['reading'], 'agreed': 0, 'units': 0, 'pages': 0, 'rounds': {}, 'classes': {}, 'fleetDiffers': 0, 'unfinishedSweeps': 0})
            row['agreed'] += b['agreed']; row['units'] += b['units']; row['pages'] += b['pages']
            row['fleetDiffers'] += (b['fleetDiffers'] or {}).get('units', 0)
            row['unfinishedSweeps'] += (b.get('unfinishedSweeps') or {}).get('units', 0)      # a round made before A11-712's rule says none
            row['rounds'][name] = {'agreed': b['agreed'], 'units': b['units'], 'pages': b['pages'], **total_field('allUnits', b.get('allUnits')), **total_field('expectedPages', b.get('expectedPages'))}
            for c in b['classes']:
                k = row['classes'].setdefault(c['group'], {'count': 0, 'pages': {}})
                k['count'] += c['count']
                for address, n in c['pages'].items(): k['pages'][address] = k['pages'].get(address, 0) + n
    return out


def broken_runtimes(run):
    """How the runtimes of a reading's workers failed (`run.json`), such as by being killed at the memory cap. The pages such a worker read afterwards have no lists predicted of them, so the reading's figure says nothing of the runtime."""
    return [worker['failure'] for worker in run.get('workers', []) if worker.get('failure')]


SUITE_OF_A_PROJECT = ('tests', 'pages', 'serve.mjs', '*.config.ts')      # what of sample-suite a project runs: its `package.json` and `node_modules` are its own


def copy_suite(suite, project):
    """The tests, pages and configurations of `suite` in the place of those `project` holds."""
    for pattern in SUITE_OF_A_PROJECT:
        for source in glob.glob(os.path.join(suite, pattern)):
            target = os.path.join(project, os.path.basename(source))
            if os.path.isdir(source): shutil.rmtree(target, ignore_errors=True); shutil.copytree(source, target)
            else: shutil.copy(source, target)


def only_ports(pages, ports):
    """`pages` narrowed to the saved pages served on `ports`, in the list's order; a port the set does not hold is refused."""
    held = {urllib.parse.urlsplit(p['address']).port: p for p in pages['sample']}
    unknown = [port for port in ports if port not in held]
    if unknown: raise ValueError(f"no page of the set is served on port {', '.join(map(str, unknown))}")
    return {**pages, 'sample': [p for p in pages['sample'] if urllib.parse.urlsplit(p['address']).port in ports]}


def sizes_of(total, size):
    """Files of `size` pages each, the last one with what is left."""
    return [min(size, total - start) for start in range(0, total, size)]


def dealt_into(total, files):
    """`files` files of near-equal size, fewer where there are fewer pages."""
    files = min(files, total)
    return [total // files + (n < total % files) for n in range(files)]


def write_batches(pages_file, number, folder, split=sizes_of):
    """The pages of `pages_file` in files under `folder`, in order, for one run of the suite each; their names. `split(total, number)` gives the pages of each file."""
    with open(pages_file, encoding='utf-8') as f: listed = json.load(f)
    pages = listed if isinstance(listed, list) else listed['sample']
    names, start = [], 0
    for n, size in enumerate(split(len(pages), number)):
        names.append(os.path.join(folder, f'pages-{n:03}.json'))
        with open(names[-1], 'w', encoding='utf-8') as f: json.dump([{**page, 'number': start + n + 1} for n, page in enumerate(pages[start:start + size])], f)
        start += size
    return names


SUMMED = ('wallMs', 'drainMs', 'tests', 'flags', 'lostEvents', 'recordsOutsideAnyTest')      # of a run summary: what adds up over runs


def without_superseded(reports):
    """`reports`, each without the tests of the pages that a later one has a prediction of: a page read again (own_page.py, A11-1064) has one test, its second, in a live reading and in a replay of it."""
    later, kept = set(), []
    for report in reversed(reports):
        kept.append(narrowed(report, lambda spec: spec.get('title', '').removeprefix('keyboard walk of ') not in later) if later else report)
        later |= {address for address, spec in own_page.specs(report) if own_page.prediction_in(spec)}
    return kept[::-1]


def merge_runs(reports, runs):
    """The one report and run summary of several runs of the suite, a later run's reading of a page taking the place of an earlier one's."""
    report = {**reports[0], 'suites': [suite for each in without_superseded(reports) for suite in each.get('suites', [])]}
    run = {**runs[0], 'workers': [worker for each in runs for worker in each.get('workers', [])]}
    for key in SUMMED:
        if key in run: run[key] = sum(each.get(key) or 0 for each in runs)
    return report, run


def merge_folders(folders, results):
    """`merge_runs` of the `report.json` and `run.json` kept in `folders`, written as a suite's run leaves them under `results`."""
    def load(folder, name):
        with open(os.path.join(folder, name), encoding='utf-8') as f: return json.load(f)
    report, run = merge_runs([load(d, 'report.json') for d in folders], [load(d, 'run.json') for d in folders])
    os.makedirs(os.path.join(results, 'announcement-emulator'), exist_ok=True)
    for path, value in (('report.json', report), (os.path.join('announcement-emulator', 'run.json'), run)):
        with open(os.path.join(results, path), 'w', encoding='utf-8') as f: json.dump(value, f)


def rate(agreed, units): return 100 * agreed / units if units else 0.0


def total_of(parts, key):
    """The sum of the parts' `key`, or None where one of them has no count: a sum that leaves a round out would tell a share of the wrong whole."""
    counts = [part.get(key) for part in parts]
    return sum(counts) if counts and None not in counts else None


def total_field(key, total):
    """The `key` entry (`allUnits`, `expectedPages`) of a row or a set, absent where there is no total to tell."""
    return {} if total is None else {key: total}


def reading_summary(row):
    """The figure of a summed reading against 93% and its classes against 1.5% and 2%, largest first."""
    classes = sorted(({'group': g, 'count': c['count'], 'pages': dict(sorted(c['pages'].items(), key=lambda p: (-p[1], p[0])))} for g, c in row['classes'].items()), key=lambda c: (-c['count'], c['group']))
    units = row['units']
    over = [c for c in classes if 100 * c['count'] > CLASS_BAR * units]
    over_production = [c for c in classes if 100 * c['count'] > PRODUCTION_CLASS_BAR * units]
    return {**{k: row[k] for k in ('build', 'reading', 'agreed', 'units', 'pages', 'rounds', 'fleetDiffers', 'unfinishedSweeps')}, **{k: v for key in ('allUnits', 'expectedPages') for k, v in total_field(key, total_of(row['rounds'].values(), key)).items()}, 'rate': round(rate(row['agreed'], units), 2), 'figureMet': 100 * row['agreed'] >= FIGURE_BAR * units and units > 0,
            'classes': classes, 'over': over, 'overProduction': over_production, 'classMet': not over, 'top': classes[:TOP_CAUSES]}


def dev_figure(rounds):
    """The development figure of every reading: [reading summaries], by reading and then build."""
    summed = sum_readings(rounds)
    return sorted((reading_summary(r) for r in summed.values()), key=lambda r: (r['reading'], r['build']))


def with_sets(readings, set_of):
    """The readings, each with `sets`: {label: {agreed, units, pages}} summed over the rounds that `set_of` ({round: label}) gives the label; a round it does not name is the `development` set. A reading whose rounds are all one set has
    one entry, and the text says nothing apart then."""
    out = []
    for r in readings:
        grouped = {}
        for name, v in r['rounds'].items(): grouped.setdefault(set_of.get(name, DEVELOPMENT), []).append(v)
        sets = {label: {**{k: sum(v[k] for v in parts) for k in ('agreed', 'units', 'pages')}, **total_field('allUnits', total_of(parts, 'allUnits'))} for label, parts in grouped.items()}
        out.append({**r, 'sets': sets})
    return out


def met(readings): return bool(readings) and all(r['figureMet'] and r['classMet'] for r in readings)


def share(count, units): return f'{100 * count / units:.1f}%' if units else 'n/a'


def pages_text(pages, top=4):
    items = list(pages.items())
    return ', '.join(f'{a} ({n})' for a, n in items[:top]) + (f', and {len(items) - top} more' if len(items) > top else '')


def pages_compared_text(reading_):
    """The pages compared, beside the pages expected (A11-945) where every round of the sum has its page statuses."""
    expected = f" of {reading_['expectedPages']}" if 'expectedPages' in reading_ else ''
    return f"{reading_['pages']}{expected} pages compared"


def in_figure_text(part):
    """The second number of a pass (A11-809): the share of the fleet's units that are in the figure. A figure that rose because units left it is not a gain."""
    if 'allUnits' not in part: return ''
    return f"; {part['units']} of the fleet's {part['allUnits']} units = {share(part['units'], part['allUnits'])} in the figure"


def figure_text(readings, label='', headline=True):
    """What a pass prints: for each reading the figure against 93%, each round's own beside the sum, every class above 1.5% and the top miss causes. The first line says what these figures are."""
    lines = [*([HEADLINE] if headline else []), *([label] if label else [])]
    for r in readings:
        lines.append(f"\n{r['build']} {r['reading']}: {r['agreed']} of {r['units']} units = {share(r['agreed'], r['units'])} against {FIGURE_BAR}%: {'met' if r['figureMet'] else 'not met'} ({pages_compared_text(r)}){in_figure_text(r)}")
        lines.append('  by round: ' + ', '.join(f"{name} {share(v['agreed'], v['units'])} ({v['agreed']}/{v['units']})" for name, v in r['rounds'].items()))
        if len(r.get('sets', {})) > 1: lines.append('  by set: ' + ', '.join(f"{kind} {share(v['agreed'], v['units'])} ({v['agreed']}/{v['units']}, {v['pages']} pages{in_figure_text(v)})" for kind, v in r['sets'].items()) + f", combined {share(r['agreed'], r['units'])}")
        lines.append(f"  outside the figure, counted: {r['fleetDiffers']} units `fleet-differs` (the fleet's two captures disagree), {r['unfinishedSweeps']} units of sweeps the fleet did not finish (`unfinished-sweep`)")
        lines.append(f"  classes over {CLASS_BAR}%: {len(r['over'])}; over {PRODUCTION_CLASS_BAR}%: {len(r['overProduction'])}: {'met' if r['classMet'] else 'not met'}")
        lines.extend(f"    over {CLASS_BAR}%: `{c['group']}` {c['count']} units = {share(c['count'], r['units'])}, on {pages_text(c['pages'])}" for c in r['over'])
        lines.append(f'  top {TOP_CAUSES} miss causes:')
        lines.extend(f"    {c['count']:5d} {share(c['count'], r['units']):>6}  {c['group']}, on {pages_text(c['pages'], 3)}" for c in r['top'])
    return '\n'.join(lines)


# ---- the keep rule

def by_reading(readings): return {(r['build'], r['reading']): r for r in readings}


def class_shares(reading_): return {c['group']: 100 * c['count'] / reading_['units'] for c in reading_['classes']}


def class_regressions(before, after):
    """The classes of `after` whose share of the reading's units rose by more than BAND points over `before`'s (a class that is new counts from zero), as reasons."""
    b, a = by_reading(before), by_reading(after)
    reasons = []
    for k in sorted(set(b) & set(a)):
        earlier = class_shares(b[k])
        for group, share_now in class_shares(a[k]).items():
            worse = round(share_now - earlier.get(group, 0.0), 6)      # a share that rose by exactly BAND is not over it, whatever the float says
            if worse > BAND: reasons.append(f"{k[0]} {k[1]}: class `{group}` rose by {worse:.2f} points (more than {BAND})")
    return reasons


def share_fell(before, after):
    """Whether less of the fleet's units is in the figure than before (compared as whole numbers); False where either figure has no count of every unit."""
    if 'allUnits' not in before or 'allUnits' not in after: return False
    return after['units'] * before['allUnits'] < before['units'] * after['allUnits']


def rounds_of(reading_): return ', '.join(sorted(reading_['rounds']))


def keep_decision(before, after):
    """(keep, reasons): keep a fix only when the Linux figure rises on at least one build and falls on neither, and no class's share of a reading's units rises by more than BAND points. `before` and `after` are
    the readings of two dev-figure.json files. A reading only one side has is not compared."""
    b, a = by_reading(before), by_reading(after)
    shared = sorted(k for k in b if k in a and k[1] == LINUX)
    if not shared: return False, ['no Linux reading is in both figures']
    other_pages = next((k for k in shared if rounds_of(b[k]) != rounds_of(a[k])), None)
    if other_pages: return False, [f'the figures are of different rounds ({rounds_of(b[other_pages])}; {rounds_of(a[other_pages])}): they are not compared']
    moves = {k: rate(a[k]['agreed'], a[k]['units']) - rate(b[k]['agreed'], b[k]['units']) for k in shared}
    reasons = [f'{k[0]} {k[1]} fell by {-m:.2f} points' for k, m in moves.items() if m < 0]
    reasons += [f'{k[0]} {k[1]}: the share of the fleet\'s units in the figure fell ({share(b[k]["units"], b[k]["allUnits"])} -> {share(a[k]["units"], a[k]["allUnits"])}, {b[k]["units"]} -> {a[k]["units"]} units)'
                for k in shared if share_fell(b[k], a[k])]
    reasons += [f'{k[0]} {k[1]}: fewer pages are compared ({b[k]["pages"]} -> {a[k]["pages"]}): the units of a page that is not compared are in neither number' for k in shared if a[k]['pages'] < b[k]['pages']]
    if not any(m > 0 for m in moves.values()): reasons.append('the figure rose on no Linux build')
    reasons += class_regressions(before, after)
    return not reasons, reasons


def decided_narrowly(before, after):
    """True when the figure moved by less than NARROW points on every shared Linux reading: one reading does not decide it, and the change is judged on the mean of two."""
    b, a = by_reading(before), by_reading(after)
    shared = [k for k in b if k in a and k[1] == LINUX]
    return bool(shared) and all(round(abs(rate(a[k]['agreed'], a[k]['units']) - rate(b[k]['agreed'], b[k]['units'])), 6) < NARROW for k in shared)      # rounded: 90.3 - 90.0 is not under 0.3


def class_count(reading_, group): return next((c['count'] for c in reading_['classes'] if c['group'] == group), 0)


def mean_figure(first, second):
    """The two runs of one pass as one figure: each reading's agreed and units are averaged (rounded), its classes' counts too."""
    one, two = by_reading(first), by_reading(second)
    out = []
    for k in sorted(set(one) & set(two)):
        x, y = one[k], two[k]
        groups = set(c['group'] for c in x['classes']) | set(c['group'] for c in y['classes'])
        classes = sorted(({'group': g, 'count': round((class_count(x, g) + class_count(y, g)) / 2), 'pages': {}} for g in groups), key=lambda c: (-c['count'], c['group']))
        both = {k: round((x[k] + y[k]) / 2) for k in ('agreed', 'units', 'allUnits') if k in x and k in y}
        out.append({**x, **both, 'classes': [c for c in classes if c['count']]})
    return out


# ---- the table

TABLE_HEAD = ('| pass | cause (fixed, or dropped) | PR | Linux 160 before -> after | Linux 159 before -> after | classes over 1.5% (over 2%) | workers, wall time |\n'
              '|---|---|---|---|---|---|---|')


def table_row(number, cause, pr, before, after, workers, wall):
    """One row of the running table: the figure of each Linux build before and after, the classes over 1.5% (and over 2%, as the ticket asks) on the Linux readings after, the workers and the wall time. `before` may be None
    (pass 0 has no figure before it)."""
    def figure(build):
        a = next((r for r in after if r['reading'] == LINUX and r['build'].startswith(build)), None)
        b = next((r for r in before or [] if r['reading'] == LINUX and r['build'].startswith(build)), None)
        if not a: return 'not read'
        return (f"{share(b['agreed'], b['units'])} -> " if b else '') + f"{share(a['agreed'], a['units'])}"
    linux = [r for r in after if r['reading'] == LINUX]
    over = ', '.join(f"{r['build'].split('.')[0]}: {len(r['over'])} ({len(r['overProduction'])})" for r in linux)
    return f"| {number} | {cause} | {pr} | {figure('160')} | {figure('159')} | {over} | {workers}, {wall} |"


# ---- the commands

def loop_home(): return os.environ.get('DEV_LOOP_HOME') or os.path.expanduser(DEFAULT_HOME)


def tidy_module():
    import tidy_passes      # here: it takes only_pages.py's last full pass, which imports this module
    return tidy_passes


def figures_of(rounds, secondary=(), set_of=None):
    """(primary readings, secondary readings, text) of [(round name, bars)]: the rounds named in `secondary` are summed apart and reported after the others, which are the set a fix is judged on (the owner's decision of
    2026-12-15: the older rounds' captures are stale, so they are reported and never accept or reject a fix)."""
    judged = [r for r in rounds if r[0] not in secondary]; reported = [r for r in rounds if r[0] in secondary]
    primary_readings, secondary_readings = with_sets(dev_figure(judged), set_of or {}), with_sets(dev_figure(reported), set_of or {})
    text = figure_text(primary_readings, f"PRIMARY set ({', '.join(name for name, _ in judged)}), the one a fix is judged on:" if reported else '')
    if reported: text += '\n\n' + figure_text(secondary_readings, f"SECONDARY set ({', '.join(name for name, _ in reported)}): reported, never used to accept or reject a fix:", headline=False)
    return primary_readings, secondary_readings, text


def figure_command(out_dir, scored, secondary=(), set_of=None):
    """Sums the scored rounds, writes <out>/dev-figure.json (`readings` are the primary set's, `secondary` the others') and dev-figure.txt, and returns the text. A page of a primary round that was lost in one build makes the
    figure not met and says so first; one of a secondary round is listed only, since those rounds never judge a fix."""
    statuses = {name: statuses_beside(path) for name, path in scored}
    readings, secondary_readings, text = figures_of([(name, with_pages_expected(with_all_units(records.bars(path), path), statuses[name])) for name, path in scored], secondary, set_of)
    judged, reported = lost_by_set(statuses, secondary)
    text = text_with_lost(text, judged, reported)
    over = [row for name, found in statuses.items() if found for row in lost_pages.over_memory_in_round(name, found)]
    if over: text = '\n'.join([text, '', f'Pages {lost_pages.OVER_MEMORY} (no unit of them is agreed or missed):', *lost_pages.lines_of(over)])
    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, 'dev-figure.json'), {'note': HEADLINE, 'readings': readings, 'secondary': secondary_readings, 'met': met(readings) and not judged, 'lostPages': judged, 'secondaryLostPages': reported, 'overMemoryPages': over})
    with open(os.path.join(out_dir, 'dev-figure.txt'), 'w', encoding='utf-8') as f: f.write(text + '\n')
    return text


def lost_by_set(statuses, secondary):
    """(the lost pages of the primary rounds, those of the secondary ones) of {round name: its page statuses, or None}."""
    lost = [row for name, found in statuses.items() if found for row in lost_pages.lost_in_round(name, found)]
    return [row for row in lost if row['round'] not in secondary], [row for row in lost if row['round'] in secondary]


def text_with_lost(text, judged, reported):
    """The figure's text with the lost pages of the primary rounds above it and those of the secondary rounds below it."""
    if judged:
        count = lost_pages.count_of(judged)
        headline = f"FIGURE NOT VALID: {count} {'page was' if count == 1 else 'pages were'} lost in one build and compared in the other"
        text = '\n'.join([headline, *lost_pages.lines_of(judged), '', text])
    if reported:
        text = '\n'.join([text, '', 'Pages of the SECONDARY set lost in one build and compared in the other (listed; they do not fail the figure):', *lost_pages.lines_of(reported)])
    return text


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('pages'); p.add_argument('out'); p.add_argument('rounds', nargs='+')
    sub.add_parser('pages-file').add_argument('round')
    o = sub.add_parser('only', help="narrow a pages file to the saved pages on these ports"); o.add_argument('pages'); o.add_argument('ports', type=lambda text: [int(p) for p in text.split(',')])
    s = sub.add_parser('split'); s.add_argument('report'); s.add_argument('pages'); s.add_argument('out')
    f = sub.add_parser('figure'); f.add_argument('out'); f.add_argument('scored', nargs='+', metavar='ROUND=DIR'); f.add_argument('--secondary', action='append', default=[], metavar='ROUND', help='a round that is reported apart and never judges a fix')
    f.add_argument('--set', action='append', default=[], metavar='ROUND=LABEL', help="the set a round is summed in beside the combined figure (A11-761's retired exam)")
    w = sub.add_parser('sweep-plans', help="the fleet's step plans, for AE_SWEEP_PLANS"); w.add_argument('pages'); w.add_argument('out'); w.add_argument('rounds', nargs='+'); w.add_argument('--bind')
    n = sub.add_parser('units', help="every unit of the fleet's first capture in each reading"); n.add_argument('held_out'); n.add_argument('out')
    sn = sub.add_parser('snapshots', help="the folder a round's saved pages are served from"); sn.add_argument('rounds_file'); sn.add_argument('round')
    sub.add_parser('whole', help="refuse a reading in which a worker's runtime failed").add_argument('run')
    e = sub.add_parser('exam-figure', help="tell the monitoring an exam's score (A11-1062)"); e.add_argument('score'); e.add_argument('exam')
    u = sub.add_parser('suite', help="put the tests of now in a project made earlier"); u.add_argument('suite'); u.add_argument('project')
    b = sub.add_parser('batches', help="the pages in files of a few each"); b.add_argument('pages'); b.add_argument('size', type=int); b.add_argument('folder'); b.add_argument('--count', action='store_true', help='`size` is the number of files')
    m = sub.add_parser('merge', help="one report and run summary of several runs"); m.add_argument('results'); m.add_argument('folders', nargs='+')
    k = sub.add_parser('keep'); k.add_argument('before'); k.add_argument('after'); k.add_argument('again', nargs='?', help="the pass's second run: the fix is judged on the mean of the two")
    t = sub.add_parser('row'); t.add_argument('number'); t.add_argument('cause'); t.add_argument('pr'); t.add_argument('after'); t.add_argument('--before'); t.add_argument('--workers', default='8'); t.add_argument('--wall', default='n/a')
    t = sub.add_parser('tidy', help='list what is kept and what can go'); y = t.add_mutually_exclusive_group(); y.add_argument('--apply', action='store_true', help='remove it'); y.add_argument('--after-pass', action='store_true', help="dev_loop.sh's, at the end of a pass"); t.add_argument('--area', choices=('home', 'tickets', 'exams'), help='one area only; --apply alone removes from home')
    sub.add_parser('free-space', help='say so where the drive is low')
    a = ap.parse_args(argv)
    if a.command == 'pages':
        pages = dev_pages(a.rounds); write_json(a.out, pages)
        print(f"{len(pages['sample'])} development pages from {', '.join(pages['rounds'])}")
    elif a.command == 'tidy': return tidy_module().tidy(loop_home(), a.apply, a.after_pass, a.area)
    elif a.command == 'free-space': return tidy_module().free_space(loop_home())
    elif a.command == 'pages-file': print(round_pages_file(a.round))
    elif a.command == 'only':
        try: narrowed = only_ports(load(a.pages), a.ports)
        except ValueError as refused: print(f'dev_loop.py: {refused}', file=sys.stderr); return 2
        write_json(a.pages, narrowed); print(f"--only: {len(narrowed['sample'])} of them are read")
    elif a.command == 'sweep-plans':
        plans = plans_of_rounds(load(a.pages), a.rounds, a.bind)
        if plans: write_json(a.out, plans)
        print(f"{len(plans)} pages have a step plan in their fleet records: {'the lists of those that stopped on budget are walked as the fleet walked them' if plans else 'no list is walked under a plan'}")
    elif a.command == 'units':
        write_json(a.out, all_units(a.held_out)); write_json(os.path.join(os.path.dirname(a.out), PAGE_STATUS), page_statuses(a.held_out))
    elif a.command == 'split':
        write_json(a.out, split_report(load(a.report), [p['address'] for p in load(a.pages)['sample']]))
    elif a.command == 'figure':
        print(figure_command(a.out, [spec.split('=', 1) for spec in a.scored], a.secondary, dict(spec.split('=', 1) for spec in a.set)))
        figure = load(os.path.join(a.out, 'dev-figure.json'))
        rows, valid = figure_rows(figure)
        report('figure', source='pass', rows=rows, valid=valid)
        if figure['lostPages']: return LOST_PAGE_EXIT
    elif a.command == 'exam-figure': report('figure', source='exam', rows=exam_rows(a.score, a.exam), valid={})
    elif a.command == 'snapshots': print(snapshot_home(a.rounds_file, a.round) or '')
    elif a.command == 'whole':
        broken = broken_runtimes(load(a.run))
        if broken:
            report('discarded', reason='runtime-failed')
            print(f"{len(broken)} of the reading's workers lost their runtime ({', '.join(sorted(set(broken)))})"); return 1
    elif a.command == 'suite': copy_suite(a.suite, a.project)
    elif a.command == 'batches': print('\n'.join(write_batches(a.pages, a.size, a.folder, dealt_into if a.count else sizes_of)))
    elif a.command == 'merge': merge_folders(a.folders, a.results)
    elif a.command == 'row':
        print(table_row(a.number, a.cause, a.pr, load(a.before)['readings'] if a.before else None, load(a.after)['readings'], a.workers, a.wall))
    else:
        before, after = (load(path)['readings'] for path in (a.before, a.after))
        if a.again: after = mean_figure(after, load(a.again)['readings'])
        keep, reasons = keep_decision(before, after)
        again = decided_narrowly(before, after)
        print('keep' if keep else 'drop'); [print(' ', r) for r in reasons]
        if again and not a.again: print(f'  decided by under {NARROW} points: judge it on the mean of two runs')
        return 0 if keep else 1
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
