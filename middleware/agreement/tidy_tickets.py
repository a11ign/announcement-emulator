"""A11-907: a ticket's own folders go a few days after it is Done. A ticket is Done where a merged pull request of the organisation closes its key and no open one names it."""
import collections, datetime, json, os, re, subprocess, time

import tidy_keeps
import tidy_passes as tp

ORG = 'a11ign'
TEMPORARY = os.path.join('.cache', 'atomaut', 'tmp')
LEVELS = 3
FOLDER_NAME = re.compile(r'(?:dev-loop-)?a11-(\d+)(?:-.+)?', re.I)
TEMPORARY_NAME = re.compile(r'(?:run-t-|dev-loop-)?a11-(\d+)(?:-.+)?', re.I)
LOOSE_NAME = re.compile(r'a11-(\d+)-.+', re.I)
NESTED_NAME = re.compile(r'a11-(\d+)(?:-.+)?', re.I)
CLOSING = r'(?<![\w-])(?:close[sd]?|closing|fix|fixes|fixed|fixing|resolve[sd]?|resolving|complete[sd]?|completing|implement|implements|implemented|implementing)'


def temporary(): return os.path.join(os.path.realpath(os.path.expanduser('~')), TEMPORARY)


def entries(folder):
    try: return sorted(os.scandir(folder), key=lambda e: e.name)
    except OSError: return []


def candidates():
    """{key: [(path, the area root it lies in)]}: every folder, and temporary file, whose whole name says it is a ticket's."""
    found = collections.defaultdict(list)
    def add(entry, match, root):
        if match and not entry.is_symlink(): found[f'A11-{match.group(1)}'].append((entry.path, root))
    base = tidy_keeps.base()
    for entry in entries(base):
        if not entry.is_dir(follow_symlinks=False): continue
        add(entry, FOLDER_NAME.fullmatch(entry.name), base)
        if FOLDER_NAME.fullmatch(entry.name) or tp.refusal(entry.path): continue
        for nested in entries(entry.path):      # directly inside a loop home
            if nested.is_dir(follow_symlinks=False) and not any(os.path.isfile(os.path.join(nested.path, mark)) for mark in tp.OUT_MARKS):
                add(nested, NESTED_NAME.fullmatch(nested.name), base)
    for entry in entries(temporary()):
        add(entry, (TEMPORARY_NAME if entry.is_dir(follow_symlinks=False) else LOOSE_NAME).fullmatch(entry.name), temporary())
    return dict(found)


def top_levels(path, levels=LEVELS):
    """`path` and every entry in its top `levels` levels, links not followed."""
    yield path
    if levels and tp.is_real_folder(path):
        for entry in entries(path): yield from top_levels(entry.path, levels - 1)


def newest(path): return max((t for t in map(tp.modified, top_levels(path)) if t is not None), default=time.time())


def has_key(path, key): return any(part.lower() == key.lower() for part in path.split(os.sep))


def local_reasons(key, folders, keeps, running, now):
    """Why the folders of `key` stay, from this host alone."""
    reasons = tidy_keeps.used_by([p for p in running if any(held == path or tidy_keeps.inside(held, path) for held in p.paths for path, _ in folders)
                                  or (p.cwd and has_key(p.cwd, key))])
    for path, _ in folders:
        if any(os.path.basename(found) == tp.KEEP_FILE for found in top_levels(path)): reasons.append('marked to keep')
        reasons += keeps.of(path)
    if any(now - newest(path) < tp.KEEP_DAYS * tp.DAY for path, _ in folders): reasons.append(f'changed less than {tp.KEEP_DAYS} days ago')
    return list(dict.fromkeys(reasons))


class NoAnswer(Exception):
    """GitHub did not say, so nothing is taken as Done."""


def gh(*args):
    try: done = subprocess.run(['gh', 'api', *args], capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as error: raise NoAnswer(f'gh did not run ({error.__class__.__name__})') from error
    if done.returncode: raise NoAnswer(f"gh failed: {(done.stderr.strip().splitlines() or ['no message'])[-1]}")
    try: return json.loads(done.stdout)
    except ValueError as error: raise NoAnswer('gh did not answer in JSON') from error


def search(query):
    found = gh('-X', 'GET', 'search/issues', '-f', f'q=org:{ORG} is:pr {query}', '-f', 'per_page=100')
    if found.get('incomplete_results') or found.get('total_count', 0) > len(found.get('items', [])): raise NoAnswer('gh answered with a part of the pull requests only')
    return found.get('items', [])


def closes(body, key): return re.search(rf'{CLOSING}\s*:?\s+(?:\[)?{key}(?!\d)', body or '', re.I) is not None


def names(pull, key):
    """Whether an open pull request names `key` in its body's Closes or Refs (alone, in a list or by its address), or in its branch."""
    address = r'(?:\[?|https?://\S*?/issue/)'
    before = rf'(?:{address}A11-\d+\S*?\s*(?:,|and|&|\s)\s*)*'
    named = re.search(rf'(?:{CLOSING}|(?<![\w-])refs)\s*:?\s+{before}{address}{key}(?!\d)', pull.get('body') or '', re.I)
    return bool(named) or re.search(rf'(?<![a-z0-9]){key}(?!\d)', pull.get('head', {}).get('ref', ''), re.I) is not None


class GitHub:
    """Asks once for the open pull requests, and once a key for the merged ones."""
    def __init__(self): self.open = None

    def open_pulls(self):
        if self.open is None: self.open = [gh(item['pull_request']['url']) for item in search('is:open')]
        return self.open

    def not_done(self, key, now):
        """Why `key` is not Done long enough, or None."""
        try:
            merged = [item for item in search(f'is:merged in:body "{key}"') if closes(item.get('body'), key)]
            if not merged: return 'no merged pull request closes it'
            last = max(datetime.datetime.fromisoformat(item['pull_request']['merged_at'].replace('Z', '+00:00')).timestamp() for item in merged)
            if now - last < tp.KEEP_DAYS * tp.DAY: return f'its last pull request merged less than {tp.KEEP_DAYS} days ago'
            open_one = next((p for p in self.open_pulls() if names(p, key)), None)
            if open_one: return f"an open pull request names it: {open_one.get('html_url')}"
        except NoAnswer as error: return f'not known to be Done: {error}'
        return None


def git(checkout, *args):
    return subprocess.run(['git', '--no-optional-locks', '-C', checkout, *args], capture_output=True, text=True, check=False)


def holds_work(checkout):
    """Whether the checkout has uncommitted changes or commits on no remote; a git that fails counts as yes."""
    status, unpushed = git(checkout, 'status', '--porcelain'), git(checkout, 'rev-list', '-n1', 'HEAD', '--all', '--not', '--remotes')
    return bool(status.returncode or unpushed.returncode or status.stdout.strip() or unpushed.stdout.strip())


def repository_of(checkout):
    """The folder whose git data a checkout uses: its own, or for a worktree the clone that holds its index and objects."""
    found = git(checkout, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    if found.returncode: return checkout
    common = os.path.realpath(found.stdout.strip())
    return os.path.dirname(common) if os.path.basename(common) == '.git' else common


def checkouts_with_work(path):
    """The checkouts in `path` that stay, each with the repository it needs."""
    found = [folder for folder in top_levels(path) if os.path.lexists(os.path.join(folder, '.git')) and holds_work(folder)]
    needed = [r for r in map(repository_of, found) if r == path or tidy_keeps.inside(r, path)]
    return list(dict.fromkeys(found + needed))


def may_go(path, root): return not os.path.islink(path) and tidy_keeps.inside(os.path.realpath(path), root)


def all_but(path, spared):
    """What goes of `path`: all of it, or what is beside the folders in `spared`."""
    if path in spared: return []
    if not any(tidy_keeps.inside(folder, path) for folder in spared): return [path]
    return [target for entry in entries(path) for target in all_but(entry.path, spared)]


def plan_of(now, hub=None, only=None, sizes=True):
    """(doomed, kept): doomed is [(key, path, root, targets, size)], kept is [(path, size, reasons)]."""
    hub, keeps, running = hub or GitHub(), tidy_keeps.Keeps(), tp.processes()
    size = (lambda path: tp.size_of(path)) if sizes else (lambda path: 0)
    doomed, kept = [], []
    for key, folders in candidates().items():
        if only and key != only: continue
        reasons = local_reasons(key, folders, keeps, running, now)
        if not reasons:
            why = hub.not_done(key, now)
            reasons = [why] if why else []
        for path, root in folders:
            if reasons: kept.append((path, size(path), reasons)); continue
            spared = checkouts_with_work(path)
            kept += [(folder, size(folder), ['a checkout with uncommitted changes or commits on no remote']) for folder in spared]
            targets = [t for t in all_but(path, spared) if may_go(t, root)]
            if targets: doomed.append((key, path, root, targets, sum(map(size, targets))))
    return sorted(doomed, key=lambda d: -d[4]), sorted(kept, key=lambda k: -k[1])


def shown(path):
    home = os.path.realpath(os.path.expanduser('~'))
    return '~' + path[len(home):] if tidy_keeps.inside(path, home) else path


def listing(doomed, kept):
    lines = [f'remove  {shown(path)}  {tp.size_text(size)}  {key} is Done' for key, path, _, _, size in doomed]
    lines.append(f'to remove: {tp.size_text(sum(d[4] for d in doomed))} from {len(doomed)} ticket folders and files')
    return lines + [f"keep    {shown(path)}  {tp.size_text(size)}  {'; '.join(reasons)}" for path, size, reasons in kept]


def remove(doomed, delete, failed):
    """The number removed from. What keeps a key is asked again of this host before each folder."""
    count = 0
    for key, path, root, targets, _ in doomed:
        since = local_reasons(key, candidates().get(key, []), tidy_keeps.Keeps(), tp.processes(), time.time())
        if since: print(f"left    {shown(path)}  {'; '.join(since)}"); continue
        for target in targets:
            if may_go(target, root): delete(target, failed)
        count += 1
    return count
