"""Page readings whose walk Tabbed into a frame and heard nothing from it (A11-957): a page that is otherwise heard, so `silent_readings.py` does not list it and its test passes.

    python3 frame_silence.py --page <port> <readings dir> [<readings dir> ...]

A readings dir holds recorded passes (`<pass>/<build>/batches/pages-<n>/{report.json,recording-*.jsonl.gz}`, `<pass>/recordings.json`). For each reading of the page, the walk's stops on an `IFRAME` (`test-walk.json`) are set against the
`keydown` and `focusin` records told from a frame: those whose `url` is not the page's `pageUrl` and that name no `doc`, which the script gives for the top window alone.
All of a page's frames are counted together, as are both runs of a test that was run again: `keydown` and `focusin` beside `frameStops` show a frame that was only partly heard. A reading is silent where the walk has such stops and no frame told either kind, and heard where a frame told one. Where the test failed before its walk was kept, a heard frame is still heard, and a silent one is `unknown`.
A pass copied to another dev-loop home is counted once. The page script that was run is named by the hash of
`runtime/page_script.py` (`runtime/cdp.py` before A11-1001) in `recordings.json`, never by commit: a pass of a tree with changes holds the commit it started from. A pass without that file (unfinished) is given the hash of a pass with the same capture fingerprint.
`renews` says whether the committed file of that hash holds the frame renewal of A11-902 (`-` where no commit holds that file). Only counts, ports, builds and pass names are printed, never what a page says (ADR 0047)."""
import collections, functools, glob, gzip, hashlib, json, os, subprocess, sys

from silent_readings import attachment, page_of, results

RENEWAL = b'__aeRenew'
TOLD = ('keydown', 'focusin')
SCRIPTS = ('runtime/page_script.py', 'runtime/cdp.py')      # where the page script is, and where it was until A11-1001: the first that a pass holds is its script
NOT_READINGS = {'mirror', 'cache', 'bundle', 'node_modules'}      # folders of a dev-loop home that hold no reading
SHORT = 12


def batches_under(folder):
    """The batch folders under `folder` that hold a report and a recording."""
    for here, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in NOT_READINGS)
        if 'report.json' in names and any(n.startswith('recording-') and n.endswith('.jsonl.gz') for n in names): yield here


def walk_of(batch, port):
    """(whether the batch's report holds the page, the walk's stops in a frame or None where the report holds no walk)."""
    with open(os.path.join(batch, 'report.json'), encoding='utf-8') as f: text = f.read()
    if f':{port}/' not in text: return False, None
    found, read = [], False
    for suite in json.loads(text).get('suites', []):
        for title, _, result in results(suite):
            if page_of(title) != port: continue
            read, walk = True, attachment(result, 'test-walk.json')
            if walk is not None: found.append(sum(str(stop).startswith('IFRAME') for stop in walk.get('stops', [])))
    return read, max(found) if found else None      # a test that was run again is one reading: the recording holds both runs


def told_by_frames(batch, port):
    """({kind: records of the page told from a frame}, the capture fingerprint of the batch's recordings)."""
    told, capture = collections.Counter(), None
    for path in sorted(glob.glob(os.path.join(batch, 'recording-*.jsonl.gz'))):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            for line in f:
                head = line[:20]
                if '"meta"' in head: capture = json.loads(line).get('capture'); continue
                if '"page"' not in head or f':{port}/' not in line: continue
                body = json.loads(line).get('body', {})
                url, page = body.get('url'), body.get('pageUrl')
                if body.get('e') in TOLD and 'doc' not in body and url and page and page_of(page) == port and url.split('#')[0] != page.split('#')[0]: told[body['e']] += 1
    return told, capture


def pass_of(batch):
    """(pass folder, build) of `<pass>/<build>/batches/pages-<n>`."""
    build = os.path.dirname(os.path.dirname(batch))
    return os.path.dirname(build), os.path.basename(build)


def index_of(folder):
    """(capture fingerprint, hash of the page script) of a pass's recordings.json, or None where it has none."""
    path = os.path.join(folder, 'recordings.json')
    if not os.path.exists(path): return None
    with open(path, encoding='utf-8') as f: index = json.load(f)
    files = index.get('captureFiles', {})
    return index.get('capture'), next((files[script] for script in SCRIPTS if script in files), None)


@functools.lru_cache(maxsize=None)
def committed_scripts(repo=os.path.dirname(os.path.abspath(__file__))):
    """{hash of a committed page script (`SCRIPTS`): whether it holds the renewal}, over every commit this clone has."""
    def git(*args): return subprocess.run(['git', '-C', repo, *args], capture_output=True).stdout
    found = {}
    for script in SCRIPTS:
        for commit in git('log', '--all', '--format=%H', '--', os.path.join('..', script)).decode().split():
            data = git('show', f'{commit}:middleware/{script}')
            found[hashlib.sha256(data).hexdigest()] = RENEWAL in data
    return found


def readings(folders, port):
    """One row for each reading of the page under the folders, and the capture fingerprints and script hashes of every pass with an index."""
    rows, scripts, seen = [], {}, set()
    for folder in folders:
        folder = os.path.abspath(folder)
        for batch in batches_under(folder):
            kept, build = pass_of(batch)
            index = index_of(kept)
            if index: scripts[index[0]] = index[1]
            held, frame_stops = walk_of(batch, port)
            if not held: continue
            copy = (build, tuple(sorted((os.path.basename(p), os.path.getsize(p)) for p in glob.glob(os.path.join(batch, 'recording-*.jsonl.gz')))))
            if copy in seen: continue      # a pass that was copied to another dev-loop home is the same reading
            seen.add(copy)
            told, capture = told_by_frames(batch, port)
            rows.append({'pass': os.path.relpath(kept, os.path.dirname(os.path.dirname(folder))), 'build': build, 'page': port, 'frameStops': frame_stops, **{kind: told[kind] for kind in TOLD}, 'script': index[1] if index else None, 'capture': capture})
    for r in rows:
        capture = r.pop('capture')
        r['script'] = r['script'] or scripts.get(capture)
    return rows


def verdict(r):
    """`heard` or `silent` for a reading that Tabbed into a frame or heard one, `unknown` where there is no walk and nothing was heard, `-` where the walk has no stop in a frame."""
    if any(r[kind] for kind in TOLD): return 'heard'
    if r['frameStops'] is None: return 'unknown'
    return 'silent' if r['frameStops'] else '-'


COLUMNS = ('pass', 'build', 'page', 'frameStops', 'keydown', 'focusin', 'script', 'renews', 'frame')


def main(argv, out=sys.stdout, scripts=committed_scripts):
    if len(argv) < 3 or argv[0] != '--page': sys.exit(__doc__)
    port = int(argv[1])
    rows, known = readings(argv[2:], port), scripts()
    totals = collections.defaultdict(collections.Counter)
    print('\t'.join(COLUMNS), file=out)
    for r in rows:
        renews = {True: 'yes', False: 'no'}.get(known.get(r['script']), '-')
        r.update(script=(r['script'] or '-')[:SHORT], renews=renews, frame=verdict(r), frameStops='-' if r['frameStops'] is None else r['frameStops'])
        totals[renews][r['frame']] += 1
        print('\t'.join(str(r[c]) for c in COLUMNS), file=out)
    for renews, label in (('no', 'before the renewal'), ('yes', 'with the renewal'), ('-', 'of an uncommitted script')):
        t = totals[renews]
        if t['silent'] or t['heard'] or t['unknown']: print(f'# {label}: {t["silent"] + t["heard"]} readings of a frame, {t["silent"]} silent, {t["heard"]} heard; {t["unknown"]} with no walk and nothing heard', file=out)
    return rows


if __name__ == '__main__': main(sys.argv[1:])
