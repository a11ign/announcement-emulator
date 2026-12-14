"""What round 2 of the agreement commits beside its figures (A11-584, results/agreement-round-2/rule.md): every fleet record the figures were scored against, the state of the page in every reading, and what each
passive run was.

    python3 round2_records.py pack   <records dir> <round dir>          fleet-records.tar.gz, fleet-records.sha256 and fleet-job.json from the records measure.py read
    python3 round2_records.py unpack <round dir> <dir>                  checks the manifest and writes the records back under the names measure.py reads
    python3 round2_records.py banner <round dir>                        banner-states.json: every fleet record and passive run of every page
    python3 round2_records.py runs   <round dir> <where>=<dir> ...      passive-runs.json from the runs under each directory (run_round2_readings.sh and the workflow lay them out)

`<round dir>` is middleware/results/agreement-round-2: it holds held-out-pages.json and, once round.py has written them, held-out/<build>/<reading>/misses.json. The archive is the same bytes each time it is made from
the same records. A record that holds an IPv4 address, a Windows user's folder or a key named like a secret is refused: the repository is public."""
import argparse, collections, gzip, hashlib, io, json, os, re, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_fleet       # noqa: E402
import measure             # noqa: E402

ARCHIVE, MANIFEST, JOBS, BANNERS, RUNS, PAGES = 'fleet-records.tar.gz', 'fleet-records.sha256', 'fleet-job.json', 'banner-states.json', 'passive-runs.json', 'held-out-pages.json'
PENDING = '.fleet-jobs'
FORBIDDEN = (('an IPv4 address', re.compile(r'(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?!\d|\.\d)')),
             ("a Windows user's folder", re.compile(r'[A-Za-z]:(?:\\+|/)Users(?:\\+|/)', re.I)))
SECRET_KEY = re.compile(r'token|secret|passw|api[-_]?key|authori[sz]ation|credential', re.I)
READINGS = ('devtools-linux', 'devtools-macos', 'devtools-ubuntu-ci')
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


def refusals(name, text):
    """Why a record may not be committed, one line each."""
    found = [f'{name}: holds {what} ({pattern.search(text).group(0)!r})' for what, pattern in FORBIDDEN if pattern.search(text)]
    return found + [f'{name}: holds a key named {key!r}' for key in sorted({k for k in keys_of(json.loads(text)) if SECRET_KEY.search(k)})]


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


def pack(records_dir, round_dir):
    records = read_records(records_dir, pages_of(round_dir))
    if not records: sys.exit(f'round2_records.py: no record of any page of {PAGES} is in {records_dir}')
    refused = [line for name in sorted(records) for line in refusals(name, records[name].decode('utf-8'))]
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


def records_in(round_dir):
    """{file name: bytes} from the archive, checked against the manifest: the archive's hash, and every record's."""
    manifest = manifest_of(round_dir)
    with open(os.path.join(round_dir, ARCHIVE), 'rb') as f: archive = f.read()
    if sha256(archive) != manifest.pop(ARCHIVE, None): sys.exit(f'round2_records.py: {ARCHIVE} is not the one {MANIFEST} names')
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as t:
        records = {member.name: t.extractfile(member).read() for member in t.getmembers()}
    if {name: sha256(data) for name, data in records.items()} != manifest: sys.exit(f'round2_records.py: the records in {ARCHIVE} are not the ones {MANIFEST} names')
    return records


def unpack(round_dir, out):
    records = records_in(round_dir)      # checked whole before a file is written
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(round_dir, ARCHIVE), 'rb') as f: archive = f.read()
    for name, data in {**records, ARCHIVE: archive}.items():      # the archive too, so that `sha256sum -c` of the manifest passes where they land
        with open(os.path.join(out, name), 'wb') as f: f.write(data)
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

def lost_by_page(report):
    """({address: events not told}, {cause: events}) from the corpus tests' `predicted-nvda-speech.json` of a Playwright JSON report."""
    pages, causes = collections.Counter(), collections.Counter()
    for address, prediction in measure.passive_predictions(report).items():
        for loss in prediction.get('lostEvents') or []:
            pages[address] += loss['count']; causes[loss['cause']] += loss['count']
    return dict(pages), dict(causes)


def run_entry(folder, where):
    times, run, report = (load(os.path.join(folder, name)) for name in ('times.json', 'run.json', 'report.json'))
    pages, causes = lost_by_page(report)
    return {**times, 'playwright': report['config']['version'], 'where': where, 'tests': run.get('tests'), 'wallMs': run.get('wallMs'),
            'workers': [{k: w['startup'].get(k) for k in ('chromium', 'treeSource', 'agreement')} for w in run['workers']],
            'lostEvents': {'total': run.get('lostEvents'), 'byCause': causes, 'pages': pages}}


def runs(round_dir, sources):
    entries = {}
    for where, root in sources:
        for folder, _, files in os.walk(root):
            if 'times.json' in files: entries[f'{where}/{os.path.relpath(folder, root)}'] = run_entry(folder, where)
    if not entries: sys.exit('round2_records.py: no run (a folder with times.json) under ' + ', '.join(root for _, root in sources))
    write_json(os.path.join(round_dir, RUNS), dict(sorted(entries.items())))
    return f'{len(entries)} runs'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('pack'); p.add_argument('records'); p.add_argument('round')
    u = sub.add_parser('unpack'); u.add_argument('round'); u.add_argument('out')
    b = sub.add_parser('banner'); b.add_argument('round')
    r = sub.add_parser('runs'); r.add_argument('round'); r.add_argument('sources', nargs='+', metavar='WHERE=DIR')
    a = ap.parse_args(argv)
    if a.command == 'pack': print(pack(a.records, a.round))
    elif a.command == 'unpack': print(unpack(a.round, a.out))
    elif a.command == 'banner': print(banner(a.round))
    else: print(runs(a.round, [source.split('=', 1) for source in a.sources]))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
