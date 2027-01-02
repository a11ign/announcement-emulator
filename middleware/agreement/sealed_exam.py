"""A11-1293: an exam on pages that were sealed at a wide set's split (results/production-exam-9/rule.md). What exam 8's tools do not do: take the exam's pages out of the sealed lists by their addresses alone, cut
the capture jobs, and make the committed figures. Nothing here prints or commits an address, a title or speech (ADR 0047).

    python3 sealed_exam.py take   <sealed dir> <split results dir> <exam home> <results dir>     the first 50 sealed pages in the order of the SHA-256 of the seed and the live address, copied to the home; selection.json
    python3 sealed_exam.py parts  <frozen-pages-real.json> <out dir> [--first 10]                part-1.json (the timed ones) and part-2.json (the rest), for `fleet capture submit --pages`
    python3 sealed_exam.py retry  <frozen-gate.json> <records dir> <frozen-pages-real.json> <out.json>    the pages whose captures are made once more: a failed one, or a load that did not end
    python3 sealed_exam.py report <exam home> <results dir> --worker <release> [--jobs <id> ...]  figures.json, coverage.json and each build's rates.json (counts only), and the README's tables
"""
import argparse, collections, glob, hashlib, json, os, shutil, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exam_interval       # noqa: E402
import nvda_rules       # noqa: E402
import production_exam as exam       # noqa: E402
import set_aside       # noqa: E402
import sweep_plans       # noqa: E402
import wide_set       # noqa: E402

NAME = 'production-exam-9'
SEED = 'exam-9:'
BATCHES = ('a', 'b', 'c', 'd')
SEALED, TAKEN, TIMED = 99, 50, 10
INTERVAL_SEED = 20270102
BUILDS = ('160.0.8195.19', '159.0.8154.6')
READING = 'devtools-linux'
# the setting of `scrollAsNvda` -> the score folder of the exam's home that holds it (production_exam.sh)
SCORES = {'off': 'score', 'on': 'score-scrolled'}
RETRIED = (exam.NOT_CAPTURED, exam.LOAD_DID_NOT_END)
NO_RULE = 'no rule found'
# what of the scorer's rates.json is counts alone
COUNTS_OF_RATES = ('heldOut', 'pages', 'headline', 'ceiling', 'byChannel', 'headlineWithFleetDiffers')


def refuse(why): raise SystemExit(f'sealed_exam.py: {why}: nothing was written')


# ---- the pages

def order(pages): return sorted(pages, key=lambda page: hashlib.sha256((SEED + page['live']).encode()).hexdigest())


def sealed_pages(sealed, splits):
    """{live address: (page, batch folder)} of every sealed page, from lists that are the ones the split committed."""
    found = {}
    for batch in BATCHES:
        folder = os.path.join(sealed, batch)
        listed = os.path.join(folder, wide_set.SEALED_LIST)
        if wide_set.sha256_of(listed) != exam.load(os.path.join(splits, f'split-{batch}.json'))['sealedListSha256']: refuse(f'the sealed list of batch {batch} is not the one its split committed')
        for page in exam.load(listed)['sample']: found[page['live']] = (page, folder)
    if len(found) != SEALED: refuse(f'{len(found)} sealed pages, not {SEALED}')
    return found


def group(pages):
    """A count, a count by category and one SHA-256 over the sorted live addresses. No hash of a single address: the candidates are public, so it would name the page."""
    listed = ''.join(f"{address}\n" for address in sorted(page['live'] for page in pages))
    return {'pages': len(pages), 'category': dict(sorted(collections.Counter(page['category'] for page in pages).items())), 'sha256': hashlib.sha256(listed.encode()).hexdigest()}


def copies_of(pages, found):
    """[(snapshot folder, HAR)] of `pages`. A page with no saved copy is refused, and not named."""
    names = {folder: wide_set.snapshots_by_address(folder) for folder in {folder for _, folder in found.values()}}
    copies = []
    for page in pages:
        folder = found[page['live']][1]
        name = names[folder].get(page['live'])
        snapshot, har = (os.path.join(folder, 'snapshots', str(name)), os.path.join(folder, 'hars', f'{name}.har'))
        if not name or not os.path.isfile(har): refuse('a page of the exam has no saved copy')
        copies.append((snapshot, har))
    return copies


def take(sealed, splits, home, results):
    if os.path.exists(home): refuse(f'{home} is there already')
    found = sealed_pages(sealed, splits)
    ordered = order(page for page, _ in found.values())
    taken, kept = ordered[:TAKEN], ordered[TAKEN:]
    copies = copies_of(taken, found)
    partial = home + '.partial'
    shutil.rmtree(partial, ignore_errors=True)
    os.makedirs(os.path.join(partial, 'hars'), mode=0o700)
    os.chmod(partial, 0o700)
    for snapshot, har in copies:       # copied, never moved: the sealed folders are the only copies of the 49
        batch = os.path.basename(os.path.dirname(os.path.dirname(snapshot)))       # each batch numbers its own pages from the start
        shutil.copytree(snapshot, os.path.join(partial, 'snapshots', f'{batch}-{os.path.basename(snapshot)}'))
        shutil.copy2(har, os.path.join(partial, 'hars', f'{batch}-{os.path.basename(har)}'))
    # `address` in a sealed list is an old copy's: the exam's pages are served and named by their live ones
    exam.write_json(os.path.join(partial, 'selection-host.json'), {'rule': NAME, 'sample': [{**page, 'address': page['live'], 'url': page['live'], 'role': exam.EXAM_ROLE} for page in taken]})
    os.rename(partial, home)
    exam.write_json(os.path.join(results, 'selection.json'), {'seed': SEED, 'sealedPages': len(found), 'taken': group(taken), 'kept': group(kept)})
    print(f'{len(taken)} pages taken to {home}, {len(kept)} kept sealed')


# ---- the capture jobs

def parts(pages_file, out, first=TIMED):
    pages = exam.load(pages_file)
    cut = [sample for sample in (pages['sample'][:first], pages['sample'][first:]) if sample]
    for i, sample in enumerate(cut, 1): exam.write_json(os.path.join(out, f'part-{i}.json'), {**pages, 'sample': sample})
    print(f'{len(cut)} parts of ' + ', '.join(str(len(sample)) for sample in cut) + ' pages')


def retry(gate_file, records, real_file, out):
    """Writes the pages to capture once more, from the host's list. Two captures that differ in address or title are out and not retried (`production_exam.lost_pages`)."""
    gate, real = exam.load(gate_file), exam.load(real_file)
    lost = exam.lost_pages(records, [page['address'] for page in gate['sample']])
    again = {page['live'] for page in gate['sample'] if lost.get(page['address']) in RETRIED}
    exam.write_json(out, {**real, 'sample': [page for page in real['sample'] if page['live'] in again]})
    print(f'{len(again)} pages to capture again, {len(lost) - len(again)} out with no retry')
    return len(again)


# ---- the figures

def rows_of(home, setting, build):
    return exam.load(os.path.join(home, SCORES[setting], 'frozen', 'work', 'held-out', build, READING, 'agreement.json'))['rows']


def pages_of(rows):
    """{page: {units, agreed, all}}: the units in the figure, the agreed ones of them, and every unit of the fleet's first capture."""
    found = collections.defaultdict(lambda: {'units': 0, 'agreed': 0, 'all': 0})
    for row in rows:
        if row['kind'] not in sweep_plans.UNIT_KINDS: continue
        page = found[row['address']]
        page['all'] += 1
        if row['kind'] != sweep_plans.IN_FIGURE: continue
        page['units'] += 1
        page['agreed'] += bool(row['ok'])
    return dict(found)


def rules_of(units):
    """[{rule, units, pages}] of the missed units, the commonest first."""
    found = collections.defaultdict(list)
    for row in units: found[nvda_rules.rule_of(row) or NO_RULE].append(row['port'])
    return [{'rule': rule, 'units': len(ports), 'pages': len(set(ports))} for rule, ports in sorted(found.items(), key=lambda item: (-len(item[1]), -len(set(item[1])), item[0]))]


def missed_units(path, build, out_pages):
    """The missed units of `build` in a table of units, without those of the ports `out_pages`."""
    with open(path, encoding='utf-8') as lines:
        return [row for row in map(json.loads, lines) if row['build'] == build and row['in_figure'] and row['verdict'] != 'agree' and row['port'] not in out_pages]


def figure_of(rows, units):
    """The figures of one build and setting, from its agreement rows and the missed rows of its table of units."""
    pages = pages_of(rows)
    compared = [page for page in pages.values() if page['units']]
    totals = {key: sum(page[key] for page in pages.values()) for key in ('units', 'agreed', 'all')}
    missed = totals['units'] - totals['agreed']
    if len(units) != missed: refuse(f'the table of units holds {len(units)} misses and the score {missed}')
    interval = exam_interval.interval(pages, seed=INTERVAL_SEED)
    return {'pages': len(pages), 'pagesCompared': len(compared), 'agreed': totals['agreed'], 'units': totals['units'], 'all': totals['all'],
            'low': interval['low'], 'high': interval['high'],
            'medianPage': statistics.median(page['agreed'] / page['units'] for page in compared),
            'noMiss': sum(page['agreed'] == page['units'] for page in compared),
            'noMissAllCompared': sum(page['agreed'] == page['units'] == page['all'] for page in compared),
            'mostMissesOnOnePage': max(page['units'] - page['agreed'] for page in compared),
            'leftOut': dict(sorted(collections.Counter(row['kind'] for row in rows if row['kind'] in sweep_plans.UNIT_KINDS and row['kind'] != sweep_plans.IN_FIGURE).items())),
            'rules': rules_of(units)}


def environment(records):
    """{what: value} that every capture ran under; a value that differs between two is refused."""
    names = {'workerCode': 'workerCode', 'nvda': 'screenReaderVersion', 'edge': 'browserVersion', 'reader': 'screenReaderBackend', 'window': 'windowSize'}
    found = {what: set() for what in names}
    for path in glob.glob(os.path.join(records, '*.json')):
        record = exam.load(path)
        if record.get('status') != 200: continue
        for what, name in names.items(): found[what].add(record['capture']['environment'].get(name))
    different = [what for what, values in found.items() if len(values) != 1]
    if different: refuse('the captures differ in ' + ', '.join(different))
    return {what: values.pop() for what, values in found.items()}


def start_of(record):
    """`wide_set.started`, and the marks of a worker since A11-1046: a start made ready ahead says `prepared`, and its browser is taken, not launched or cleared."""
    found = wide_set.started(record)
    if found != wide_set.NOT_RECORDED: return found
    marks = (record.get('capture') or {}).get('diagnostics') or []
    nvda = next((mark for mark in marks if mark.get('event') == 'nvdaStart'), {})
    new_nvda = nvda.get('prepared') is True or nvda.get('reused') is False
    new_browser = any(mark.get('event') in ('preparedStartTaken', 'browserLaunched') for mark in marks)
    return wide_set.NEW if new_nvda and new_browser else wide_set.NOT_RECORDED


def fault(why):
    """The kind of a page's loss, without what it quotes."""
    return next((kept for start, kept in exam.QUOTING if why.startswith(start)), why)


def left_out_ports(home):
    """{build: (addresses, ports)} of the pages with no whole `asked` sweep, which the setting `on` does not count."""
    listed = os.path.join(home, SCORES['on'], 'frozen', 'readings', 'left-out.json')
    if not os.path.exists(listed): refuse('no reading with scrollAsNvda on was scored')
    return exam.load(listed)


def port_of(address): return int(address.split('//', 1)[1].split('/', 1)[0].rsplit(':', 1)[1])


def build_figures(home, build):
    """{setting: figures} of one build, and the number of pages the setting `on` does not count."""
    out = set(left_out_ports(home).get(build, ()))
    found, dropped = {}, 0
    for setting in SCORES:
        rows = rows_of(home, setting, build)
        gone = {row['address'] for row in rows if row['address'] in out} if setting == 'on' else set()
        dropped += len(gone)
        units_file = os.path.join(home, 'units' if setting == 'off' else os.path.join('scrolled-home', 'units'), 'units.jsonl')
        found[setting] = figure_of([row for row in rows if row['address'] not in gone], missed_units(units_file, build, {port_of(address) for address in gone}))
    return found, dropped


def coverage_of(home):
    """coverage.json of the figure as read without the option, counts alone: its groups name pages."""
    return {'readings': {build: set_aside.count(build, rows_of(home, 'off', build))[0] for build in BUILDS}, 'groups': []}


def percent(share): return f'{100 * share:.1f}%'


def tables(figures):
    """The README's tables, from figures.json alone."""
    builds = figures['builds']
    columns = [(build, setting) for build in BUILDS for setting in SCORES]
    def row(label, said): return f'| {label} | ' + ' | '.join(said(builds[build][setting]) for build, setting in columns) + ' |'
    head = '| figure | ' + ' | '.join(f"{build.split('.')[0]}, scrollAsNvda {setting}" for build, setting in columns) + ' |'
    rule = '|---' * (len(columns) + 1) + '|'
    kinds = sorted({kind for build, setting in columns for kind in builds[build][setting]['leftOut']} - {'fleet-differs'})
    lines = [head, rule,
             row('**agreement**', lambda f: f"**{percent(f['agreed'] / f['units'])}** ({f['agreed']} of {f['units']})"),
             row('95% interval over pages', lambda f: f"{percent(f['low'])} to {percent(f['high'])}"),
             row('coverage', lambda f: f"{percent(f['units'] / f['all'])} ({f['units']} of {f['all']})"),
             row('**strict agreement**', lambda f: f"**{percent(f['agreed'] / f['all'])}** ({f['agreed']} of {f['all']})"),
             row('the median page', lambda f: percent(f['medianPage'])),
             row('pages compared', lambda f: f"{f['pagesCompared']} of {f['pages']}"),
             row('pages with no miss', lambda f: str(f['noMiss'])),
             row('... and with everything compared', lambda f: str(f['noMissAllCompared'])),
             row('misses on the page with most', lambda f: str(f['mostMissesOnOnePage'])),
             row('units left out: the two NVDA captures disagreed (`fleet-differs`)', lambda f: str(f['leftOut'].get('fleet-differs', 0))),
             *(row(f'units left out: `{kind}`', lambda f, kind=kind: str(f['leftOut'].get(kind, 0))) for kind in kinds)]
    for setting in SCORES:
        by_build = {build: {r['rule']: r for r in builds[build][setting]['rules']} for build in BUILDS}
        names = sorted({rule_name for found in by_build.values() for rule_name in found},
                       key=lambda n: (-sum(found.get(n, {}).get('units', 0) for found in by_build.values()), -sum(found.get(n, {}).get('pages', 0) for found in by_build.values()), n))
        lines += ['', f'### Misses by rule, scrollAsNvda {setting}', '', '| rule | ' + ' | '.join(f"{build.split('.')[0]}: units | {build.split('.')[0]}: pages" for build in BUILDS) + ' |', '|---' * (2 * len(BUILDS) + 1) + '|']
        lines += [f'| {name} | ' + ' | '.join(f"{by_build[build].get(name, {}).get('units', 0)} | {by_build[build].get(name, {}).get('pages', 0)}" for build in BUILDS) + ' |' for name in names]
    return '\n'.join(lines) + '\n'


def report(home, results, worker, jobs):
    freeze = exam.load(os.path.join(results, 'freeze-readings.json'))
    starts = collections.Counter(start_of(exam.load(path)) for path in glob.glob(os.path.join(home, 'records', '*.json')))
    lost = collections.Counter(fault(swap['why']) for swap in exam.load(os.path.join(home, 'exam-host', 'substitutions.json')))
    found = {build: build_figures(home, build) for build in BUILDS}
    figures = {'exam': NAME, 'commit': freeze['foresayCommit'], 'scorerCommit': freeze['scorerCommit'], 'worker': worker, **environment(os.path.join(home, 'records')), 'jobs': jobs,
               'captures': {'made': sum(starts.values()), 'new': starts[wide_set.NEW]}, 'lost': dict(sorted(lost.items())),
               'leftOutOfOn': {build: dropped for build, (_, dropped) in found.items()}, 'builds': {build: by_setting for build, (by_setting, _) in found.items()}}
    exam.write_json(os.path.join(results, 'figures.json'), figures)
    exam.write_json(os.path.join(results, 'coverage.json'), coverage_of(home))
    for build in BUILDS:
        rates = exam.load(os.path.join(home, SCORES['off'], 'frozen', 'work', 'held-out', build, READING, 'rates.json'))
        exam.write_json(os.path.join(results, 'held-out', build, READING, 'rates.json'), {name: rates[name] for name in COUNTS_OF_RATES if name in rates})
    print(tables(figures))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    def command(name, *positionals):
        p = sub.add_parser(name)
        for positional in positionals: p.add_argument(positional)
        return p
    command('take', 'sealed', 'splits', 'home', 'results')
    command('parts', 'pages', 'out').add_argument('--first', type=int, default=TIMED)
    command('retry', 'gate', 'records', 'real', 'out')
    r = command('report', 'home', 'results'); r.add_argument('--worker', required=True); r.add_argument('--jobs', nargs='*', default=[])
    a = ap.parse_args(argv)
    if a.command == 'take': take(a.sealed, a.splits, a.home, a.results)
    elif a.command == 'parts': parts(a.pages, a.out, a.first)
    elif a.command == 'retry': retry(a.gate, a.records, a.real, a.out)
    else: report(a.home, a.results, a.worker, a.jobs)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
