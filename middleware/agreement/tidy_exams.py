"""A11-907: a production exam's home keeps what cannot be made again and is not committed; the rest goes once the exam's scored results are merged."""
import fnmatch, os, re, subprocess, time

import tidy_keeps
import tidy_passes as tp

HERE = os.path.dirname(os.path.abspath(__file__))
HOMES = 'production-exam*'
RESULTS = 'origin/main:middleware/results/{}/bars.txt'
# whole, and not looked into: live pages that have changed since, and the fleet's captures and choice of pages
KEPT_UNSEARCHED = ('hars', 'snapshots', 'index-before-*', 'records*', 'job*', 'gate-job')
# the held-out reading itself; only a recording in one goes
KEPT = ('readings*', 'macos-merged-*', 'macos-partial', 'score*', 'units', 'shots')
REMOVED_FOLDERS = ('batches*', 'bundle', 'pack', 'mirror', 'cache', 'projects')
REMOVED_FILES = ('*.log', 'serve.requests')
MACOS_PARTS = ('macos-download', 'macos-shards-*')
RECORDINGS = ('recording-*.jsonl', 'recording-*.jsonl.gz')
RECORDING_FOLDER = re.compile(r'rec\d*')


def matches(name, patterns): return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def homes():
    base = tidy_keeps.base()
    return [f for f in tp.real_folders(base) if fnmatch.fnmatchcase(os.path.basename(f), HOMES)]


def merged(name):
    """Whether the checkout's origin/main has the exam's scored results."""
    return not subprocess.run(['git', '-C', HERE, 'cat-file', '-e', RESULTS.format(name)], capture_output=True, check=False).returncode


def recordings(folder):
    """The recordings under `folder` at any depth, links not followed."""
    in_recording_folder = RECORDING_FOLDER.fullmatch(os.path.basename(folder))
    for entry in os.scandir(folder):
        if entry.is_dir(follow_symlinks=False): yield from recordings(entry.path)
        elif entry.is_file(follow_symlinks=False) and (matches(entry.name, RECORDINGS) or (in_recording_folder and entry.name.endswith('.jsonl'))): yield entry.path


def builds_in(folder, name):
    """The Chromium builds that a macos part holds: those of its own name and of the folders in it."""
    found = set(re.findall(r'(?<![\d.])\d+(?:\.\d+){2,}', name))
    for _, folders, _ in os.walk(folder):
        for each in folders: found |= set(re.findall(r'(?<![\d.])\d+(?:\.\d+){2,}', each))
    return found


def has_report(folder): return any('report.json' in files for _, _, files in os.walk(folder))


def unmerged_builds(home, folder):
    """The builds of a macos part with no merged report; None where it names no build."""
    builds = builds_in(folder, os.path.basename(folder))
    if not builds: return None
    return sorted(b for b in builds if not has_report(os.path.join(home, f'macos-merged-{b}')))


def sorted_parts(home):
    """(what would go, [(part, why it stays)]) by the file kinds alone."""
    going, staying = [], []
    for entry in sorted(os.scandir(home), key=lambda e: e.name):
        name, path = entry.name, entry.path
        if entry.is_symlink(): staying.append((path, 'a link'))
        elif entry.is_dir(follow_symlinks=False):
            if matches(name, KEPT_UNSEARCHED): staying.append((path, 'cannot be made again'))
            elif matches(name, REMOVED_FOLDERS): going.append(path)
            elif matches(name, MACOS_PARTS):
                missing = unmerged_builds(home, path)
                if missing == []: going.append(path)
                else: staying.append((path, f"no merged report for {', '.join(missing)}" if missing else 'names no build'))
            else:
                going += recordings(path)
                staying.append((path, 'the held-out reading' if matches(name, KEPT) else 'no rule knows it'))
        elif matches(name, REMOVED_FILES) or matches(name, RECORDINGS): going.append(path)
        else: staying.append((path, 'the fleet captures and the choice of pages' if name.endswith('.json') else 'no rule knows it'))
    return going, staying


def newest_in(path):
    times = [tp.modified(path)]
    if tp.is_real_folder(path):
        for folder, folders, files in os.walk(path): times += [tp.modified(os.path.join(folder, n)) for n in folders + files]
    return max((t for t in times if t is not None), default=time.time())


def marked(part, home):
    """Whether a keep file lies in `part`, or in a folder between it and its home."""
    folder = os.path.dirname(part)
    while tidy_keeps.inside(folder, home):
        if os.path.lexists(os.path.join(folder, tp.KEEP_FILE)): return True
        folder = os.path.dirname(folder)
    return os.path.basename(part) == tp.KEEP_FILE or any(tp.KEEP_FILE in folders + files for _, folders, files in os.walk(part))


def home_reasons(home, running):
    reasons = tidy_keeps.used_by([p for p in running if any(held == home or tidy_keeps.inside(held, home) for held in p.paths)])
    if os.path.lexists(os.path.join(home, tp.KEEP_FILE)): reasons.append('marked to keep')
    if not merged(os.path.basename(home)): reasons.append('its scored results are not on origin/main')
    return reasons


def plan_of_home(home, now, keeps, running, sizes=True):
    """(targets, size, reasons the whole home stays, [(part, size, why it stays)])."""
    size = (lambda path: tp.size_of(path)) if sizes else (lambda path: 0)
    reasons = home_reasons(home, running)
    if reasons: return [], 0, reasons, []
    going, staying = sorted_parts(home)
    targets = []
    for part in going:
        held = keeps.of(part, home)
        if marked(part, home): held.append('marked to keep')
        if held: staying.append((part, '; '.join(held)))
        elif tp.may_remove(part, home, tidy_keeps.base()): targets.append(part)
    if targets and now - max(map(newest_in, targets)) < tp.KEEP_DAYS * tp.DAY:
        later = f': {tp.size_text(sum(map(size, targets)))} goes later, of {names_text(home, targets)}' if sizes else ''
        return [], 0, [f'what would go changed less than {tp.KEEP_DAYS} days ago{later}'], []
    return targets, sum(map(size, targets)), [], [(part, size(part), why) for part, why in staying]


def plan_of(now, sizes=True):
    keeps, running = tidy_keeps.Keeps(), tp.processes()
    return [(home, *plan_of_home(home, now, keeps, running, sizes)) for home in homes()]


def names_text(home, targets):
    """The folders and files that go, the many recordings of a folder as a count."""
    names, recordings_of = [], {}
    for path in targets:
        relative = os.path.relpath(path, home)
        if path.endswith(('.jsonl', '.jsonl.gz')): recordings_of.setdefault(os.path.dirname(relative) or '.', []).append(relative)
        else: names.append(relative)
    return ', '.join(names + [f'{len(found)} recordings in {folder}/' for folder, found in recordings_of.items()])


def listing(plan):
    lines = []
    for home, targets, size, reasons, staying in plan:
        name = os.path.basename(home)
        if reasons: lines.append(f"keep    {name}  {tp.size_text(tp.size_of(home))}  {'; '.join(reasons)}"); continue
        if targets: lines.append(f'remove  {name}  {tp.size_text(size)}  {names_text(home, targets)}')
        lines += [f'keep    {name}/{os.path.relpath(part, home)}  {tp.size_text(part_size)}  {why}' for part, part_size, why in sorted(staying, key=lambda s: -s[1])]
    total, count = sum(p[2] for p in plan), sum(1 for p in plan if p[1])
    return lines + [f'to remove: {tp.size_text(total)} from {count} exam homes']


def remove(plan, delete, failed):
    """The number of homes removed from. Each home is planned again before anything in it goes."""
    count = 0
    for home, targets, _, _, _ in plan:
        if not targets: continue
        again, _, reasons, _ = plan_of_home(home, time.time(), tidy_keeps.Keeps(), tp.processes(), sizes=False)
        if reasons: print(f"left    {os.path.basename(home)}  {'; '.join(reasons)}"); continue
        for target in targets:
            if target in again and tp.may_remove(target, home, tidy_keeps.base()): delete(target, failed)
        count += 1
    return count
