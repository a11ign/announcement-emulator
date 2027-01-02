"""What a round of the agreement (round 2: A11-584, round 3: A11-612) commits beside its figures (results/agreement-round-<n>/rule.md): every fleet record the figures were scored against, the state of the page in
every reading, what each passive run was, and the owner's bars read off them. The name is round 2's, and the tool serves every later round as it is.

    python3 round2_records.py pack   <records dir> <round dir>          fleet-records.tar.gz, fleet-records.sha256 and fleet-job.json from the records measure.py read
    python3 round2_records.py unpack <round dir> <dir>                  checks the manifest and writes the records back under the names measure.py reads
    python3 round2_records.py hold   <records dir> <round dir> <folder> <name> ...   keeps these records under HOST_ROOT/<folder> and names them, by hash, in host-records.json
    python3 round2_records.py banner <round dir>                        banner-states.json: every fleet record and passive run of every page
    python3 round2_records.py runs   <round dir> <where>=<dir> ...      passive-runs.json from the runs under each directory (run_round2_readings.sh and the workflow lay them out)
    python3 round2_records.py causes <round dir>                        the listed readings' misses in groups, by what the run did on the page: what the write-up's fix tickets are counted from
    python3 round2_records.py bars   <round dir>                        for each build and listed reading: the figure against 90%, each class of `causes` against 2% of the units, the pages compared against 20, and the run-to-run spread

`<round dir>` is a round's folder (middleware/results/agreement-round-3): it holds held-out-pages.json and, once round.py has written them, held-out/<build>/<reading>/misses.json. The archive is the same bytes each time it is made from
the same records.

A record captured again that may not be committed (A11-961) stays on the host. `host-records.json` beside the archive names it, its SHA-256 and its folder under HOST_ROOT, and `records_in` puts the host's bytes in the
place of the archive's. Where the file is missing or is another one the run ends: the old record is never used in its place without saying so.

A record that holds an IPv4 address, a Windows user's folder or a key named like a secret is refused: the repository is public. `pack` refuses unless its caller keeps the archive on the host
(`host_only`, which the command line has no way to ask for): that caller then asks `held_back` of whatever leaves the host."""
import argparse, collections, gzip, hashlib, io, json, os, re, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_fleet       # noqa: E402
import measure             # noqa: E402
import round as scoring    # noqa: E402

ARCHIVE, MANIFEST, JOBS, BANNERS, RUNS, PAGES = 'fleet-records.tar.gz', 'fleet-records.sha256', 'fleet-job.json', 'banner-states.json', 'passive-runs.json', 'held-out-pages.json'
PENDING = '.fleet-jobs'
HOST_RECORDS = 'host-records.json'
HOST_ROOT = os.path.join('~', '.local', 'share', 'a11ign', 'fleet-records')
COMMITTED_ONLY = 'AE_COMMITTED_RECORDS_ONLY'      # set by the tests that run the loop's scripts where the host's files are not (CI): every reader then takes the archive alone
FORBIDDEN = (('an IPv4 address', re.compile(r'(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?!\d|\.\d)')),
             ("a Windows user's folder", re.compile(r'[A-Za-z]:(?:\\+|/)Users(?:\\+|/)', re.I)))
SECRET_KEY = re.compile(r'token|secret|passw|api[-_]?key|authori[sz]ation|credential', re.I)
READINGS = ('devtools-linux', 'devtools-macos', 'devtools-ubuntu-ci')
LISTED = ('devtools-linux', 'devtools-macos')      # the readings supported-versions.json lists; the third is their control
NO_SWEEP, EMPTY_SWEEP = 'no load sweep was made of the page', 'the load sweep of the page is empty'
PAST_FINISHED, PAST_UNFINISHED = 'past the end of the predicted walk, the test finished', 'past the end of the predicted walk, the test did not finish'
FIRMEST_FIRST = ('open', 'dismissed', 'none', None)      # the state of one record as several readings of it tell it: the one earliest here wins


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write_json(path, value):
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1, ensure_ascii=False); f.write('\n')


def sha256(data): return hashlib.sha256(data).hexdigest()


def pages_of(round_dir): return [p['url'] for p in load(os.path.join(round_dir, PAGES))['sample']]


def names_of(address): return [capture_fleet.file_name(address, k) for k in range(1, capture_fleet.PASSES + 1)]


# ---- the archive

def keys_of(value):
    if isinstance(value, dict):
        for k, v in value.items(): yield k; yield from keys_of(v)
    elif isinstance(value, list):
        for v in value: yield from keys_of(v)


def forbidden_in(text):
    """(what it is, the text) of each thing in `text` that may not be committed."""
    return [(what, match.group(0)) for what, pattern in FORBIDDEN if (match := pattern.search(text))]


def secret_keys(text): return sorted({k for k in keys_of(json.loads(text)) if SECRET_KEY.search(k)})


def refusals(name, text):
    """Why a record may not be committed, one line each."""
    return [f'{name}: holds {what} ({said!r})' for what, said in forbidden_in(text)] + [f'{name}: holds a key named {key!r}' for key in secret_keys(text)]


def kinds_in_record(text): return [what for what, _ in forbidden_in(text)] + (['a key named like a secret'] if secret_keys(text) else [])


def held_back(path):
    """Why a file may not leave the host, one line each, none of them quoting it: a packed record is judged as `pack` judges it, any other file on its text."""
    if not path.endswith('.tar.gz'):
        with open(path, encoding='utf-8', errors='replace') as f: return [f'holds {what}' for what, _ in forbidden_in(f.read())]
    with tarfile.open(path, 'r:gz') as t:
        texts = [(member.name, t.extractfile(member).read().decode('utf-8')) for member in t.getmembers() if member.isfile()]
    return [f'{name}: holds {what}' for name, text in texts for what in kinds_in_record(text)]


def read_records(records_dir, addresses):
    """{file name: bytes} of the records measure.py reads for these pages: each page's two, where they exist."""
    found = {}
    for name in (n for address in addresses for n in names_of(address)):
        path = os.path.join(records_dir, name)
        if not os.path.exists(path): continue
        with open(path, 'rb') as f: found[name] = f.read()
    return found


def archive_of(records):
    """A tar.gz of `records` with nothing in it that differs between two makings: the members by name, no time, no owner, no name in the gzip header."""
    tar = io.BytesIO()
    with tarfile.open(fileobj=tar, mode='w', format=tarfile.GNU_FORMAT) as t:
        for name in sorted(records):
            info = tarfile.TarInfo(name); info.size, info.mtime, info.mode, info.uid, info.gid, info.uname, info.gname = len(records[name]), 0, 0o644, 0, 0, '', ''
            t.addfile(info, io.BytesIO(records[name]))
    packed = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=packed, compresslevel=9, mtime=0) as z: z.write(tar.getvalue())
    return packed.getvalue()


def jobs_of(records_dir, packed):
    """What each job that wrote a packed record was submitted as (fleet_capture.write_pending), oldest first."""
    folder = os.path.join(records_dir, PENDING)
    pending = [load(os.path.join(folder, f)) for f in sorted(os.listdir(folder)) if f.startswith('fj-') and f.endswith('.json') and not f.endswith('.manifest.json')] if os.path.isdir(folder) else []
    wrote = [job for job in pending if any(name in packed for passes in job['names'].values() for name in passes.values())]
    return sorted(wrote, key=lambda job: (job['submittedAt'], job['job']))


def pack(records_dir, round_dir, host_only=False):
    """`host_only` is for an archive that stays on the host: nothing in it is refused."""
    records = read_records(records_dir, pages_of(round_dir))
    if not records: sys.exit(f'round2_records.py: no record of any page of {PAGES} is in {records_dir}')
    refused = [] if host_only else [line for name in sorted(records) for line in refusals(name, records[name].decode('utf-8'))]
    if refused: sys.exit('round2_records.py: nothing is packed:\n  ' + '\n  '.join(refused))
    jobs = jobs_of(records_dir, records)
    if not jobs: sys.exit(f'round2_records.py: no job in {records_dir}/{PENDING} wrote these records')
    archive = archive_of(records)
    with open(os.path.join(round_dir, ARCHIVE), 'wb') as f: f.write(archive)
    with open(os.path.join(round_dir, MANIFEST), 'w') as f: f.writelines([*(f'{sha256(records[name])}  {name}\n' for name in sorted(records)), f'{sha256(archive)}  {ARCHIVE}\n'])
    write_json(os.path.join(round_dir, JOBS), {'jobs': jobs})
    return f'{len(records)} records, {len(archive)} bytes packed'


def manifest_of(round_dir):
    """{file name: sha256}, the archive's own among them."""
    with open(os.path.join(round_dir, MANIFEST)) as f: return {name: digest for digest, name in (line.split() for line in f.read().splitlines())}


def records_in(round_dir, committed_only=False):
    """{file name: bytes} from the archive, checked against the manifest: the archive's hash, and every record's. A record `host-records.json` names is then the host's (`host_records`), unless `committed_only`,
    for a reader that runs where the host's files are not, or where the environment sets COMMITTED_ONLY."""
    manifest = manifest_of(round_dir)
    with open(os.path.join(round_dir, ARCHIVE), 'rb') as f: archive = f.read()
    if sha256(archive) != manifest.pop(ARCHIVE, None): sys.exit(f'round2_records.py: {ARCHIVE} is not the one {MANIFEST} names')
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as t:
        records = {member.name: t.extractfile(member).read() for member in t.getmembers()}
    if {name: sha256(data) for name, data in records.items()} != manifest: sys.exit(f'round2_records.py: the records in {ARCHIVE} are not the ones {MANIFEST} names')
    if committed_only: return records
    if os.environ.get(COMMITTED_ONLY):
        if os.path.exists(os.path.join(round_dir, HOST_RECORDS)): print(f'round2_records.py: {COMMITTED_ONLY} is set, so the records {HOST_RECORDS} names are read as committed, not from the host', file=sys.stderr)
        return records
    return {**records, **host_records(round_dir, records)}


# ---- the records kept on the host

def host_path(folder, name): return os.path.join(os.path.expanduser(HOST_ROOT), folder, name)


def host_records(round_dir, committed):
    """{file name: bytes} of the records `host-records.json` names, each checked against its hash there; none for a round without the file."""
    path = os.path.join(round_dir, HOST_RECORDS)
    if not os.path.exists(path): return {}
    held, found = load(path), {}
    for name, digest in held['records'].items():
        file = host_path(held['folder'], name)
        if name not in committed: sys.exit(f'round2_records.py: {HOST_RECORDS} names {name}, which {ARCHIVE} does not hold')
        if not os.path.exists(file): sys.exit(f'round2_records.py: {HOST_RECORDS} names {name} and there is no {file}')
        with open(file, 'rb') as f: found[name] = f.read()
        if sha256(found[name]) != digest: sys.exit(f'round2_records.py: {file} is not the record {HOST_RECORDS} names')
    return found


def hold(records_dir, round_dir, folder, names):
    """Copy these records to the host's folder and name them in the round's `host-records.json`, beside any it names already in the same folder."""
    path = os.path.join(round_dir, HOST_RECORDS)
    held = load(path) if os.path.exists(path) else {'folder': folder, 'records': {}}
    if held['folder'] != folder: sys.exit(f'round2_records.py: {HOST_RECORDS} names the folder {held["folder"]}, not {folder}')
    committed = records_in(round_dir, committed_only=True)
    unknown = sorted(set(names) - set(committed))
    if unknown: sys.exit(f'round2_records.py: {ARCHIVE} holds no {", ".join(unknown)}: nothing is held')
    os.makedirs(host_path(folder, ''), exist_ok=True)
    for name in names:
        with open(os.path.join(records_dir, name), 'rb') as f: data = f.read()
        with open(host_path(folder, name), 'wb') as f: f.write(data)
        held['records'][name] = sha256(data)
    write_json(path, {'folder': folder, 'records': dict(sorted(held['records'].items()))})
    return f'{len(names)} records held in {host_path(folder, "")}'


def unpack(round_dir, out):
    records = records_in(round_dir)      # checked whole before a file is written
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(round_dir, ARCHIVE), 'rb') as f: archive = f.read()
    for name, data in {**records, ARCHIVE: archive}.items():      # the archive too, so that `sha256sum -c` of the manifest passes where they land
        with open(os.path.join(out, name), 'wb') as f: f.write(data)
    if os.path.exists(os.path.join(round_dir, HOST_RECORDS)):      # the host's records are not the manifest's: the folder gets one that names what it holds
        with open(os.path.join(out, MANIFEST), 'w') as f: f.writelines([*(f'{sha256(records[name])}  {name}\n' for name in sorted(records)), f'{sha256(archive)}  {ARCHIVE}\n'])
    return f'{len(records)} records written to {out}'


# ---- the state of the page in every reading

def statuses_of(round_dir):
    """[(build, reading, {address: status})] of every figure round.py wrote."""
    found = []
    held = os.path.join(round_dir, 'held-out')
    for build in sorted(os.listdir(held), reverse=True):
        for reading in READINGS:
            path = os.path.join(held, build, reading, 'misses.json')
            if os.path.exists(path): found.append((build, reading, load(path)['status']))
    if not found: sys.exit(f'round2_records.py: round.py has written no figure under {held}')
    return found


def fleet_rows(address, figures, records):
    """One row for each fleet record of the page. Every reading of a build reads the same records, and can differ only in whether it knew the page to show a banner: the firmest state told is kept."""
    rows = []
    for k, name in enumerate(names_of(address)):
        if name not in records: continue
        told = [status[address]['bannerState']['fleet'][k] for _, _, status in figures if address in status]
        state = min((t for t in told if t), key=lambda t: FIRMEST_FIRST.index(t['state']), default={'state': None, 'how': None, 'evidence': 'no reading of the page'})
        rows.append({'address': address, 'reading': 'fleet', 'build': None, 'run': k + 1, **state, 'leftOpen': measure.left_open(json.loads(records[name]))})
    return rows


def passive_rows(address, figures):
    """One row for each passive run of the page, in each build and reading."""
    return [{'address': address, 'reading': reading, 'build': build, 'run': run, **told}
            for build, reading, status in figures if address in status
            for run, told in enumerate(status[address]['bannerState']['passive'], 1) if told]


def banner(round_dir):
    figures, records = statuses_of(round_dir), records_in(round_dir)
    rows = [row for address in pages_of(round_dir) for row in [*fleet_rows(address, figures, records), *passive_rows(address, figures)]]
    write_json(os.path.join(round_dir, BANNERS), {'rows': rows})
    return f'{len(rows)} rows'


# ---- the passive runs

def is_start_span(loss):
    """The one focus move that the corpus walk makes itself: `startAtDocumentStart` (sample-suite/tests/corpus/start.ts, A11-718) focuses a `span` of its own to put the first Tab at the document start. The browser leaves it out of its tree (`notRendered`), so the runtime
    records it as an ignored move of a bare `span`, once on every page. It is no move of the page's, and no stop of the walk."""
    return loss['cause'] == 'ignored' and loss.get('reasons') == ['notRendered'] and loss.get('elements') == ['`span`'] and loss['count'] == 1


def lost_by_page(report):
    """({address: events not told}, {cause: events}) from the corpus tests' `predicted-nvda-speech.json` of a Playwright JSON report, less the walk's own start span (`is_start_span`), where it is the page's first record by time (A11-761). A run's `total` (run.json) still counts it."""
    pages, causes = collections.Counter(), collections.Counter()
    for address, prediction in measure.passive_predictions(report).items():
        losses = sorted(prediction.get('lostEvents') or [], key=lambda loss: loss.get('atMs', 0))
        for i, loss in enumerate(losses):
            if i == 0 and is_start_span(loss): continue      # the walk makes it before anything else; a page it was not made on (a test that does not call startAtDocumentStart) keeps its records
            pages[address] += loss['count']; causes[loss['cause']] += loss['count']
    return dict(pages), dict(causes)


def sweeps_by_page(predictions, workers):
    """Which pages' lists the run could not have predicted: no load sweep was made of them (measure.py reads no other, so a dialog's does not count), or it holds nothing."""
    loaded = {address: p for address, p in predictions.items() if any(sweep['trigger'] == 'load' for sweep in p['sweeps'])}
    empty = sorted(address for address, p in loaded.items() if not any(measure.passive_channels(p)[0][channel] for channel in measure.LISTS))
    return {'skipped': sum(w.get('skippedSweeps') or 0 for w in workers), 'noSweep': sorted(set(predictions) - set(loaded)), 'emptyLoad': empty}


def run_entry(folder, where):
    times, run, report = (load(os.path.join(folder, name)) for name in ('times.json', 'run.json', 'report.json'))
    predictions = measure.passive_predictions(report)
    pages, causes_lost = lost_by_page(report)
    return {**times, 'playwright': report['config']['version'], 'where': where, 'tests': run.get('tests'), 'wallMs': run.get('wallMs'),
            'workers': [{k: w['startup'].get(k) for k in ('chromium', 'treeSource', 'agreement')} for w in run['workers']],
            'lostEvents': {'total': None if run.get('lostEvents') is None else run['lostEvents'] + run.get('unheardKeys', 0), 'byCause': causes_lost, 'pages': pages},
            'sweeps': sweeps_by_page(predictions, run['workers']), 'stops': {address: len(measure.passive_channels(p)[0]['stops']) for address, p in predictions.items()},
            'unfinished': scoring.unfinished(report)}


def runs(round_dir, sources):
    entries = {}
    for where, root in sources:
        for folder, _, files in os.walk(root):
            if 'times.json' in files: entries[f'{where}/{os.path.relpath(folder, root)}'] = run_entry(folder, where)
    if not entries: sys.exit('round2_records.py: no run (a folder with times.json) under ' + ', '.join(root for _, root in sources))
    write_json(os.path.join(round_dir, RUNS), dict(sorted(entries.items())))
    return f'{len(entries)} runs'


# ---- the misses in groups

def group_of(miss, run, walk, missed, page):
    """The group of one miss, from the miss and from what its run did on the page. A group is not a cause: each miss keeps the one cause round.py gave it. `walk` is the fleet's Tab stops on the page, `missed`
    the indexes of those its reading missed and `page` the page's status in the figure's misses.json. A stop is past the predicted walk only in the unbroken run of misses that ends at the last stop the figure
    scored, and at or past the walk's length."""
    address, channel = miss['address'], miss['channel']
    if channel in measure.LISTS and address in run['sweeps']['noSweep']: return NO_SWEEP
    if channel in measure.LISTS and address in run['sweeps']['emptyLoad']: return EMPTY_SWEEP
    if channel == 'stops' and miss['cause'] == 'no counterpart':
        scored = scored_stops(walk, page)
        place = scored.index(miss['i']) if miss['i'] in scored else miss['i']
        if place >= max(tail_start(missed, scored), run['stops'].get(address, 0)): return PAST_UNFINISHED if address in run['unfinished'] else PAST_FINISHED
    return f"{miss['cause']}, {channel}"


def listed_misses(round_dir):
    """(build, reading, miss, the first run's entry, the miss's page status in the figure) for every miss of a listed reading."""
    runs_of = {(e['reading'], e['chromium']): e for e in load(os.path.join(round_dir, RUNS)).values() if e['run'] == 1}
    held = os.path.join(round_dir, 'held-out')
    for build in sorted(os.listdir(held), reverse=True):
        for reading in LISTED:
            path = os.path.join(held, build, reading, 'misses.json')
            if os.path.exists(path):
                figure = load(path)
                for miss in figure['misses']: yield build, reading, miss, runs_of[(reading, build)], figure['status'].get(miss['address'], {})


def fleet_walks(round_dir):
    """{address: the Tab stops} of each page's first capture, the one the first run is compared with."""
    records = records_in(round_dir)
    captured = {address: measure.fleet_channels(json.loads(records.get(names_of(address)[0], b'null'))) for address in pages_of(round_dir)}
    return {address: channels['stops'] for address, channels in captured.items() if channels}


def scored_stops(walk, page):
    """The indexes in `walk` of the stops that a figure scored: the first lap inside the page where the figure's status for the page says it left stops out (`outOfFigure`, measure.py, A11-610), else every stop,
    as a figure made before that rule did. Where the page's test did not finish, the stops from `notReachedFrom` on were not scored either (A11-608)."""
    if not page.get('outOfFigure'): return list(range(len(walk)))
    reached = page.get('notReachedFrom')
    return [i for i, _ in measure.first_lap(walk)[0] if reached is None or i < reached]


def tail_start(missed, scored):
    """The place in `scored` where the unbroken run of missed stops that ends at its last begins; the number of scored stops where the last one was matched."""
    start = len(scored)
    while start and scored[start - 1] in missed: start -= 1
    return start


def fleet_differs_units(round_dir):
    """How many units the listed readings' figures leave out because the fleet's two captures disagree on them (`fleetDiffers` in their rates.json), or None for a round made before that rule, which says nothing of them."""
    held = os.path.join(round_dir, 'held-out')
    rates = [load(path) for path in (os.path.join(held, build, reading, 'rates.json') for build in os.listdir(held) for reading in LISTED) if os.path.exists(path)]
    told = [r['fleetDiffers']['units'] for r in rates if 'fleetDiffers' in r]
    return sum(told) if told else None


def causes(round_dir):
    """{misses, pageState, fleetDiffers, groups}: the listed readings' misses of the figure (`page state` ones are outside it, and only counted; so are the units of `fleet-differs`, which are no miss), in groups, the largest first."""
    rows, set_aside = collections.defaultdict(list), 0
    walks, listed = fleet_walks(round_dir), list(listed_misses(round_dir))
    missed = collections.defaultdict(set)
    for build, reading, miss, _, _ in listed:
        if miss['channel'] == 'stops': missed[build, reading, miss['address']].add(miss['i'])
    for build, reading, miss, run, page in listed:
        if miss['cause'] == 'page state': set_aside += 1; continue
        rows[group_of(miss, run, walks.get(miss['address'], []), missed.get((build, reading, miss['address']), set()), page)].append({**miss, 'reading': f'{build} {reading}'})
    groups = [{'group': group, 'count': len(found), 'pages': dict(collections.Counter(m['address'] for m in found).most_common()),
               'readings': dict(collections.Counter(m['reading'] for m in found)),
               'byReading': {reading: {'count': n, 'pages': dict(collections.Counter(m['address'] for m in found if m['reading'] == reading).most_common())} for reading, n in collections.Counter(m['reading'] for m in found).most_common()},
               'examples': [found[0], found[len(found) // 2]]}
              for group, found in sorted(rows.items(), key=lambda g: (-len(g[1]), g[0]))]
    return {'misses': sum(g['count'] for g in groups), 'pageState': set_aside, 'fleetDiffers': fleet_differs_units(round_dir), 'groups': groups}


def causes_text(found, top=15):
    apart = f"; {found['fleetDiffers']} units are `fleet-differs`, no miss, and outside them" if found['fleetDiffers'] is not None else ''
    lines = [f"{found['misses']} misses in the listed readings' figures ({found['pageState']} more are `page state` and outside them{apart})"]
    for g in found['groups'][:top]:
        lines.append(f"\n{g['count']:5d} {100 * g['count'] / found['misses']:5.1f}%  {g['group']}")
        lines.append('        by reading: ' + ', '.join(f'{r} {n}' for r, n in sorted(g['readings'].items())))
        lines.append('        pages: ' + ', '.join(f'{a} ({n})' for a, n in list(g['pages'].items())[:6]))
        lines.extend(f"        {m['channel']}: {m['expected'][:100]!r} -> {(m['predicted'] or '')[:100]!r}" for m in g['examples'])
    return '\n'.join(lines)


# ---- the owner's bars

FIGURE_BAR, CLASS_BAR, PAGES_BAR, SPREAD_BAR = 90, 2, 20, 2      # percent of units, percent of units, pages, points of a percent
SECOND = scoring.SECOND      # round.py copies the second run's figure beside the first under this name


def verdict(met): return 'met' if met else 'not met'


def second_figure(folder):
    """(agreed, units) of the second run's figure beside the first, or (0, 0) where there is none or it has no headline: the reading's spread is then not met, and the others are still told."""
    try:
        with open(os.path.join(folder, SECOND), encoding='utf-8') as f: return scoring.parse_figure(f.read())[:2]
    except (FileNotFoundError, ValueError): return (0, 0)


def reading_bar(round_dir, build, reading, found):
    """One listed reading's bars: the figure against 90%, each class of `found` (`causes`) against 2% of the reading's units in the figure, the pages compared against 20, and the spread between the figure and the second
    run's over the pages both compared (`spread` in rates.json, round.py; A11-1236). A round made before that says none, and its spread is read on the two figures whole. The comparisons are on counts, so a rate that rounds to a
    bar's number on the page and is under it is not met."""
    folder = os.path.join(round_dir, 'held-out', build, reading)
    rates = load(os.path.join(folder, 'rates.json'))
    agreed, units = rates['headline']['agreed'], rates['headline']['units']
    second = second_figure(folder)
    label = f'{build} {reading}'
    classes = sorted(({'group': g['group'], 'count': g['byReading'][label]['count'], 'pages': g['byReading'][label]['pages']} for g in found['groups'] if label in g['byReading']), key=lambda c: (-c['count'], c['group']))
    over = [c for c in classes if 100 * c['count'] > CLASS_BAR * units]
    shared = rates.get('spread')
    first, other = [(shared[run]['agreed'], shared[run]['units']) for run in ('first', 'second')] if shared else [(agreed, units), second]
    spread = abs(scoring.points(first, other)) if first[1] and other[1] else None      # None: one of the two has no units
    with_them = rates.get('headlineWithFleetDiffers')      # a round made before A11-621's rule says none
    return {'build': build, 'reading': reading, 'agreed': agreed, 'units': units, 'withFleetDiffers': with_them, 'fleetDiffers': rates.get('fleetDiffers'),
            'withPressedOpen': rates.get('headlineWithPressedOpen'), 'pressedOpen': rates.get('pressedOpen'),
            'withUnfinishedSweeps': rates.get('headlineWithUnfinishedSweeps'), 'unfinishedSweeps': rates.get('unfinishedSweeps'),
            'withFailedProbes': rates.get('headlineWithFailedProbes'), 'failedProbes': rates.get('failedProbes'),
            'pages': rates['pages'], 'second': {'agreed': second[0], 'units': second[1]},
            'figureMet': 100 * agreed >= FIGURE_BAR * units, 'pagesMet': rates['pages'] >= PAGES_BAR, 'classes': classes, 'over': over, 'classMet': not over,
            'sharedPages': shared, 'spread': spread, 'spreadMet': spread is not None and spread <= SPREAD_BAR}


def bars(round_dir):
    """The bars of every listed reading of every build the round measured, the newest build first."""
    held = os.path.join(round_dir, 'held-out')
    figures = [(build, reading) for build in sorted(os.listdir(held), reverse=True) for reading in LISTED if os.path.exists(os.path.join(held, build, reading, 'misses.json'))]
    if not figures: sys.exit(f'round2_records.py: round.py has written no figure of a listed reading ({", ".join(LISTED)}) under {held}: no bar is met')
    found = causes(round_dir)
    return [reading_bar(round_dir, build, reading, found) for build, reading in figures]


def share(count, units): return f'{100 * count / units:.1f}%' if units else 'n/a'


def pages_text(pages, top=5):
    return ', '.join(f'{address} ({n})' for address, n in list(pages.items())[:top]) + (f', and {len(pages) - top} more' if len(pages) > top else '')


def with_fleet_differs_lines(b):
    """The line giving the figure with the units the fleet's two captures disagree on counted too (A11-621), or none for a round made before that rule."""
    with_them, differs = b['withFleetDiffers'], b['fleetDiffers']
    if not with_them: return []
    return [f"  figure with the {differs['units']} units the fleet's two captures disagree on counted too: {with_them['agreed']} of {with_them['units']} = {share(with_them['agreed'], with_them['units'])}"
            " (the figure above is without them; the bar is read on it)"]


def with_pressed_open_lines(b):
    """The line giving the figure with the units a press set aside counted too (A11-620), or none for a reading with no such unit, or made before the rule."""
    with_them, aside = b['withPressedOpen'], b['pressedOpen']
    if not with_them or not aside or not aside['units']: return []
    return [f"  figure with the {aside['units']} units set aside for controls the fleet's probe pressed open counted too: {with_them['agreed']} of {with_them['units']} = {share(with_them['agreed'], with_them['units'])}"
            " (the figure above is without them; the bar is read on it)"]


def with_unfinished_sweeps_lines(b):
    """The line giving the figure with the units of the lists the fleet's sweep did not finish counted too (A11-712), or none for a reading with no such unit, or made before the rule."""
    with_them, aside = b['withUnfinishedSweeps'], b['unfinishedSweeps']
    if not with_them or not aside or not aside['units']: return []
    return [f"  figure with the {aside['units']} units of sweeps the fleet did not finish counted too: {with_them['agreed']} of {with_them['units']} = {share(with_them['agreed'], with_them['units'])}"
            " (the figure above is without them; the bar is read on it)"]


def with_failed_probes_lines(b):
    """The line giving the figure with the units of channels a probe of ours failed on counted too (A11-1122), or none for a reading with no such unit, or made before the rule."""
    with_them, aside = b['withFailedProbes'], b['failedProbes']
    if not with_them or not aside or not aside['units']: return []
    return [f"  figure with the {aside['units']} units of channels a probe of ours failed on counted too: {with_them['agreed']} of {with_them['units']} = {share(with_them['agreed'], with_them['units'])}"
            " (the figure above is without them; the bar is read on it)"]


def spread_lines(b):
    """The run-to-run spread, and a `finding:` line under one above the bar."""
    told = f"{b['spread']:.1f} points against {SPREAD_BAR}: {verdict(b['spreadMet'])}" if b['spread'] is not None else None
    shared = b['sharedPages']
    lines = shared_pages_spread_lines(shared, told) if shared else whole_figures_spread_lines(b, told)
    if told and not b['spreadMet']:
        lines.append(f"  finding: the figure moved by {b['spread']:.1f} points between the two runs of the same build{' on the same pages' if shared else ''}, more than {SPREAD_BAR}")
    return lines


def shared_pages_spread_lines(shared, told):
    """Both figures, over how many pages, and the pages left out of the spread on each side."""
    if not told: compared = ['  spread: no page was compared by both runs: not met']
    else:
        one, two = (f"{share(run['agreed'], run['units'])} ({run['agreed']} of {run['units']})" for run in (shared['first'], shared['second']))
        compared = [f"  spread: over the {shared['pages']} pages both runs compared, first run {one}, second run {two}: {told}"]
    return compared + [f"    left out of the spread, compared by the {which} run alone: {', '.join(shared[key])}" for which, key in (('first', 'onlyFirst'), ('second', 'onlySecond')) if shared[key]]


def whole_figures_spread_lines(b, told):
    """A round made before A11-1236: its two figures, whose pages `rates.json` does not name."""
    second = b['second']
    ending = f' (the two page sets were not compared): {told}' if told else ': no second run to compare it with: not met'
    return [f"  spread: first run {share(b['agreed'], b['units'])}, second run {share(second['agreed'], second['units'])} ({second['agreed']} of {second['units']}){ending}"]


def reading_lines(b):
    """The lines of one reading: the figure, the classes, the pages and the spread, each ending `met` or `not met`, and a `finding:` line under a spread above the bar."""
    largest = b['classes'][0] if b['classes'] else None
    named = f"largest class `{largest['group']}`, {largest['count']} units = {share(largest['count'], b['units'])} of the units, on {pages_text(largest['pages'])}" if largest else 'no class: no misses'
    return [f"{b['build']} {b['reading']}:",
             f"  figure: {b['agreed']} of {b['units']} units = {share(b['agreed'], b['units'])} against {FIGURE_BAR}%: {verdict(b['figureMet'])}",
             *with_fleet_differs_lines(b),
             *with_pressed_open_lines(b),
             *with_unfinished_sweeps_lines(b),
             *with_failed_probes_lines(b),
             f"  class: {len(b['over'])} classes above {CLASS_BAR}% of {b['units']} units; {named}; against {CLASS_BAR}%: {verdict(b['classMet'])}",
             *(f"    over {CLASS_BAR}%: `{c['group']}` {c['count']} units = {share(c['count'], b['units'])}, on {pages_text(c['pages'])}" for c in b['over']),
             f"  pages: {b['pages']} compared against {PAGES_BAR}: {verdict(b['pagesMet'])}",
             *spread_lines(b)]


def summary_line(found):
    """One line for the round: each bar as `met` only where every listed reading meets it, and on how many."""
    bars_met = (('figure', f'{FIGURE_BAR}% figure bar', 'readings'), ('class', f'{CLASS_BAR}% class bar', None), ('pages', f'{PAGES_BAR} pages', None), ('spread', f'spread within {SPREAD_BAR} points', None))
    return '; '.join(f"{label}: {verdict(all(x[key + 'Met'] for x in found))} (met on {sum(x[key + 'Met'] for x in found)} of {len(found)}{' ' + unit if unit else ''})" for key, label, unit in bars_met)


def bars_text(found):
    """What the write-up quotes: each reading's lines, then the round's."""
    return '\n'.join([*(line for b in found for line in reading_lines(b)), '', summary_line(found)])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('pack'); p.add_argument('records'); p.add_argument('round')
    u = sub.add_parser('unpack'); u.add_argument('round'); u.add_argument('out')
    h = sub.add_parser('hold'); h.add_argument('records'); h.add_argument('round'); h.add_argument('folder'); h.add_argument('names', nargs='+')
    b = sub.add_parser('banner'); b.add_argument('round')
    r = sub.add_parser('runs'); r.add_argument('round'); r.add_argument('sources', nargs='+', metavar='WHERE=DIR')
    c = sub.add_parser('causes'); c.add_argument('round')
    t = sub.add_parser('bars'); t.add_argument('round')
    a = ap.parse_args(argv)
    if a.command == 'pack': print(pack(a.records, a.round))
    elif a.command == 'unpack': print(unpack(a.round, a.out))
    elif a.command == 'hold': print(hold(a.records, a.round, a.folder, a.names))
    elif a.command == 'banner': print(banner(a.round))
    elif a.command == 'causes': print(causes_text(causes(a.round)))
    elif a.command == 'bars': print(bars_text(bars(a.round)))
    else: print(runs(a.round, [source.split('=', 1) for source in a.sources]))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
