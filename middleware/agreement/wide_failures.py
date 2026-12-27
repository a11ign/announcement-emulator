"""A11-1052 (the ticket's decision, 2026-12-27): each batch's failed captures by fault, not by page. Nothing here prints an address.

    python3 wide_failures.py <batch>=<batch home> ...      a markdown table from every fetched job under <batch home>/jobs: captures, pages, pages with both passes of one job failed, reader, worker release
"""
import collections, glob, json, os, sys

NOT_NAMED = 'not named'


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def captures_of(job_dir):
    """(manifest, [(capture, its record)]) of a fetched job."""
    manifest = load(os.path.join(job_dir, 'manifest.json'))
    return manifest, [(c, load(os.path.join(job_dir, c['file'])) if c.get('file') else {}) for c in manifest['captures']]


def reader_of(records):
    """The screen reader and version the job's records name. A failed capture's record names none, so it is read from the job's other captures."""
    named = set()
    for record in records:
        environment = (record.get('capture') or {}).get('environment') or {}
        if environment.get('screenReaderBackend'): named.add(f"{environment['screenReaderBackend']}, {environment.get('screenReader')} {environment.get('screenReaderVersion')}")
    return '; '.join(sorted(named)) or NOT_NAMED


def failures(job_dirs):
    """{(fault, reader, worker release): (failed captures, pages, pages both of whose passes failed in one job)}."""
    captures, pages, passes = collections.Counter(), collections.defaultdict(set), collections.defaultdict(set)
    for job_dir in job_dirs:
        manifest, found = captures_of(job_dir)
        reader, release = reader_of(record for _, record in found), manifest['pins']['pins']['worker']
        for capture, record in found:
            if capture['status'] != 'failed': continue
            key = ((record.get('capture') or {}).get('fault') or NOT_NAMED, reader, release)
            captures[key] += 1
            pages[key].add(capture['page'])
            passes[key, job_dir, capture['page']].add(capture['pass'])
    both = collections.defaultdict(set)
    for (key, _, page), failed in passes.items():
        if len(failed) > 1: both[key].add(page)
    return {key: (n, len(pages[key]), len(both[key])) for key, n in captures.items()}


def table(batches):
    """`batches` is {name: [job folders]}."""
    rows = ['| batch | fault | captures | pages | pages with both passes failed | reader | worker |', '|---|---|---|---|---|---|---|']
    for name, job_dirs in batches.items():
        for (fault, reader, release), counted in sorted(failures(job_dirs).items()):
            rows.append(f"| {name} | `{fault}` | {' | '.join(map(str, counted))} | {reader} | {release} |")
    return '\n'.join(rows)


def main(argv):
    if not argv or not all('=' in a for a in argv):
        print(__doc__, file=sys.stderr)
        return 2
    batches = {name: sorted(glob.glob(os.path.join(home, 'jobs', '*'))) for name, home in (a.split('=', 1) for a in argv)}
    empty = [name for name, job_dirs in batches.items() if not job_dirs]
    if empty:
        print(f"wide_failures.py: no fetched job for batch {', '.join(empty)}", file=sys.stderr)
        return 1
    print(table(batches))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
