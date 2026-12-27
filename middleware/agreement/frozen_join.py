"""A11-838: the check a page passes before it joins a frozen set. It refuses a copy the fleet would lose on every capture: one that opens a JavaScript dialog, holds too much memory, leaves its own address or cannot be captured
inside the worker's limit. A page joins only when it passes both stages: 18143's dialog never opened in a local Chromium, so the local stage alone would have let it in.

    python3 frozen_join.py local   <serve.json> <out.json> [--check <check.json>]    loads each served copy, scrolls it, Tabs through it, types and reloads (frozen_join.mjs; about a minute a page). Runs in a directory with @playwright/test.
                                                                                     With `--check` (frozen_pages.py check's answer) only the pages it kept are loaded, and the ones it dropped stay dropped
    python3 frozen_join.py records <records dir> <pages.json> <out.json>             reads the page's two fleet captures, collected by `frozen_pages.sh collect`. Exits 1 where a page is refused

Both write {kept: [address], dropped: [{address, reason}]}, as frozen_pages.py check does, and print each refused page with its reason."""
import argparse, functools, os, subprocess, sys, tempfile, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frozen_pages as fp               # noqa: E402
import measure                          # noqa: E402

MEMORY_LIMIT_MB = 1500                  # the worker ends a capture whose renderer passes 2048 MB: a page this near it is lost to a small change
LOCAL_LIMIT_MB = 1200                   # the local stage reads what the corpus walk reads: its tab limit (sample-suite/tests/corpus/memory.ts, TAB_LIMIT_MB), so that no page joins which every walk would end (A11-940)
CAPTURE_LIMIT_S = 520                   # the worker's own
LAST_END_S = 500                        # a capture that ends in the last 20 s is lost to a small change in a worker release (18116 went from 443 s to 475 s in three days)
MS = 1000
# What the page did, for each fault of the worker's that is the page's own. Any other failed capture is refused as one.
PAGE_FAULTS = {
    'page-js-dialog': 'opened a dialog',
    'renderer-over-limit': 'passed the memory limit',
    'hard-timeout': f'did not finish inside the {CAPTURE_LIMIT_S} s limit',
    'wrong-page': 'left its own address',
}


# ---- the local stage

def dialog_text(dialog):
    where = f'during the {dialog["during"]}'
    if dialog['during'] == 'walk': where = f'at Tab stop {dialog["tabStop"]}, last focus {dialog["focus"] or "none"}'
    return f'opened a dialog: {dialog["kind"]} {dialog["text"]!r} after {dialog["atMs"] / MS:.1f} s, {where}'


def local_problem(reading):
    """Why the fleet would lose this copy, from what frozen_join.mjs saw of it, or None."""
    if reading is None: return 'was not loaded'
    if reading['left']: return f'left its own address, for {reading["left"][0]}'
    if reading['dialogs']: return dialog_text(reading['dialogs'][0])
    peak = reading['peakMb']
    if peak is not None and peak > LOCAL_LIMIT_MB: return f'held {peak} MB in one renderer (limit {LOCAL_LIMIT_MB} MB)'
    if reading.get('error'): return f'could not be read: {reading["error"]}'
    return 'its memory could not be read' if peak is None else None


def read_copies(pages, answered, served_at):
    """{address: what frozen_join.mjs saw} for each page given. `answered` is written as each page ends and holds what a stopped run had read, unless it is older than `served_at`, the server's file of these copies."""
    if os.path.exists(answered) and os.path.getmtime(answered) < os.path.getmtime(served_at): os.remove(answered)
    with tempfile.TemporaryDirectory() as folder:
        asked = os.path.join(folder, 'pages.json')
        fp.write_json(asked, {'pages': pages})
        os.utime(asked, (0, 0))                 # it is written anew by every run, so its age says nothing of the copies
        subprocess.run(['node', os.path.join(HERE, 'frozen_join.mjs'), asked, answered, '--memory-limit', str(LOCAL_LIMIT_MB)], check=True)
    readings = {reading['address']: reading for reading in fp.load(answered)['pages']}
    os.remove(answered)
    return readings


def local(served, checked, read):
    """The verdict on every served copy, or on those `checked` kept."""
    pages = [p for p in served['pages'] if checked is None or p['address'] in checked['kept']]
    readings = read(pages)
    found = verdicts((page['address'], local_problem(readings.get(page['address']))) for page in pages)
    return {**found, 'dropped': [*(checked['dropped'] if checked else []), *found['dropped']]}


# ---- the fleet stage

def marks_of(capture, event): return [mark for mark in capture.get('diagnostics') or [] if mark.get('event') == event]


def page_of(address):
    parts = urllib.parse.urlsplit(address)
    return parts.netloc, parts.path.rstrip('/')


def walk_problem(capture):
    """Why the Tab walk may be another page's, or None: the capture is whole, and yet the browser was elsewhere when the walk ended (18116)."""
    ends = [mark.get('collectTargetUrl') for mark in marks_of(capture, 'focusEventLog')]
    if not all(ends) or not ends: return 'does not say where its Tab walk ended'
    left = next((url for url in ends if page_of(url) != page_of(capture['url'])), None)
    return f'left its own address in the Tab walk, for {left}' if left else None


def capture_problem(record):
    """Why a fleet capture shows that the page should not join, or None."""
    capture = record.get('capture') or {}
    if capture.get('error'):
        opened = marks_of(capture, 'jsDialog')
        when = f' (after {opened[0]["atMs"] / MS:.1f} s)' if opened else ''
        return f'{PAGE_FAULTS.get(capture.get("fault"), "was not captured")}: {capture["error"]}{when}'
    if measure.fleet_channels(record) is None: return f'was not captured: the worker answered {record.get("status")} with no reading'
    if marks_of(capture, 'jsDialogWatchFailed'): return 'was not watched for dialogs: the worker could not attach'
    strayed = walk_problem(capture)
    if strayed: return strayed
    sizes = [mark['largestMb'] for mark in marks_of(capture, 'rendererMemory')]
    if not sizes: return 'holds no reading of its memory'
    if max(sizes) > MEMORY_LIMIT_MB: return f'held {max(sizes)} MB in one process (limit {MEMORY_LIMIT_MB} MB)'
    ended = max(mark['atMs'] for mark in capture['diagnostics']) / MS
    return f'ended at {ended:.0f} s, past {LAST_END_S} s of the {CAPTURE_LIMIT_S} s limit' if ended > LAST_END_S else None


def fleet_problem(records):
    """Why a page's captures, one for each pass and None where there is none, keep it out, or None."""
    problems = [(k, capture_problem(record)) for k, record in enumerate(records, 1) if record is not None]
    refused = [f'capture {k} {problem}' for k, problem in problems if problem]
    if len(problems) < len(records): refused.append(f'not captured: {len(problems)} of {len(records)} captures are here')
    return '; '.join(refused) or None


def fleet(records_dir, pages):
    """The verdict on every page of a pages file, from the records collected for it."""
    paths = {page['address']: [os.path.join(records_dir, name) for name in fp.records.names_of(page['address'])] for page in pages['sample']}
    return verdicts((address, fleet_problem([fp.load(path) if os.path.exists(path) else None for path in found])) for address, found in paths.items())


# ---- both

def verdicts(problems):
    """{kept: [address], dropped: [{address, reason}]} from (address, why not or None)."""
    kept, dropped = [], []
    for address, reason in problems:
        if reason: dropped.append({'address': address, 'reason': reason})
        else: kept.append(address)
    return {'kept': kept, 'dropped': dropped}


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    a = sub.add_parser('local'); a.add_argument('served'); a.add_argument('out'); a.add_argument('--check')
    a = sub.add_parser('records'); a.add_argument('records'); a.add_argument('pages'); a.add_argument('out')
    return ap


def main(argv):
    a = parser().parse_args(argv)
    if a.command == 'local':
        read = functools.partial(read_copies, answered=f'{a.out}.readings', served_at=a.served)
        found = local(fp.load(a.served), fp.load(a.check) if a.check else None, read)
    else: found = fleet(a.records, fp.load(a.pages))
    fp.write_json(a.out, found)
    for page in found['dropped']: print(f'refused {page["address"]}: {page["reason"]}')
    print(f'{len(found["kept"])} pages may join, {len(found["dropped"])} refused')
    return 1 if a.command == 'records' and found['dropped'] else 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
