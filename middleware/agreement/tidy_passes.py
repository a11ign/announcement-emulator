"""A11-904: what a development-loop home keeps of its passes, and the removal of the rest. `dev_loop.py tidy` is the command; dev_loop.sh calls it at the end of a pass.
A11-907 added the limit on what a home keeps, and the command's other areas: ticket folders (tidy_tickets.py) and exam homes (tidy_exams.py).

A pass is a reading (`readings/pass-<n>`) with the out folders that name it, or either one alone. A kept pass is left whole, for every reason that holds. From any other pass only the names the tools write as
recordings, working files and logs are removed (`removable`): the figures, `pass.json`, `scored/` and anything unknown stay. Symlinks are never followed."""
import collections, contextlib, dataclasses, datetime, fcntl, glob, json, os, re, shutil, stat, sys, time

import tidy_disk
import tidy_keeps
from only_pages import last_full_file

KEEP_DAYS = 3
LOW_SPACE_GB = 60
GB = 10 ** 9
DAY = 86400
RECENT = f'ended less than {KEEP_DAYS} days ago'
LIMIT_GB = 30      # what the passes a home keeps may hold together
LIMIT_FLOOR_DAYS = 1      # a pass younger than this is never taken for the limit
BUILD_FOLDERS = ('cache', 'projects')
BUILDS_KEPT = 2
AFTER_PASS_BUDGET_S = 5 * 60      # the reading lock is held meanwhile
AREAS = ('home', 'tickets', 'exams')
LIMITED = 'limitAt'      # the key of a home's tidy.json once its first removal for the limit was made by hand
FULL_PASSES_KEPT = ('the last full pass', 'the full pass before it')
NOT_OUT_FOLDERS = ('out', 'readings', 'frozen', 'snap', 'cache', 'projects', 'bundle')      # directly under a home, and never a pass's out folder
OUT_MARKS = ('pass.json', 'dev-pages.json')      # the second marks a pass that stopped before it was scored
BUILD_NAME = re.compile(r'\d+(\.\d+)+')      # a Chromium build's folder in a reading
READING_NAMES = ('recordings.json', 'sweep-plans.json', '*.log')
OUT_NAMES = ('work', 'replay-work', 'replayed', 'units', os.path.join('only', '*', 'work'), '*.log')
TIDIED = 'tidy.json'      # in a home whose first removal was made (or that never had one to make): a pass's own end tidies only there
KEEP_FILE = 'keep'
REPLAY_SCRIPT = 'replay_pass.sh'
LOCK = os.path.join('.local', 'share', 'a11ign', 'dev-loop-reading.lock')      # dev_loop.sh's: one reading at a time on this host


@dataclasses.dataclass
class Pass:
    name: str                  # as it is listed: the reading's path in the home, else the out folder's
    reading: str = None        # its folder under readings/, where it has one
    outs: list = dataclasses.field(default_factory=list)      # [(folder, what its pass.json says)]

    def folders(self): return ([self.reading] if self.reading else []) + [folder for folder, _ in self.outs]


# ---- the passes of a home

def inside(path, folder): return path.startswith(folder + os.sep)


def is_real_folder(path): return os.path.isdir(path) and not os.path.islink(path)


def real_folders(parent):
    if not is_real_folder(parent): return []
    return sorted(e.path for e in os.scandir(parent) if e.is_dir(follow_symlinks=False))


def read_object(path):
    """The JSON object of `path`; {} where there is no such file, None where it holds no object."""
    try:
        with open(path, encoding='utf-8') as f: value = json.load(f)
    except FileNotFoundError: return {}
    except (OSError, ValueError): return None
    return value if isinstance(value, dict) else None


def candidate_out_folders(home): return [f for f in real_folders(home) if os.path.basename(f) not in NOT_OUT_FOLDERS] + real_folders(os.path.join(home, 'out'))


def out_folders(home):
    """(folder, pass.json) of every out folder directly under the home or its out/."""
    for folder in candidate_out_folders(home):
        if not any(os.path.isfile(os.path.join(folder, mark)) for mark in OUT_MARKS): continue
        told = read_object(os.path.join(folder, 'pass.json'))
        if told is not None: yield folder, told


def named_path(told, key):
    """The resolved path that a pass.json gives under `key`, or None."""
    value = told.get(key)
    return os.path.realpath(value) if isinstance(value, str) and value else None


def joined_to_what_they_read(home, readings, alone):
    """The passes, once each out folder that reads from inside another pass (a replayed reading scored again) is part of that one."""
    passes = list(readings) + alone
    for one in alone:
        for _, told in one.outs:
            named = named_path(told, 'readings')
            owner = next((p for p in passes if p is not one and named and holds(p, named)), None)
            if owner: owner.outs += one.outs; passes.remove(one); break
    return passes


def find_passes(home):
    """The passes of a resolved `home`. An out folder whose readings are outside this home is no pass of it."""
    readings = {f: Pass(os.path.relpath(f, home), reading=f) for f in real_folders(os.path.join(home, 'readings')) if os.path.basename(f).startswith('pass-')}
    alone = []
    for folder, told in out_folders(home):
        named = named_path(told, 'readings')
        if named and not inside(named, home): continue
        if named in readings: readings[named].outs.append((folder, told))
        else: alone.append(Pass(os.path.relpath(folder, home), outs=[(folder, told)]))
    return joined_to_what_they_read(home, readings.values(), alone)


def refusal(home):
    """Why `home` is not a development loop's, or None."""
    for name in ('serve.json', 'snapshots'):
        if os.path.exists(os.path.join(home, name)): return f'{home} has {name}: it is a home of saved pages, not of the development loop'
    if not is_real_folder(os.path.join(home, 'readings')): return f'{home} has no readings/: it is not a home of the development loop'
    return unreadable_mark(home)


def unreadable_mark(home):
    """Why nothing can be tidied: an out folder marked to keep whose pass.json does not say which reading is its own."""
    for folder in candidate_out_folders(home):
        if os.path.lexists(os.path.join(folder, KEEP_FILE)) and read_object(os.path.join(folder, 'pass.json')) is None:
            return f'{folder} has a {KEEP_FILE} file and a pass.json that cannot be read, so which reading it keeps is not known: mend or remove its pass.json'
    return None


# ---- what keeps a pass whole

def modified(path):
    try: return os.lstat(path).st_mtime
    except OSError: return None


def files_of(folder):
    if not folder: return []
    return [e.path for e in os.scandir(folder) if e.is_file(follow_symlinks=False)]


def builds_of(reading): return [f for f in real_folders(reading) if BUILD_NAME.fullmatch(os.path.basename(f))] if reading else []


def ended(one):
    """The newest modification of the reading's files, its builds' files and the out folders' marks: scoring a pass again keeps it longer. A pass with no file yet is as old as its folder."""
    files = files_of(one.reading) + [f for build in builds_of(one.reading) for f in files_of(build)]
    files += [os.path.join(folder, mark) for folder, _ in one.outs for mark in OUT_MARKS]
    times = [t for t in map(modified, files) if t is not None]
    return max(times or [modified(f) for f in one.folders()])


def is_full(one):
    """A pass that read the whole set and made its figure. No `full` key is asked for: passes older than it have none."""
    return any(told and os.path.isfile(os.path.join(folder, 'dev-figure.json')) and not (told.get('only') or told.get('replay') or told.get('scoreOnly')) for folder, told in one.outs)


def holds(one, path): return any(path == folder or inside(path, folder) for folder in one.folders())


def named_as_last_full(passes):
    """The passes that dev-loop-last-full.json names: by its `out`, or by what the pass.json there reads or records from."""
    out = (read_object(last_full_file()) or {}).get('out')
    if not out: return []
    out = os.path.realpath(out)
    readings = read_by(out)
    return [p for p in passes if p.reading in readings or any(folder == out for folder, _ in p.outs)]


@dataclasses.dataclass
class Process:
    pid: int
    command: str
    paths: list      # its working folder, open files and arguments, resolved
    replayed: list   # the numbers it gives replay_pass.sh as --pass
    cwd: str = None


def link_target(path):
    try: return os.readlink(path)
    except OSError: return None


def read_by(out_folder):
    """What the pass.json of an out folder, in any home, reads or records from: a run given that folder (`--before`) is in those."""
    told = read_object(os.path.join(out_folder, 'pass.json')) or {}
    return [path for path in (named_path(told, 'readings'), named_path(told, 'recordings')) if path]


def process_at(folder):
    """What the process of /proc/<pid> `folder` holds, or None where it is gone or not ours to read."""
    try:
        if os.stat(folder).st_uid != os.getuid(): return None
        with open(os.path.join(folder, 'cmdline'), 'rb') as f: arguments = [os.fsdecode(a) for a in f.read().split(b'\0') if a]
    except OSError: return None
    cwd = link_target(os.path.join(folder, 'cwd'))
    try: descriptors = os.listdir(os.path.join(folder, 'fd'))
    except OSError: descriptors = []
    held = [cwd] + [link_target(os.path.join(folder, 'fd', fd)) for fd in descriptors]
    paths = [p for p in held if p and p.startswith(os.sep)]
    given = [os.path.realpath(os.path.join(cwd or os.sep, a)) for a in arguments]
    paths += given + [read for folder in given for read in read_by(folder)]
    replays = any(os.path.basename(a) == REPLAY_SCRIPT for a in arguments)
    replayed = [n for option, n in zip(arguments, arguments[1:]) if replays and option == '--pass']
    command = os.path.basename(arguments[0]) if arguments else '?'
    return Process(int(os.path.basename(folder)), command, paths, replayed, cwd)


def processes():
    found = (process_at(f) for f in glob.glob('/proc/[0-9]*') if os.path.basename(f) != str(os.getpid()))
    return [p for p in found if p]


def uses(process, one):
    if one.reading and os.path.basename(one.reading).removeprefix('pass-') in process.replayed: return True
    return any(holds(one, path) for path in process.paths)


def use_of(one, running):
    """The reasons that say which processes are in the pass."""
    return [f'in use by process {p.pid} ({p.command})' for p in running if uses(p, one)]


def marks_of(one):
    for folder in one.folders():
        path = os.path.join(folder, KEEP_FILE)
        if not os.path.lexists(path): continue
        first = ''
        if os.path.isfile(path):
            with open(path, encoding='utf-8', errors='replace') as f: first = f.readline().strip()
        yield 'marked to keep' + (f': {first}' if first else '')


def keep_reasons(home, passes, now):
    """{pass name: [every reason that holds]}; a pass with none is tidied."""
    reasons = collections.defaultdict(list)
    ends = {p.name: ended(p) for p in passes}
    full = sorted((p for p in passes if is_full(p)), key=lambda p: ends[p.name], reverse=True)
    for why, one in zip(FULL_PASSES_KEPT, full): reasons[one.name].append(why)
    current = os.path.realpath(os.path.join(home, 'recordings', 'current'))
    for one in passes:
        if holds(one, current): reasons[one.name].append('recordings/current points at it')
    for one in named_as_last_full(passes): reasons[one.name].append(f'named in {os.path.basename(last_full_file())}')
    running, keeps = processes(), tidy_keeps.Keeps()
    for one in passes:
        reasons[one.name] += use_of(one, running) + list(marks_of(one))
        held = [why for folder in one.folders() for why in keeps.of(folder, home)]
        reasons[one.name] += [why for why in dict.fromkeys(held) if why not in reasons[one.name]]
        if now - ends[one.name] < KEEP_DAYS * DAY: reasons[one.name].append(RECENT)
    return reasons, ends


# ---- what is removed, and its size

def may_remove(path, folder, home):
    """Whether `path` is itself no link and lies inside the pass's `folder`, and that inside the home, once resolved."""
    resolved, parent = os.path.realpath(path), os.path.realpath(folder)
    return not os.path.islink(path) and inside(resolved, parent) and inside(parent, home)


def names_in(folder, pattern): return sorted(glob.glob(os.path.join(glob.escape(folder), pattern)))


def removable(one, home):
    """[(path, the pass folder it is in)] of the closed list of names that are there."""
    found = []
    if one.reading:
        # recordings.json first (READING_NAMES): a replay takes whatever batches are on disk, so a pass part removed must already be one it refuses
        patterns = list(READING_NAMES) + [os.path.join(os.path.basename(build), name) for build in builds_of(one.reading) for name in ('batches', 'report.json')]
        found += [(path, one.reading) for pattern in patterns for path in names_in(one.reading, pattern)]
    found += [(path, folder) for folder, _ in one.outs for pattern in OUT_NAMES for path in names_in(folder, pattern)]
    return [(path, folder) for path, folder in found if may_remove(path, folder, home)]


def size_of(path):
    """The disk blocks used by `path` and what is under it, links not followed."""
    try: found = os.lstat(path)
    except OSError: return 0
    total = found.st_blocks * 512
    if not stat.S_ISDIR(found.st_mode): return total
    try: entries = [e.path for e in os.scandir(path)]
    except OSError: return total
    return total + sum(map(size_of, entries))


def size_text(size): return f'{size / GB:.2f} GB' if size >= GB / 100 else f'{size / 10 ** 6:.1f} MB'


def names_text(home, targets):
    """What goes, by pass folder; the logs of a folder as one name."""
    by_folder = collections.defaultdict(list)
    for path, folder in targets: by_folder[folder].append(os.path.relpath(path, folder))
    parts = []
    for folder, names in by_folder.items():
        logs = [n for n in names if n.endswith('.log')]
        shown = [n for n in names if n not in logs] + ([f'{len(logs)} *.log'] if logs else [])
        parts.append(f"{os.path.relpath(folder, home)}: {', '.join(shown)}")
    return '; '.join(parts)


def not_passes_line(home, passes):
    held = {folder for p in passes for folder in p.folders()}
    found = [e.path for parent in ('readings', 'out') if is_real_folder(os.path.join(home, parent))
             for e in os.scandir(os.path.join(home, parent)) if e.is_dir() and e.path not in held]
    return f"not a pass's, left alone: {len(found)} folders under readings/ and out/, {size_text(sum(map(size_of, found)))}"


# ---- the builds and mirror links that a home no longer needs

def version(path): return [int(n) for n in re.findall(r'\d+', os.path.basename(path))]


def old_builds(home):
    """The build folders of cache/ and projects/ past the newest two, and the version links of mirror/ past the newest."""
    found = []
    for name in BUILD_FOLDERS:
        found += sorted((f for f in real_folders(os.path.join(home, name)) if BUILD_NAME.fullmatch(os.path.basename(f))), key=version)[:-BUILDS_KEPT]
    mirror = os.path.join(home, 'mirror')
    if is_real_folder(mirror): found += sorted((e.path for e in os.scandir(mirror) if e.is_symlink() and e.name.startswith('v')), key=version)[:-1]
    return found


def unused_builds(home):
    old = old_builds(home)
    if not old: return []
    running, keeps = processes(), tidy_keeps.Keeps()
    return [path for path in old
            if not any(held == path or inside(held, os.path.realpath(path)) for p in running for held in p.paths) and not os.path.lexists(os.path.join(path, KEEP_FILE))
            and not keeps.of(path, home) and inside(os.path.realpath(os.path.dirname(path)), home)]


# ---- the command

@dataclasses.dataclass
class Plan:
    home: str
    doomed: list      # [(pass, targets, size, age in days)], largest first
    kept: list        # [(pass, size, reasons)], largest first
    empty: int        # passes with no reason to be kept and nothing left to remove
    others: str
    over: list = dataclasses.field(default_factory=list)      # as doomed: recent passes that go for the limit alone, oldest first
    builds: list = dataclasses.field(default_factory=list)      # [(path, size)]
    unmet: int = 0      # what is still kept above the limit once `over` is gone

    def size(self): return sum(size for _, _, size, _ in self.doomed + self.over) + sum(size for _, size in self.builds)

    def under_the_limit_rule(self): return sum(size for _, _, size, _ in self.over) + sum(size for _, size in self.builds)


def over_the_limit(home, kept, ends, now):
    """(what goes for the limit, oldest first; the kept entries that stay; bytes still above it)."""
    total = sum(size for _, size, _ in kept)
    over, staying = [], []
    for one, size, reasons in sorted(kept, key=lambda k: ends[k[0].name]):
        age = (now - ends[one.name]) / DAY
        targets = removable(one, home) if total > LIMIT_GB * GB and reasons == [RECENT] and age >= LIMIT_FLOOR_DAYS else []
        if not targets: staying.append((one, size, reasons)); continue
        freed = sum(size_of(path) for path, _ in targets)
        over.append((one, targets, freed, age)); total -= freed
    return over, staying, max(0, total - LIMIT_GB * GB)


def plan_of(home, now):
    passes = find_passes(home)
    reasons, ends = keep_reasons(home, passes, now)
    doomed, kept, empty = [], [], 0
    for one in passes:
        if reasons[one.name]:
            kept.append((one, sum(map(size_of, one.folders())), reasons[one.name]))
            continue
        targets = removable(one, home)
        if not targets: empty += 1; continue
        doomed.append((one, targets, sum(size_of(path) for path, _ in targets), (now - ends[one.name]) / DAY))
    over, kept, unmet = over_the_limit(home, kept, ends, now)
    builds = [(path, size_of(path)) for path in unused_builds(home)]
    return Plan(home, sorted(doomed, key=lambda d: -d[2]), sorted(kept, key=lambda k: -k[1]), empty, not_passes_line(home, passes), over, builds, unmet)


def listing(plan):
    def line(one, targets, size, age): return f'remove  {one.name}  {size_text(size)}  {age:.1f} days old  {names_text(plan.home, targets)}'
    lines = [line(*d) for d in plan.doomed] + [f'{line(*d)}  (over the {LIMIT_GB} GB limit)' for d in plan.over]
    lines += [f'remove  {os.path.relpath(path, plan.home)}  {size_text(size)}  an older build' for path, size in plan.builds]
    lines.append(f'to remove: {size_text(plan.size())} from {len(plan.doomed) + len(plan.over)} passes')
    lines += [f"keep    {one.name}  {size_text(size)}  {'; '.join(reasons)}" for one, size, reasons in plan.kept]
    if plan.unmet: lines.append(f'the limit of {LIMIT_GB} GB cannot be met: {size_text(plan.unmet)} more than it is kept for the reasons above')
    return lines + [plan.others, f'{plan.empty} passes have nothing left to remove']


REMOVER = tidy_disk.Remover()


def delete(path, failed):
    """Removes `path` gently; each part that cannot be removed is added to `failed`, and the rest goes on."""
    REMOVER.remove(path, failed)


def remove(plan, failed, limited=True):
    """The number of passes removed from. Every keep reason is asked again before each pass, since removing takes a while: one that has one by now is left, and said."""
    count = 0
    for entry in plan.doomed + (plan.over if limited else []):
        one, targets = entry[0], entry[1]
        reasons, ends = keep_reasons(plan.home, find_passes(plan.home), time.time())
        since = reasons[one.name]
        if entry in plan.over and since == [RECENT] and time.time() - ends[one.name] >= LIMIT_FLOOR_DAYS * DAY: since = []
        if since: print(f"left    {one.name}  {'; '.join(since)}"); continue
        for path, folder in targets:
            if may_remove(path, folder, plan.home): delete(path, failed)
        count += 1
    if limited:
        still = set(unused_builds(plan.home))
        for path, _ in plan.builds:
            if path in still: delete(path, failed)
    return count


def say_removed(removing, what):
    """Runs `removing(failed)`, which returns how many of `what` it removed from, and says what went: the exit status."""
    failed, before, count, stopped = [], REMOVER.bytes, None, False
    try: count = removing(failed)
    except tidy_disk.OutOfTime: stopped = True
    for failure in failed: print(f'dev_loop.py tidy: not removed: {failure}', file=sys.stderr)
    gone = size_text(REMOVER.bytes - before)
    print(f'the time for this pass ended after {gone} of {what}: the next pass goes on' if stopped else f'removed {gone} from {count} {what}')
    return 1 if failed else 0


def tidied_marks(folder): return read_object(os.path.join(folder, TIDIED)) or {}


def mark_tidied(folder, *keys):
    marks = tidied_marks(folder)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    marks.update({key: now for key in keys or ('tidiedAt',)})
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, TIDIED), 'w', encoding='utf-8') as f: json.dump(marks, f); f.write('\n')


@contextlib.contextmanager
def reading_lock():
    """Yields whether the lock of the host's one reading was taken, without waiting."""
    path = os.path.join(os.path.expanduser('~'), LOCK)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: yield False
        else: yield True


def after_pass_home(home):
    """A home with something to remove and no first removal made by hand is left as it is; so is what the limit would take until that too was made by hand."""
    plan = plan_of(home, time.time())
    if not os.path.exists(os.path.join(home, TIDIED)):
        if not (plan.doomed or plan.under_the_limit_rule() or tidy_keeps.Keeps().unknown): mark_tidied(home); return 0
        print(f'dev_loop.py tidy: {size_text(plan.size())} of older passes can go, and nothing was removed: the first `dev_loop.py tidy --apply` in {home} is made by hand')
        return 0
    limited = LIMITED in tidied_marks(home)
    if not limited and plan.under_the_limit_rule():
        print(f'dev_loop.py tidy: {size_text(plan.under_the_limit_rule())} in {home} is over the limit, and stays until `dev_loop.py tidy --apply` has been run there by hand')
    return say_removed(lambda failed: remove(plan, failed, limited), 'passes')


def other_loop_homes(home):
    """The loop homes directly under ~/.local/share/a11ign, beside `home`."""
    return [f for f in real_folders(tidy_keeps.base()) if f != home and not refusal(f)]


def after_pass(home):
    """The tidy at the end of a pass, under the lock its script holds: this home, the other homes already tidied by hand, and each other area whose first removal was made by hand."""
    status = after_pass_home(home)
    for other in other_loop_homes(home):
        if os.path.exists(os.path.join(other, TIDIED)): status |= after_pass_home(other)
    marks, by_hand = tidied_marks(tidy_keeps.base()), []
    for area, found in (('tickets', tidy_tickets.candidates), ('exams', tidy_exams.homes)):
        if area not in marks:
            if found(): by_hand.append(area)
            continue
        status |= remove_area(area, area_plan(area, sizes=False))
    if by_hand: print(f"dev_loop.py tidy: nothing was removed of the {' and '.join(by_hand)}: `dev_loop.py tidy` lists them, and the first `tidy --apply --area <area>` is made by hand")
    return status


def area_plan(area, sizes=True):
    return tidy_tickets.plan_of(time.time(), sizes=sizes) if area == 'tickets' else tidy_exams.plan_of(time.time(), sizes=sizes)


def remove_area(area, plan):
    if area == 'tickets': return say_removed(lambda failed: tidy_tickets.remove(plan[0], delete, failed), 'ticket folders and files')
    return say_removed(lambda failed: tidy_exams.remove(plan, delete, failed), 'exam homes')


def area_listing(area, plan):
    return tidy_tickets.listing(*plan) if area == 'tickets' else tidy_exams.listing(plan)


def apply_by_hand(home, area):
    with reading_lock() as taken:
        if not taken: print('dev_loop.py tidy: a reading is running', file=sys.stderr); return 2
        if area == 'home':
            plan = plan_of(home, time.time())
            print('\n'.join(listing(plan)))
            status = say_removed(lambda failed: remove(plan, failed), 'passes')
            mark_tidied(home, 'tidiedAt', LIMITED)
        else:
            plan = area_plan(area)
            print('\n'.join(area_listing(area, plan)))
            status = remove_area(area, plan)
            mark_tidied(tidy_keeps.base(), area)
    return status


def left_alone():
    """The folders of ~/.local/share/a11ign that no rule of any area knows."""
    known = {path for folders in tidy_tickets.candidates().values() for path, _ in folders} | set(tidy_exams.homes())
    found = [f for f in real_folders(tidy_keeps.base()) if f not in known and refusal(f)]
    return [f'left alone  {os.path.basename(f)}  {size_text(size)}' for f, size in sorted(((f, size_of(f)) for f in found), key=lambda x: -x[1])]


def whole_listing(home, areas):
    lines = []
    if 'home' in areas:
        lines += listing(plan_of(home, time.time()))
        lines += [f'another loop home, {size_text(size_of(other))}: `DEV_LOOP_HOME={other} dev_loop.py tidy` lists it' for other in other_loop_homes(home)]
    for area, found in (('tickets', tidy_tickets.candidates), ('exams', tidy_exams.homes)):
        if area in areas and found(): lines += [f'-- {area}'] + area_listing(area, area_plan(area)) + [f'`dev_loop.py tidy --apply --area {area}` removes these']
    if len(areas) > 1: lines += left_alone()
    return lines + ['nothing was removed: --apply removes']


def tidy(home, apply=False, at_end_of_pass=False, area=None):
    """`dev_loop.py tidy`: the exit status."""
    global REMOVER
    home = os.path.realpath(home)
    if at_end_of_pass and area: print('dev_loop.py tidy: --after-pass takes no --area', file=sys.stderr); return 2
    refused = refusal(home) if area in (None, 'home') else None
    if refused: print(f'dev_loop.py tidy: {refused}', file=sys.stderr); return 2
    tidy_disk.lower_priority()
    REMOVER = tidy_disk.Remover(AFTER_PASS_BUDGET_S if at_end_of_pass else None)
    if at_end_of_pass: return after_pass(home)
    if apply: return apply_by_hand(home, area or 'home')
    print('\n'.join(whole_listing(home, [area] if area else list(AREAS))))
    return 0


# ---- the space left

def free_space(home):
    """Says so where the drive of `home` (or of its nearest folder that is there) has under LOW_SPACE_GB free."""
    there = os.path.abspath(home)
    while not os.path.exists(there): there = os.path.dirname(there)
    free = shutil.disk_usage(there).free
    if free < LOW_SPACE_GB * GB: print(f'dev_loop.sh: only {free // GB} GB is free on the drive of {home}: dev_loop.py tidy lists what can go', file=sys.stderr)
    return 0


import tidy_exams      # at the end: both take names of this module
import tidy_tickets
