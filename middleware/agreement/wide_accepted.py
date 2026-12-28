"""A11-1052: which of a batch's learning pages count as read (its plan: both captures done, by one worker code, with one address and title), and the hashes of their records. Nothing here prints an address.

    python3 wide_accepted.py <out fleet-records.sha256> <batch home>...

The hash file is a manifest of the shape round2_records.py reads, `<SHA-256>  <name>`, in the order of the hashes and with numbers for names: a record's own name carries its page's port and part of its path,
and neither may be committed for a learning page.

In each home it writes accepted.json (frozen-pages-real.json cut to the pages read, which holds addresses and stays on the host), share-records/, links to their records under the names fleet_share.py looks for, and, where the home
holds its gate (frozen-gate.json), frozen-pages.json: the gate cut to the same pages, which is what `production_exam.sh score` takes. The gate lists sealed pages too, and none of them is in it.
The records are read from <home>/records, where a later job's record of a page has replaced an earlier one.
"""
import collections, glob, hashlib, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_fleet       # noqa: E402
import measure       # noqa: E402

PASSES = capture_fleet.PASSES


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def records_of(home, page):
    """The files of the page's records, pass 1 first. A collected record is named by the port its page was served on."""
    port = re.search(r':(\d+)/', page['url']).group(1)
    return sorted(glob.glob(os.path.join(home, 'records', f'capture-host-{port}-*.f[0-9].json')), key=lambda path: path.rsplit('.', 2)[1])


def identity(record):
    """What two captures of one page must share."""
    capture = record['capture']
    ready = measure.last_mark(capture, 'documentReady') or {}
    return capture['environment']['workerCode'], capture['url'], measure.page_title(ready.get('title'))


def refusal(records):
    """Why a page with these records does not count as read, or None."""
    if len(records) != PASSES or any(r['status'] != 200 for r in records): return 'not both captures done'
    if len({identity(r) for r in records}) != 1: return 'the captures differ in worker code, address or title'
    return None


def write_scored(home, read):
    """frozen-pages.json: the gate's entries of the pages read, by their live address."""
    gate = os.path.join(home, 'frozen-gate.json')
    if not os.path.exists(gate): return
    frozen, live = load(gate), {page['live'] for page in read}
    with open(os.path.join(home, 'frozen-pages.json'), 'w', encoding='utf-8') as f: json.dump({**frozen, 'sample': [p for p in frozen['sample'] if p['live'] in live]}, f, indent=1)


def accept(home):
    """Writes the home's accepted.json and share-records/. Returns (the record files of the pages read, Counter of why the others are not)."""
    listed = load(os.path.join(home, 'frozen-pages-real.json'))
    share = os.path.join(home, 'share-records')
    shutil.rmtree(share, ignore_errors=True)       # links only: a page read on an earlier run and refused now must not stay
    os.makedirs(share)
    read, files, refused = [], [], collections.Counter()
    for page in listed['sample']:
        found = records_of(home, page)
        why = refusal([load(path) for path in found])
        if why:
            refused[why] += 1
            continue
        read.append(page)
        files.extend(found)
        for k, path in enumerate(found, 1):
            link = os.path.join(share, capture_fleet.file_name(page['url'], k))
            os.symlink(os.path.abspath(path), link)
    with open(os.path.join(home, 'accepted.json'), 'w', encoding='utf-8') as f: json.dump({**listed, 'sample': read}, f, indent=1)
    write_scored(home, read)
    return files, refused


def hash_of(path):
    with open(path, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    out, homes = argv[0], argv[1:]
    files = []
    for home in homes:
        records, refused = accept(home)
        files.extend(records)
        print(f"{os.path.basename(os.path.normpath(home))}: {len(records) // PASSES} read, {sum(refused.values())} not read {dict(refused)}")
    with open(out, 'w', encoding='utf-8') as f: f.write(''.join(f'{digest}  record-{n:04d}\n' for n, digest in enumerate(sorted(map(hash_of, files)), 1)))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
