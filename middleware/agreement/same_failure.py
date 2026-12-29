#!/usr/bin/env python3
"""A11-1125: whether a reading is ended because its first pages all failed with one error in the test's own code. The pages are those sample-suite/tests/corpus/finished-pages.ts has written into a folder.

    same_failure.py check <folder> <need>              prints the line that ends the reading, or nothing
    same_failure.py watch <folder> <need> <pid>...     looks once a second; on such a line it keeps it in the folder and sends SIGTERM to the PIDs

It is ended once at least <need> pages have finished and every one of them failed with the same error at the same line. One page that was read, that failed of itself (a crash, a time limit) or with another error
means that it goes on. The line that was said is kept, so that a page that ends as read after the signal does not take it back. Exit status 0 either way."""
import argparse, glob, json, os, signal, sys, time

VERDICT = 'verdict'      # not `*.json`, which are the pages


def finished(folder):
    pages = []
    for path in glob.glob(os.path.join(glob.escape(folder), '*.json')):
        with open(path, encoding='utf-8') as f: pages.append(json.load(f))
    return pages


def verdict(folder, need):
    """The line that ends the reading, or None."""
    kept = os.path.join(folder, VERDICT)
    if os.path.exists(kept):
        with open(kept, encoding='utf-8') as f: return f.read()
    pages = finished(folder)
    if len(pages) < need: return None
    ends = {(page['kind'], page.get('error'), page.get('at')) for page in pages}
    if len(ends) != 1: return None
    kind, error, at = ends.pop()
    if kind != 'own-code': return None
    return f"dev_loop.sh: the reading is ended: its first {len(pages)} pages all failed with one error in the test's own code: {error}, at {at}"


def keep(folder, line):
    path = os.path.join(folder, VERDICT)
    with open(path + '.part', 'w', encoding='utf-8') as f: f.write(line)
    os.replace(path + '.part', path)


def watch(folder, need, pids, every=1.0):
    """Runs until there is a verdict; dev_loop.sh stops it where the runs end by themselves."""
    while (line := verdict(folder, need)) is None: time.sleep(every)
    keep(folder, line)
    for pid in pids:
        try: os.kill(pid, signal.SIGTERM)
        except ProcessLookupError: pass      # it has ended by itself


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    for name in ('check', 'watch'):
        p = sub.add_parser(name); p.add_argument('folder'); p.add_argument('need', type=int)
        if name == 'watch': p.add_argument('pids', type=int, nargs='+')
    a = ap.parse_args(argv)
    if a.command == 'watch': watch(a.folder, a.need, a.pids)
    elif line := verdict(a.folder, a.need): print(line)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
