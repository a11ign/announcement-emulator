"""A11-1238: the rounds of rounds.txt whose files stay on this host. A line with `kept=<folder>` has no committed records: its records archive is in that folder under ~/.local/share/a11ign, and such a round is made into
an ordinary round folder, of links, that the rest of the loop reads as it reads a committed one.

    python3 host_rounds.py choose <rounds.txt> --out <dir> [--primary-only] [--also <set>]... [--only <ports>] [--elsewhere] [--readings <dir>]
        a line for each round a pass reads or scores: <round folder> <primary|secondary> <set or -> <home of its saved pages or ->, the folder of a kept round being <out>/rounds/<name>, not yet made
    python3 host_rounds.py make <rounds.txt> <round folder> ...       makes the folders of the kept rounds among them

A set is the first name of `snapshots=`. A round marked `asked` is read only where `--also` names its set or `--only` asks for a page of it. Where AE_COMMITTED_RECORDS_ONLY is set (CI) a kept round is left out.
Nothing here holds what is on a page: the archives and the pages files of a wide home stay on the host."""
import argparse, glob, hashlib, json, os, shutil, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay_pass as replay       # noqa: E402
import round2_records as records   # noqa: E402
import snapshot_homes              # noqa: E402

MW = os.path.dirname(HERE)
PAGES = 'frozen-pages.json'
ACCEPTED = 'accepted.json'
MADE = 'rounds'


class Refused(Exception):
    """A round cannot be read: the message names it and the file."""


def name_of(round_): return os.path.basename(round_.dir)


def set_of(round_): return round_.snapshots.split('/')[0] if round_.snapshots else None


def committed(middleware, round_, name): return os.path.join(middleware, round_.dir, name)


def home_of(round_): return os.path.join(snapshot_homes.shared_folder(), round_.snapshots)


def kept_of(round_): return os.path.join(snapshot_homes.shared_folder(), round_.kept)


def pages_path(middleware, round_):
    """The committed pages file where the round has one, else, for a kept round, its home's."""
    path = committed(middleware, round_, PAGES)
    if os.path.exists(path) or not round_.kept: return path
    return os.path.join(home_of(round_), PAGES)


def is_saved(middleware, round_): return bool(round_.kept) or os.path.exists(committed(middleware, round_, PAGES))


def sample_of(round_, path):
    if not os.path.isfile(path): raise Refused(f'{name_of(round_)}: there is no {path}')
    with open(path, encoding='utf-8') as f: return json.load(f)['sample']


def files_of(middleware, round_):
    """{name in the round folder: where it is} of a kept round. The manifest and the job notes are the committed ones where the round has them."""
    def committed_else_kept(name):
        path = committed(middleware, round_, name)
        return path if os.path.exists(path) else os.path.join(kept_of(round_), name)

    found = {PAGES: pages_path(middleware, round_), records.ARCHIVE: os.path.join(kept_of(round_), records.ARCHIVE), records.MANIFEST: committed_else_kept(records.MANIFEST), records.JOBS: committed_else_kept(records.JOBS)}
    held = committed(middleware, round_, records.HOST_RECORDS)
    if os.path.exists(held): found[records.HOST_RECORDS] = held
    return found


def check(middleware, round_):
    """Refused where a file of a kept round is missing, its archive is not the one the manifest names, or its home's pages file lists other pages or ports than accepted.json."""
    name, found = name_of(round_), files_of(middleware, round_)
    for path in found.values():
        if not os.path.isfile(path): raise Refused(f'{name}: there is no {path}')
    with open(found[records.ARCHIVE], 'rb') as f: digest = hashlib.sha256(f.read()).hexdigest()
    if records.manifest_of(os.path.dirname(found[records.MANIFEST])).get(records.ARCHIVE) != digest: raise Refused(f'{name}: {found[records.ARCHIVE]} is not the archive {found[records.MANIFEST]} names')
    if found[PAGES] == committed(middleware, round_, PAGES): return
    # by port and live page: accepted.json names the server by its real address, and in the order the pages were read
    listed, accepted = (sorted((urllib.parse.urlsplit(page['url']).port, page['live']) for page in sample_of(round_, path)) for path in (found[PAGES], os.path.join(home_of(round_), ACCEPTED)))
    if listed != accepted: raise Refused(f'{name}: {found[PAGES]} does not list the pages and ports of the {ACCEPTED} beside it')


def make(middleware, round_, folder):
    """The round folder of a kept round, made anew."""
    check(middleware, round_)
    shutil.rmtree(folder, ignore_errors=True); os.makedirs(folder)
    for name, path in files_of(middleware, round_).items(): os.symlink(path, os.path.join(folder, name))


def addresses_held(readings):
    """The addresses that the reports of a readings directory hold a test of."""
    found = set()
    for path in glob.glob(os.path.join(readings, '*', 'report.json')):
        with open(path, encoding='utf-8') as f: suites = json.load(f).get('suites', [])
        found.update(spec.get('title', '').removeprefix(replay.WALK) for spec in replay.specs_of({'suites': suites}))
    return found


def ports_of(sample): return {urllib.parse.urlsplit(page['address']).port for page in sample}


def say(text): print(f'host_rounds.py: {text}', file=sys.stderr)


def asked_by_ports(middleware, round_, only, found_ports, unread):
    """Whether `--only` takes the round: every committed one, and a kept one that serves one of its ports. The ports seen go into `found_ports`, and a kept round that cannot be read into `unread`."""
    if not round_.kept:
        path = committed(middleware, round_, PAGES)
        if os.path.exists(path): found_ports |= ports_of(sample_of(round_, path))
        return True
    try: ports = ports_of(sample_of(round_, pages_path(middleware, round_)))
    except Refused as refused:
        unread.append(refused)
        return False
    found_ports |= ports
    if not ports & set(only): return False
    check(middleware, round_)
    return True


def held_by_readings(middleware, round_, held):
    """Whether a pass that only scores takes the round: every committed one, and a kept one where the readings hold one of its pages."""
    if not round_.kept: return True
    try: sample = sample_of(round_, pages_path(middleware, round_))
    except Refused as refused:
        say(f'{refused}: it is not scored')
        return False
    if not held & {page['address'] for page in sample}: return False
    check(middleware, round_)
    return True


def read_in_full(middleware, round_, named):
    """Whether a pass that reads the set takes the round. An `asked` one only where `--also` names its set."""
    if round_.asked and not named: return False
    if not round_.kept: return True
    try: check(middleware, round_)
    except Refused as refused:
        raise Refused(f"{refused} ({'leave out --also ' + set_of(round_) if named else '--primary-only reads without it'})") from None
    return True


def choose(middleware, rounds, primary_only=False, also=(), only=None, elsewhere=False, held=None):
    """The rounds a pass takes, in rounds.txt's order. `only` is the ports of `--only`, `held` the addresses of the readings a pass only scores, `elsewhere` that they were made on another machine, which read no saved page."""
    unknown = sorted(set(also) - {set_of(round_) for round_ in rounds})
    if unknown: raise Refused(f"--also: rounds.txt has no set {', '.join(unknown)}")
    committed_only = bool(os.environ.get(records.COMMITTED_ONLY))
    chosen, unread, found_ports = [], [], set()
    for round_ in rounds:
        named = set_of(round_) in also
        if round_.secondary and primary_only and not named: continue
        if elsewhere and is_saved(middleware, round_): continue
        if round_.kept and committed_only:
            say(f'{name_of(round_)} is left out: its records are on the host, and {records.COMMITTED_ONLY} is set')
            continue
        if only is not None: taken = asked_by_ports(middleware, round_, only, found_ports, unread)
        elif held is not None: taken = held_by_readings(middleware, round_, held)
        else: taken = read_in_full(middleware, round_, named)
        if taken: chosen.append(round_)
    if unread and set(only) - found_ports: raise unread[0]
    return chosen


def line_of(middleware, round_, out):
    folder = os.path.join(out, MADE, name_of(round_)) if round_.kept else os.path.join(middleware, round_.dir)
    return f"{folder} {snapshot_homes.SECONDARY if round_.secondary else 'primary'} {set_of(round_) or '-'} {round_.snapshots or '-'}"


def command_line():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    c = sub.add_parser('choose'); c.add_argument('rounds_file'); c.add_argument('--out', required=True); c.add_argument('--primary-only', action='store_true'); c.add_argument('--also', action='append', default=[])
    c.add_argument('--only', type=lambda text: [int(port) for port in text.split(',') if port]); c.add_argument('--elsewhere', action='store_true'); c.add_argument('--readings')
    m = sub.add_parser('make'); m.add_argument('rounds_file'); m.add_argument('folders', nargs='+')
    return ap


def main(argv, middleware=MW):
    a = command_line().parse_args(argv)
    try:
        rounds = snapshot_homes.rounds(a.rounds_file)
        if a.command == 'choose':
            held = addresses_held(a.readings) if a.readings else None
            for round_ in choose(middleware, rounds, a.primary_only, a.also, a.only, a.elsewhere, held): print(line_of(middleware, round_, a.out))
        else:
            kept = {name_of(round_): round_ for round_ in rounds if round_.kept}
            for folder in a.folders:
                if os.path.basename(folder) in kept: make(middleware, kept[os.path.basename(folder)], folder)
    except (Refused, OSError, ValueError) as refused:
        say(str(refused))
        return 2
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
