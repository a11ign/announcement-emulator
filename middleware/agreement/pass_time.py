"""A11-947: how long a pass is expected to take, said at its start, from the last one's time a page and the cores leased, so that nobody guesses it (and nobody wraps a pass in a `timeout` of a guess).

    python3 pass_time.py say <mode> <scope> --pages <n> --cores <n>                        the line: how long, and when it should end
    python3 pass_time.py record <mode> <scope> --pages <n> --cores <n> --seconds <n>       keeps what the pass that just ended took

<mode> is `reading` (dev_loop.sh) or `replay` (replay_pass.sh), <scope> `only` or `full`. `--pages` counts a page once for each build it is read or replayed in. The times are the host's, one file for every loop home:
a ticket's own home has no pass behind it. A time of the other scope of the same mode stands in where this one has none."""
import argparse, json, math, os, sys, time

TIMES = os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop-pass-times.json')
SCOPES = ('only', 'full')


def load(path):
    try:
        with open(path, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}


def record(mode, scope, pages, cores, seconds, path=None):
    path = path or os.path.expanduser(TIMES)
    if min(pages, cores, seconds) <= 0: return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    moving = f'{path}.{os.getpid()}'
    with open(moving, 'w', encoding='utf-8') as f: json.dump({**load(path), f'{mode}-{scope}': {'pages': pages, 'cores': min(cores, pages), 'seconds': seconds}}, f)
    os.replace(moving, path)


def expected(mode, scope, pages, cores, path=None):
    """(seconds, the pass it is from), or None where no pass of this mode was timed. No pass uses more cores than it has pages."""
    times = load(path or os.path.expanduser(TIMES))
    for of in (scope, *(s for s in SCOPES if s != scope)):
        last = times.get(f'{mode}-{of}')
        if last and pages > 0 and cores > 0: return last['seconds'] * last['cores'] / last['pages'] * pages / min(cores, pages), of
    return None


def line(mode, scope, pages, cores, now, path=None):
    found = expected(mode, scope, pages, cores, path)
    if not found: return f'how long this {mode} takes is not known: none has been timed on this host yet. Do not wrap it in a `timeout`'
    seconds, of = found
    end = time.strftime('%H:%M', time.gmtime(now + seconds))
    return (f'expected to take about {max(1, math.ceil(seconds / 60))} min and to end at about {end} UTC ({pages} pages on {min(cores, pages)} cores, '
            f'from the time a page of the last {of} {mode}). Do not wrap it in a `timeout`')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('verb', choices=('say', 'record')); ap.add_argument('mode', choices=('reading', 'replay')); ap.add_argument('scope', choices=SCOPES)
    ap.add_argument('--pages', type=int, required=True); ap.add_argument('--cores', type=int, required=True); ap.add_argument('--seconds', type=int)
    a = ap.parse_args(argv)
    if a.verb == 'record': record(a.mode, a.scope, a.pages, a.cores, a.seconds or 0)
    else: print(f'== {time.strftime("%H:%M:%S", time.gmtime())} {line(a.mode, a.scope, a.pages, a.cores, time.time())}', flush=True)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
