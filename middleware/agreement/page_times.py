"""A11-1150: each page's last time, and what a reading works out of it: the order its copies take the pages in, how long it should take, the copy-minutes that were idle and the three slowest pages.

    python3 page_times.py say <scope> --pages <pages file> --copies <n> [--keep <file>] <build>...   how long the reading should take; status 1 where no page of it has a time
    python3 page_times.py slowest <report.json> <build>                                             the three slowest pages of a reading, with where their time goes
    python3 page_times.py kept <queue.json> <build> [--no-times]                                     a build's reading is kept: its pages' times, and the idle figure to the monitoring
    python3 page_times.py rest <scope> --seconds <n> <queue.json>...                                 what the pass took besides reading its queues
    python3 page_times.py note <pass.json> [--expected <seconds>] [--idle <build>=<minutes> ...]     what was expected and idle, beside `wallSeconds`
    python3 page_times.py seed <readings dir> [--pass-json <pass.json>]                              the times of a kept reading, from the test durations in its report.json files

The times are the host's, one file for every loop home: {"builds": {build: {address: seconds}}, "rest": {scope: seconds}}. A page is named as the committed lists name it, with `capture-host`, never by this host's address.
A file that is there and cannot be read is said and left as it is: every page then counts as unknown, and the reading goes on. No page text and no speech is read into it (ADR 0047)."""
import argparse, fcntl, heapq, json, math, os, statistics, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from own_page import load as load_json, prediction_in, specs      # noqa: E402
try: from monitor import events      # A11-1062: what a pass reports, where it does
except ImportError: events = None

TIMES = os.path.join('~', '.local', 'share', 'a11ign', 'dev-loop-page-times.json')
SLOWEST = 3
TITLE = 'keyboard walk of '


class Unreadable(Exception):
    """The file of page times is there and is not one that can be read."""


def times_path(): return os.path.expanduser(TIMES)


def is_seconds(value): return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def load(path=None):
    """The times; empty where there is no file yet."""
    path = path or times_path()
    try:
        with open(path, encoding='utf-8') as f: times = json.load(f)
    except FileNotFoundError: return {'builds': {}, 'rest': {}}
    except (OSError, ValueError) as e: raise Unreadable(f'{path} cannot be read ({e})') from e
    builds, rest = (times.get('builds'), times.get('rest')) if isinstance(times, dict) else (None, None)
    if not (isinstance(builds, dict) and isinstance(rest, dict) and all(isinstance(pages, dict) and all(map(is_seconds, pages.values())) for pages in builds.values()) and all(map(is_seconds, rest.values()))):
        raise Unreadable(f'{path} cannot be read (it does not hold page times)')
    return times


def load_or_say(path=None):
    try: return load(path)
    except Unreadable as why:
        print(f'page_times.py: {why}: repair or remove it. Every page counts as unknown', file=sys.stderr, flush=True)
        return {'builds': {}, 'rest': {}}


def update(change, path=None):
    """Applies `change` to the times under a lock and writes them with a rename. A file that cannot be read is left as it is; status 1."""
    path = path or times_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(f'{path}.lock', 'a', encoding='utf-8') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try: times = load(path)
        except Unreadable as why:
            print(f"page_times.py: this reading's times are not kept: {why}: repair or remove it", file=sys.stderr, flush=True)
            return 1
        change(times)
        moving = f'{path}.{os.getpid()}'
        with open(moving, 'w', encoding='utf-8') as f: json.dump(times, f)
        os.replace(moving, path)
    return 0


def named(address, bind=None):
    """The address as the committed lists write it."""
    return address.replace(f'//{bind}:', '//capture-host:') if bind else address


def port(address): return str(urllib.parse.urlsplit(address).port or address)


def time_of(address, build, times):
    """The page's last time in this build, else in another, else None."""
    builds = times['builds']
    for pages in (builds.get(build, {}), *builds.values()):
        if address in pages: return pages[address]
    return None


def order(known):
    """The places of the pages in the order they are taken: those with no time first, in the set's order, then the slowest first. `known` is each page's time, or None, in the set's order."""
    return sorted(range(len(known)), key=lambda i: (known[i] is not None, -(known[i] or 0), i))


def span(seconds, copies):
    """How long `copies` take for pages of these times, each taking the next when it is free."""
    free = [0.0] * max(1, copies)
    for one in seconds: heapq.heapreplace(free, free[0] + one)
    return max(free)


def expected(addresses, builds, copies, times):
    """(seconds of the readings of every build, the page reads with no time, those there are), or None where no page has a time. An unknown page counts as the median of the known ones."""
    total, unknown, known_any = 0.0, 0, False
    for build in builds:
        found = [time_of(address, build, times) for address in addresses]
        known = [one for one in found if one is not None]
        if not known: return None
        known_any = True
        median = statistics.median(known)
        unknown += len(found) - len(known)
        total += span([median if found[i] is None else found[i] for i in order(found)], copies)
    return (total, unknown, len(addresses) * len(builds)) if known_any else None


def rest_of(scope, times):
    """What the last pass of this scope took besides its reading, else that of the other scope, else 0."""
    rest = times['rest']
    return rest.get(scope, next(iter(rest.values()), 0))


def say(scope, addresses, builds, copies, keep, now):
    times = load_or_say()
    found = expected(addresses, builds, copies, times)
    if found is None: return 1
    reading, unknown, reads = found
    rest = rest_of(scope, times)
    seconds = reading + rest
    if keep:
        with open(keep, 'w', encoding='utf-8') as f: f.write(str(round(seconds)))
    stamp = f'== {time.strftime("%H:%M:%S", time.gmtime(now))}'
    end = time.strftime('%H:%M', time.gmtime(now + seconds))
    print(f'{stamp} expected to take about {max(1, math.ceil(seconds / 60))} min and to end at about {end} UTC ({reads} page reads on {copies} copies, from each page\'s last time'
          f'{f", {unknown} with none counted as the median" if unknown else ""}; {round(rest / 60)} min of it beside the reading). Do not wrap it in a `timeout`', flush=True)
    return 0


# ---- the three slowest pages

def covered(intervals):
    """The time that one or more of the intervals cover."""
    total, end = 0.0, 0.0
    for start, stop in sorted(intervals):
        total += max(0.0, stop - max(start, end)); end = max(end, stop)
    return total


def last_result(spec):
    """The result of a test's last run, or None where it has none."""
    results = spec['tests'][-1].get('results') if spec.get('tests') else None
    return results[-1] if results else None


def parts(spec):
    """Where the seconds of a page's test went. The two list sweeps can overlap, so each has its own time and `rest` is what neither covers, after the first of them began."""
    whole = last_result(spec)['duration'] / 1000
    sweeps = (prediction_in(spec) or {}).get('sweeps', [])
    of = {trigger: [(s['atMs'] / 1000, (s['atMs'] + s['runtimeMs']) / 1000) for s in sweeps if s['trigger'] == trigger] for trigger in ('load', 'asked')}
    every = of['load'] + of['asked']
    before = min((start for start, _ in every), default=0.0)
    return {'whole': whole, 'before': before, 'load': covered(of['load']), 'asked': covered(of['asked']), 'rest': max(0.0, whole - before - covered(every))}


def slowest(report, build):
    """The lines that name the three slowest pages of a report, by port."""
    found = [(parts(spec), port(address)) for address, spec in specs(report) if last_result(spec)]
    found.sort(key=lambda row: -row[0]['whole'])
    return [f'slowest in {build}:'] + [f"  {name}: {p['whole']:.0f} s: {p['before']:.0f} s before the lists, {p['load']:.0f} s the load's lists, {p['asked']:.0f} s the second reading of the lists, "
                                       f"{p['rest']:.0f} s the rest (Tab walk, Escape, typing)" for p, name in found[:SLOWEST]]


# ---- what a kept reading and a whole pass leave

def idle_minutes(queue):
    """The copy-minutes of a queue's reading that no page used, from its first page's start to its last page's end."""
    if not queue['firstStart']: return 0.0
    return max(0.0, queue['copies'] * (queue['lastEnd'] - queue['firstStart']) - queue['busy']) / 60


def kept(queue, build, write_times):
    """A build's reading is kept: the time of each page that was read, unless the reading was made to measure copies, and the idle figure to the monitoring."""
    if events: events.emit('idle', chromium=build, minutes=round(idle_minutes(queue), 1))
    if not write_times: return 0
    read = {page['address']: page['seconds'] for page in queue['pages'].values() if page.get('seconds') is not None and page['state'] == 'kept'}
    return update(lambda times: times['builds'].setdefault(build, {}).update(read))


def rest(scope, seconds, queues):
    """Keeps what the pass took besides its queues, each from its first page's start to its last page's end."""
    reading = sum(q['lastEnd'] - q['firstStart'] for q in queues if q['firstStart'])
    return update(lambda times: times['rest'].update({scope: round(max(0.0, seconds - reading))}))


def note(pass_file, expected_seconds, idle):
    """`expectedSeconds` and `idleCopyMinutes` of a pass.json."""
    saved = load_json(pass_file)
    if expected_seconds is not None: saved['expectedSeconds'] = expected_seconds
    if idle: saved['idleCopyMinutes'] = idle
    with open(pass_file, 'w', encoding='utf-8') as f: json.dump(saved, f); f.write('\n')


def reading_of(readings):
    """({build: {address: seconds}}, the seconds the builds took to read) of a kept reading, from its report.json files."""
    found, took = {}, 0.0
    for build in sorted(os.listdir(readings)):
        folder = os.path.join(readings, build)
        if not os.path.isfile(os.path.join(folder, 'report.json')): continue
        found[build] = {address: last_result(spec)['duration'] / 1000 for address, spec in specs(load_json(os.path.join(folder, 'report.json'))) if last_result(spec)}
        stamps = load_json(os.path.join(folder, 'times.json'))
        began, ended = (time.mktime(time.strptime(stamps[name], '%Y-%m-%dT%H:%M:%SZ')) for name in ('startedAt', 'finishedAt'))
        took += ended - began
    return found, took


def seed(readings, pass_file):
    found, took = reading_of(readings)
    if not found: print(f'page_times.py: {readings} holds no <build>/report.json', file=sys.stderr); return 2
    scope = 'only' if os.path.exists(os.path.join(readings, 'only.txt')) else 'full'
    wall = load_json(pass_file).get('wallSeconds') if pass_file else None

    def change(times):
        for build, pages in found.items(): times['builds'].setdefault(build, {}).update(pages)
        if wall: times['rest'][scope] = round(max(0.0, wall - took))
    status = update(change)
    if status == 0: print(f"seeded {', '.join(f'{len(pages)} pages of {build}' for build, pages in found.items())}")
    return status


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('say'); p.add_argument('scope', choices=('only', 'full')); p.add_argument('--pages', required=True); p.add_argument('--copies', type=int, required=True); p.add_argument('--keep'); p.add_argument('builds', nargs='+')
    p = sub.add_parser('slowest'); p.add_argument('report'); p.add_argument('build')
    p = sub.add_parser('kept'); p.add_argument('queue'); p.add_argument('build'); p.add_argument('--no-times', action='store_true')
    p = sub.add_parser('rest'); p.add_argument('scope', choices=('only', 'full')); p.add_argument('--seconds', type=int, required=True); p.add_argument('queues', nargs='+')
    p = sub.add_parser('note'); p.add_argument('pass_file'); p.add_argument('--expected', type=int); p.add_argument('--idle', action='append', default=[])
    p = sub.add_parser('seed'); p.add_argument('readings'); p.add_argument('--pass-json')
    a = ap.parse_args(argv)
    if a.command == 'say':
        listed = load_json(a.pages)
        return say(a.scope, [page['address'] for page in (listed if isinstance(listed, list) else listed['sample'])], a.builds, a.copies, a.keep, time.time())
    if a.command == 'slowest': print('\n'.join(slowest(load_json(a.report), a.build)), flush=True)
    elif a.command == 'kept': return kept(load_json(a.queue), a.build, not a.no_times)
    elif a.command == 'rest': return rest(a.scope, a.seconds, [load_json(path) for path in a.queues])
    elif a.command == 'note': note(a.pass_file, a.expected, {build: float(minutes) for build, _, minutes in (one.partition('=') for one in a.idle)})
    else: return seed(a.readings, a.pass_json)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
