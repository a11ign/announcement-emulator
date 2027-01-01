"""A11-907: what keeps a folder in any area of the tidy (tidy_passes.py, tidy_tickets.py, tidy_exams.py), beside the processes in it: what another part of the host reads."""
import json, os

import snapshot_homes
from only_pages import ROUNDS, last_full_file

SERVICE_ENV = os.path.join('.config', 'a11ign', 'announcement-emulator-frozen-pages.env')
SERVICE_CHECKOUT = 'frozen-pages-service'
LINK_DEPTH = 4
NOT_SEARCHED = ('node_modules', 'snapshots', 'hars', 'batches', '.git')      # large, and no link that the tools make is in one


def base(): return os.path.join(os.path.realpath(os.path.expanduser('~')), '.local', 'share', 'a11ign')


def inside(path, folder): return path.startswith(folder + os.sep)


def overlaps(one, other): return one == other or inside(one, other) or inside(other, one)


class Unknown(Exception):
    """A file that says what to keep is there, or has to be, and cannot be read: its path."""


def lines_of(path, required=False):
    """The lines of `path`; none where there is no such file and it need not be there."""
    try:
        with open(path, encoding='utf-8') as f: return f.read().splitlines()
    except FileNotFoundError as error:
        if required: raise Unknown(path) from error
        return []
    except (OSError, ValueError) as error: raise Unknown(path) from error


def object_of(path):
    """The JSON object of `path`; {} where there is no such file."""
    text = '\n'.join(lines_of(path))
    if not text and not os.path.lexists(path): return {}
    try: value = json.loads(text)
    except ValueError as error: raise Unknown(path) from error
    if not isinstance(value, dict): raise Unknown(path)
    return value


def last_full_named():
    """What dev-loop-last-full.json names: its `out`, and what the pass.json there reads or records from."""
    out = object_of(last_full_file()).get('out')
    if not isinstance(out, str) or not out: return []
    told = object_of(os.path.join(out, 'pass.json'))
    return [os.path.realpath(p) for p in (out, told.get('readings'), told.get('recordings')) if isinstance(p, str) and p]


def round_homes():
    """The saved pages that the committed rounds are served from, and what a round kept on this host is made of (A11-1238): its kept folder, and the pages files of its home."""
    try: rounds = [found for found in map(snapshot_homes.round_of, lines_of(ROUNDS, required=True)) if found]
    except ValueError as error: raise Unknown(ROUNDS) from error
    served = [os.path.join(base(), found.snapshots, part) for found in rounds if found.snapshots
              for part in ('snapshots', 'serve.json', *(('frozen-pages.json', 'accepted.json') if found.kept else ()))]
    return served + [os.path.join(base(), found.kept) for found in rounds if found.kept]


def service_paths():
    """The frozen-pages service's saved pages and its checkout."""
    found = [os.path.join(base(), SERVICE_CHECKOUT)]
    for line in lines_of(os.path.join(os.path.expanduser('~'), SERVICE_ENV)):
        name, _, value = line.partition('=')
        if name.strip() == 'FROZEN_HOME' and value: home = os.path.realpath(value.strip().strip('"\'')); found += [os.path.join(home, 'snapshots'), os.path.join(home, 'serve.json')]
    return found


def links_under(folder, depth=LINK_DEPTH):
    """(link, what it resolves to) of every link in the top levels of `folder`, links not followed."""
    try: entries = list(os.scandir(folder))
    except OSError: return
    for entry in entries:
        if entry.is_symlink(): yield entry.path, os.path.realpath(entry.path)
        elif depth > 1 and entry.is_dir(follow_symlinks=False) and entry.name not in NOT_SEARCHED: yield from links_under(entry.path, depth - 1)


def used_by(processes):
    """One reason for the processes in a folder: the first of them, and how many more."""
    if not processes: return []
    more = f' and {len(processes) - 1} more' if len(processes) > 1 else ''
    return [f'in use by process {processes[0].pid} ({processes[0].command}){more}']


class Keeps:
    """Read once, then asked of each folder. Where a file that says what to keep cannot be read, every folder stays."""
    def __init__(self):
        self.links = list(links_under(base()))
        self.named, self.unknown = [], []
        for why, paths in (('named in dev-loop-last-full.json', last_full_named), ('named by rounds.txt', round_homes), ('read by the frozen-pages service', service_paths)):
            try: self.named.append((why, paths()))
            except Unknown as error: self.unknown.append(f'cannot read {error}, so what it keeps is not known')

    def of(self, part, home=None):
        """Why `part` stays. A link counts where it is outside `home` (the folder that `part` belongs to, else `part` itself)."""
        reasons = self.unknown + [why for why, paths in self.named if any(overlaps(path, part) for path in paths)]
        home = home or part
        linked = sorted(link for link, target in self.links if overlaps(target, part) and inside(target, base()) and link != home and not inside(link, home))
        return reasons + [f'linked to by {os.path.relpath(link, base())}' for link in linked[:1]]
