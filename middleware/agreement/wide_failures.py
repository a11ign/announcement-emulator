"""A11-1052 (the ticket's decision, 2026-12-27): each batch's failed captures by fault, not by page. Nothing here prints an address.

    python3 wide_failures.py <batch>=<batch home> ... [mixed=<job folder> ...]

A markdown table from every fetched job under <batch home>/jobs: captures, pages, pages with both passes of one job failed, reader, worker release. A `mixed` job holds pages of several batches: each of its captures
counts for the batch whose frozen-pages-real.json lists the page.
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


def listed_pages(home):
    return {page['url'] for page in load(os.path.join(home, 'frozen-pages-real.json'))['sample']}


def failures(job_dirs, mixed_dirs=(), pages_of_batch=frozenset()):
    """{(fault, reader, worker release): (failed captures, pages, pages both of whose passes failed in one job)}."""
    captures, pages, passes = collections.Counter(), collections.defaultdict(set), collections.defaultdict(set)
    for job_dir in [*job_dirs, *mixed_dirs]:
        manifest, found = captures_of(job_dir)
        reader, release = reader_of(record for _, record in found), manifest['pins']['pins']['worker']
        for capture, record in found:
            if capture['status'] != 'failed' or (job_dir in mixed_dirs and capture['page'] not in pages_of_batch): continue
            key = ((record.get('capture') or {}).get('fault') or NOT_NAMED, reader, release)
            captures[key] += 1
            pages[key].add(capture['page'])
            passes[key, job_dir, capture['page']].add(capture['pass'])
    both = collections.defaultdict(set)
    for (key, _, page), failed in passes.items():
        if len(failed) > 1: both[key].add(page)
    return {key: (n, len(pages[key]), len(both[key])) for key, n in captures.items()}


def table(batches, mixed_dirs=()):
    """`batches` is {name: batch home}."""
    rows = ['| batch | fault | captures | pages | pages with both passes failed | reader | worker |', '|---|---|---|---|---|---|---|']
    for name, home in batches.items():
        pages = listed_pages(home) if mixed_dirs else frozenset()
        for (fault, reader, release), counted in sorted(failures(jobs_of(home), mixed_dirs, pages).items()):
            rows.append(f"| {name} | `{fault}` | {' | '.join(map(str, counted))} | {reader} | {release} |")
    return '\n'.join(rows)


def jobs_of(home):
    return sorted(glob.glob(os.path.join(home, 'jobs', '*')))


def main(argv):
    if not argv or not all('=' in a for a in argv):
        print(__doc__, file=sys.stderr)
        return 2
    named = [a.split('=', 1) for a in argv]
    batches = {name: home for name, home in named if name != 'mixed'}
    empty = [name for name, home in batches.items() if not jobs_of(home)]
    if empty:
        print(f"wide_failures.py: no fetched job for batch {', '.join(empty)}", file=sys.stderr)
        return 1
    print(table(batches, [folder for name, folder in named if name == 'mixed']))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
