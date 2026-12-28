"""A11-947: how long a pass is expected to take, said at its start, from the last one's time a page and how much runs side by side (a reading's copies, a replay's cores), so that nobody guesses it (and nobody wraps a pass in a `timeout` of a guess).

    python3 pass_time.py say <mode> <scope> --pages <n> (--copies <n> | --cores <n>)                   the line: how long, and when it should end
    python3 pass_time.py record <mode> <scope> --pages <n> (--copies <n> | --cores <n>) --seconds <n>  keeps what the pass that just ended took

<mode> is `reading` (dev_loop.sh) or `replay` (replay_pass.sh), <scope> `only` or `full`. `--pages` counts a page once for each build it is read or replayed in.
A `reading` gives `--copies` and a `replay` `--cores` (A11-1090: a copy of a reading uses more than a core). The file's key is `cores` for both: every checkout on the host reads it. The times are the host's, one file for every loop home:
a ticket's own home has no pass behind it. A time of the other scope of the same mode stands in where this one has none. A file that is there and cannot be read is said, by `say` and by `record` (status 1), and is left as
it is: it is never taken for no pass timed, nor written over. The pass itself goes on."""
import argparse, json, math, os, sys, time

TIMES = os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop-pass-times.json')
SCOPES = ('only', 'full')
WIDTH = {'reading': 'copies', 'replay': 'cores'}      # what each mode has side by side


class Unreadable(Exception):
    """The file of pass times is there and is not one that can be read."""


def is_timed(entry):
    return isinstance(entry, dict) and all(isinstance(entry.get(name), (int, float)) and entry[name] > 0 for name in ('pages', 'cores', 'seconds'))


def load(path):
    """The pass times; none where there is no file yet."""
    try:
        with open(path, encoding='utf-8') as f: times = json.load(f)
    except FileNotFoundError: return {}
    except (OSError, ValueError) as e: raise Unreadable(f'{path} cannot be read ({e})') from e
    if not (isinstance(times, dict) and all(map(is_timed, times.values()))): raise Unreadable(f'{path} cannot be read (it does not hold pass times)')
    return times


def record(mode, scope, pages, cores, seconds, path=None):
    path = path or os.path.expanduser(TIMES)
    if min(pages, cores, seconds) <= 0: return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    times = {**load(path), f'{mode}-{scope}': {'pages': pages, 'cores': min(cores, pages), 'seconds': seconds}}      # read first: a file that cannot be read leaves no half file beside it
    moving = f'{path}.{os.getpid()}'
    with open(moving, 'w', encoding='utf-8') as f: json.dump(times, f)
    os.replace(moving, path)


def expected(mode, scope, pages, cores, path=None):
    """(seconds, the pass it is from), or None where no pass of this mode was timed. No pass uses more copies or cores than it has pages."""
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
    return (f'expected to take about {max(1, math.ceil(seconds / 60))} min and to end at about {end} UTC ({pages} pages on {min(cores, pages)} {WIDTH[mode]}, '
            f'from the time a page of the last {of} {mode}). Do not wrap it in a `timeout`')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('verb', choices=('say', 'record')); ap.add_argument('mode', choices=('reading', 'replay')); ap.add_argument('scope', choices=SCOPES)
    ap.add_argument('--pages', type=int, required=True); ap.add_argument('--copies', type=int); ap.add_argument('--cores', type=int); ap.add_argument('--seconds', type=int)
    a = ap.parse_args(argv)
    width = getattr(a, WIDTH[a.mode])
    if width is None: ap.error(f'a {a.mode} is given --{WIDTH[a.mode]}')
    stamp = f'== {time.strftime("%H:%M:%S", time.gmtime())}'
    try:
        if a.verb == 'record': record(a.mode, a.scope, a.pages, width, a.seconds or 0)
        else: print(f'{stamp} {line(a.mode, a.scope, a.pages, width, time.time())}', flush=True)
    except Unreadable as why:
        if a.verb == 'record': print(f"pass_time.py: this pass's time is not kept: {why}: repair or remove it", file=sys.stderr, flush=True)
        else: print(f'{stamp} how long this {a.mode} takes is not known: {why}: repair or remove it. Do not wrap it in a `timeout`', flush=True)
        return 1
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
