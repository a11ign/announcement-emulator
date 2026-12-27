"""A11-1015: from a merged batch of fixes to the next tickets, in one command (results/dev-loop/README.md says how a run uses it).

    python3 next_batch.py batch                                                              the batch, and whether a full pass may start now. Starts nothing
    python3 next_batch.py start  <out dir> --tickets <file> [--pass <name>] [--wait <s>]     the checks, one full pass (dev_loop.sh --full), then the report
    python3 next_batch.py report <out dir> --before <out dir> --tickets <file> [--to <dir>]  the report alone, on passes already read

It ends with 3 where the batch is empty, 4 where a full pass or an exam runs or waits, 5 where a pass for this batch was already read, 2 where anything else is wrong, and `start` with the status of a pass that failed.
The report is next-batch.md and next-batch.json: the figures and their coverage, the units lost and won, the groups of misses against the open tickets (--tickets, the file miss_groups.py takes) and at most four ticket
texts. It files nothing, publishes nothing, touches no box, changes no pin and starts no exam. Both files quote third parties' pages, so they stay on the host (ADR 0047): the command prints counts and paths only."""
import argparse, collections, contextlib, fcntl, glob, json, os, re, shutil, subprocess, sys, typing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop as loop            # noqa: E402
import miss_groups as mg           # noqa: E402
import only_pages                  # noqa: E402
import reading_turn                # noqa: E402
import round2_records as records   # noqa: E402

REPOSITORY = mg.REPOSITORY
DEV_LOOP = os.path.join(HERE, 'dev_loop.sh')
LOCK = os.path.join('.local', 'share', 'a11ign', 'dev-loop-reading.lock')      # under HOME, as dev_loop.sh has it
BATCHES = os.path.join('.local', 'share', 'a11ign', 'dev-loop-batches')
FAILED, EMPTY, BUSY, ALREADY_READ = 2, 3, 4, 5
CANNOT_MOVE = ('.acceptance/', '.changeset/', '.github/', 'middleware/results/dev-loop/')      # beside tests and documents
SCORED_ROUNDS = 'middleware/results/dev-loop/rounds.txt'      # in one of those folders, and says which pages are scored
KEPT_BEFORE = ('pass.json', 'dev-figure.json', os.path.join('units', 'units.jsonl'))      # what the report reads of the pass before
TICKETS_AT_MOST = 4
LETTERS_AT_MOST = 7000
TITLE_AT_MOST = 200
QUOTE_AT_MOST = 160
FIXES_AT_MOST = 8
LEVELS = ('names this unit', 'changed this symptom', 'names this page')      # strongest first
NOT_TOLD = 'not told'
VARIES = 'on one build: it may vary between readings'


class Refused(Exception):
    def __init__(self, message, status=FAILED):
        super().__init__(message)
        self.status = status


class Pull(typing.NamedTuple):
    number: typing.Optional[int]      # None: a commit on the first parent's line that names no pull request
    sha: str
    title: str
    files: tuple
    moves: bool      # whether it changed anything that can move a figure

    @property
    def name(self): return f'#{self.number}' if self.number else self.sha[:8]


# ---- git

def git(*args):
    done = subprocess.run(['git', '-C', REPOSITORY, '-c', 'core.quotepath=off', *args], capture_output=True, text=True, errors='replace')
    if done.returncode: raise Refused(f"git {' '.join(args[:2])} failed: {done.stderr.strip()}")
    return done.stdout


def is_ancestor(one, other): return subprocess.run(['git', '-C', REPOSITORY, 'merge-base', '--is-ancestor', one, other], capture_output=True).returncode == 0


def commit_of(told): return (told or '').partition('+')[0]


def can_move(path): return path == SCORED_ROUNDS or (mg.is_product(path) and not path.startswith(CANNOT_MOVE))


def pulls_between(before, after):
    """What was merged from `before` to `after`, oldest first."""
    found = []
    log = git('log', '--first-parent', '--reverse', '--diff-merges=first-parent', '--no-renames', '--name-only', '--format=%x01%H%x1f%s%x1f%b%x1f', f'{before}..{after}')
    for block in log.split('\x01')[1:]:
        sha, subject, message, names = block.split('\x1f')
        merged = re.match(r'Merge pull request #(\d+)\b', subject)
        squashed = re.search(r'\(#(\d+)\)\s*$', subject)
        number = int((merged or squashed).group(1)) if merged or squashed else None
        title = next((line.strip() for line in message.splitlines() if line.strip()), subject) if merged else subject
        files = tuple(name for name in names.split('\n') if name)
        found.append(Pull(number, sha, title, files, any(map(can_move, files))))
    return found


class Said(typing.NamedTuple):
    """What a pull request of the batch says of the units."""
    pull: Pull
    units: set           # {(port, channel, i)} its added lines name
    subjects: list       # of its `fix(` commits
    added: str


def said_by(pull):
    lines = [line[1:] for line in git('diff', '--no-renames', f'{pull.sha}^1', pull.sha).split('\n') if line.startswith('+') and not line.startswith('+++ ')]
    units = set().union(*(mg.named_units(line) for line in lines if re.search(r'\d{5}', line)))
    subjects = git('log', '--no-merges', '--format=%s', f'{pull.sha}^1..{pull.sha}').splitlines()      # of a squashed one, its own
    return Said(pull, units, [s for s in subjects if s.startswith('fix(')], '\n'.join(lines))


def holds_port(text, port): return bool(port) and re.search(rf'(?<!\d){port}(?!\d)', text) is not None


def pull_line(unit, rule, batch):
    """The strongest thing the batch says of the unit. It is a pointer, never the cause."""
    tests = (lambda s: (unit['port'], unit['channel'], unit['i']) in s.units,
             lambda s: rule.fixes is not None and any(re.search(rule.fixes, subject, re.IGNORECASE) for subject in s.subjects),
             lambda s: holds_port(s.added, unit['port']))
    for level, test in zip(LEVELS, tests):
        found = [s.pull.name for s in batch if test(s)]
        if found: return f"{', '.join(found)} {level}"
    return NOT_TOLD


# ---- when a pass may start

def last_full():
    told = only_pages.load_if_there(only_pages.last_full_file())
    if not told.get('out') or not commit_of(told.get('commit')) or commit_of(told.get('commit')) == 'unknown':
        raise Refused(f'no last full pass with its commit is named ({only_pages.last_full_file()}): name one with `only_pages.py remember <out dir>`')
    return {**told, 'commit': commit_of(told['commit'])}


def running():
    """Why a full pass may not start beside what holds the reading locks, or None. A `dev_loop.sh --only` is no full pass: dev_loop.sh waits for it."""
    lock = os.path.join(os.path.expanduser('~'), LOCK)
    for path in (lock, reading_turn.second_of(lock), reading_turn.wanted_of(lock)):
        if not reading_turn.is_held(path): continue
        pids = holders_of(path, all_of_them=path == reading_turn.wanted_of(lock))
        if not pids: return f'{path} is held and its holder cannot be told'
        for pid in pids:
            try:
                if not is_a_few_pages(pid): return f'a full pass, an exam or an unknown reading holds {path}: {reading_turn.describe(pid)}'
            except (OSError, ValueError, IndexError): return f'{path} is held and its holder cannot be told'
    return None


def holders_of(path, all_of_them):
    """The PIDs that hold the lock. A slot is inherited by what its reading starts, so the oldest is the reading; what waits to be alone holds it each for itself."""
    if not all_of_them:
        pid = reading_turn.holder_pid(path)
        return [pid] if pid else []
    status = os.stat(path)
    found = []
    for pid in filter(str.isdigit, os.listdir(reading_turn.PROC)):
        try:
            if reading_turn.holds(pid, (status.st_dev, status.st_ino)): found.append(int(pid))
        except OSError: continue      # it ended, or is another user's
    return found


def is_a_few_pages(pid):
    words = reading_turn.read(f'{reading_turn.PROC}/{pid}/cmdline').split('\0')
    return '--only' in words and any(os.path.basename(word) == 'dev_loop.sh' for word in words)


def record_path(commit): return os.path.join(os.path.expanduser('~'), BATCHES, f'{commit}.json')


def lives(record):
    try: return reading_turn.started_at(record['pid']) == record['startedAt']
    except (OSError, ValueError, IndexError): return False


def reading_of(record):
    """The reading a recorded start left in its loop home, or None."""
    readings, name = os.path.join(record['home'], 'readings'), record['pass']
    if os.path.isdir(os.path.join(readings, f'pass-{name}')): return os.path.join(readings, f'pass-{name}')
    unfinished = glob.glob(os.path.join(glob.escape(readings), 'unfinished', f'pass-{glob.escape(name)}-[0-9]*T[0-9]*Z-*'))
    return sorted(unfinished)[-1] if unfinished else None


def refuse_a_second_pass(commit):
    path = record_path(commit)
    if not os.path.exists(path): return
    try:
        record = loop.load(path)
        found = f"it runs now (PID {record['pid']})" if lives(record) else reading_of(record)
    except (OSError, ValueError, KeyError, TypeError) as e: raise Refused(f'whether this batch was read cannot be told ({path}): {e!r}. Removing that file is how a second pass is allowed', ALREADY_READ) from None
    if found: raise Refused(f'a pass for this batch was already read: {found}. Removing {path} is how a second pass is allowed, with a `--pass` name of its own', ALREADY_READ)


def claim(commit, told):
    """Records the start, so that the batch is not read twice: looked at and written under one lock, and created exclusively."""
    path = record_path(commit)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(os.path.join(os.path.dirname(path), '.lock'), 'a', encoding='utf-8') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        refuse_a_second_pass(commit)
        with contextlib.suppress(FileNotFoundError): os.remove(path)
        with open(path, 'x', encoding='utf-8') as f: json.dump({**told, 'pid': os.getpid(), 'startedAt': reading_turn.started_at(os.getpid())}, f)


def may_start():
    """(the last full pass, the batch, the HEAD it ends at), or why no pass may start now."""
    last = last_full()
    head = git('rev-parse', 'HEAD').strip()
    if not is_ancestor(last['commit'], head): raise Refused(f"the last full pass was read at {last['commit'][:10]}, which is no ancestor of HEAD")
    batch = pulls_between(last['commit'], head)
    if not any(pull.moves for pull in batch): raise Refused(f"the batch since {last['commit'][:10]} is empty: nothing merged can move a figure", EMPTY)
    refuse_a_second_pass(last['commit'])
    if git('status', '--porcelain').strip(): raise Refused('the tree has uncommitted changes')
    if head != git('rev-parse', 'origin/main').strip(): raise Refused('HEAD is not origin/main: the batch is what was merged, and the pass reads the working tree')
    held = running()
    if held: raise Refused(held, BUSY)
    return last, batch, head


# ---- two passes

def linux_figures(out_dir):
    path = os.path.join(out_dir, 'dev-figure.json')
    try: return {r['build']: r for r in loop.load(path)['readings'] if r['reading'] == loop.LINUX}
    except (OSError, ValueError, KeyError, TypeError) as e: raise Refused(f'the figure of the pass cannot be read ({path}): {e!r}') from None


def table(out_dir):
    try: return mg.read_table(out_dir)
    except (OSError, ValueError, KeyError) as e: raise Refused(f'the table of units cannot be read ({mg.table_of(out_dir)}): {e!r}') from None


def pass_told(out_dir):
    told = only_pages.load_if_there(os.path.join(out_dir, 'pass.json'))
    if not commit_of(told.get('commit')): raise Refused(f'{out_dir}/pass.json names no commit: the batch between the passes cannot be told')
    return {'out': out_dir, 'pass': told.get('pass') or os.path.basename(out_dir), 'commit': commit_of(told['commit']), 'readings': told.get('readings')}


def changes(before, now):
    """(lost, won, not comparable): {unit key: [builds]}, {unit key: [builds]} and {build: n}."""
    lost, won, apart = collections.defaultdict(list), collections.defaultdict(list), collections.Counter()
    builds = mg.newest_first({*before[1], *now[1]})
    for key in {*before[0], *now[0]}:
        for build in builds:
            was, row = before[0].get(key, {}).get(build), now[0].get(key, {}).get(build)
            if not was and not row: continue
            if not was or not row or was['fleet_text_1'] != row['fleet_text_1']: apart[build] += 1
            elif (was['verdict'], row['verdict']) == ('agree', 'miss'): lost[key].append(build)
            elif (was['verdict'], row['verdict']) == ('miss', 'agree'): won[key].append(build)
    return dict(lost), dict(won), dict(apart)


def changed_units(changed, table_of_miss, before_table, batch):
    """The lost (or won) units, those of every build first, each with its miss group and what the batch says of it. `table_of_miss`: the pass in which it is a miss."""
    units, builds = table_of_miss
    found = []
    for key, of in changed.items():
        rows = {build: units[key][build] for build in of}
        rule, boxes, foresay = mg.ruled(mg.of_row(mg.newest(rows, builds)))
        entry = mg.unit_entry(key, rows, builds, before_table)
        found.append({**entry, 'builds': of, 'onBoth': len(builds) >= 2 and len(of) == len(builds), 'group': f'{mg.direction(boxes, foresay)}/{rule.slug}', 'rule': rule.slug, 'pull': pull_line(entry, rule, batch)})
    return sorted(found, key=lambda unit: (not unit['onBoth'], mg.order_of(unit)))


# ---- the open tickets

class Ticket(typing.NamedTuple):
    key: str
    title: str
    everything: str      # its title and text
    units: set


def open_tickets(path):
    return [Ticket(t['key'], t['title'], f"{t['title']}\n{t['text']}", mg.named_units(f"{t['title']}\n{t['text']}")) for t in mg.read_tickets(path)]


def covers(ticket, unit):
    if (unit['port'], unit['channel'], unit['i']) in ticket.units: return True
    return holds_port(ticket.title, unit['port']) and not any(port == unit['port'] for port, _, _ in ticket.units)


def covered_by(tickets, unit): return [t.key for t in tickets if covers(t, unit)]


def group_entry(group, tickets):
    units = [{**unit, 'coveredBy': covered_by(tickets, unit)} for unit in group['units']]
    free = [u for u in units if not u['coveredBy']]
    by = collections.Counter(key for u in units for key in u['coveredBy'])
    mentions = sorted(t.key for t in tickets if t.key not in by and any(holds_port(t.everything, u['port']) for u in free))
    line = re.compile(rf"^[\s>*-]*Miss group: `?{re.escape(group['id'])}`?\s*$", re.MULTILINE)
    return {**{k: group[k] for k in ('id', 'rule', 'sentence', 'fixes')}, 'units': units, 'covered': len(units) - len(free), 'by': dict(by),
            'holdsLine': sorted(t.key for t in tickets if line.search(t.everything)), 'alsoMentions': mentions}


# ---- the ticket texts

def cut(text):
    if text is None or len(text) <= QUOTE_AT_MOST: return text
    return f'{text[:QUOTE_AT_MOST]} [cut: {len(text)} letters in all]'


def page_of(unit): return unit['port'] or unit['address']


def records_of(unit):
    """(where the fleet's records of the unit's page are, their names), for each place that holds one: a record `host-records.json` names is the host's file, else a member of the round's archive."""
    folder = os.path.join(REPOSITORY, 'middleware', 'results', unit['round'])
    jobs = only_pages.load_if_there(os.path.join(folder, records.JOBS)).get('jobs', [])
    names = next((job['names'][unit['address']] for job in reversed(jobs) if unit['address'] in job.get('names', {})), {})
    held = only_pages.load_if_there(os.path.join(folder, records.HOST_RECORDS))
    found = collections.defaultdict(list)
    for _, name in sorted(names.items()):
        where = f"In {records.host_path(held['folder'], '')}" if name in held.get('records', {}) else f"Members of middleware/results/{unit['round']}/{records.ARCHIVE}"
        found[where].append(name)
    return found or {f"middleware/results/{unit['round']}/{records.JOBS} names no record of": []}


def captures_lines(units):
    """Each place once, its pages' records under it."""
    places = collections.defaultdict(dict)
    for unit in units:
        for where, names in records_of(unit).items(): places[where][page_of(unit)] = names
    return [line for where, pages in places.items() for line in (f'{where}:', *(f"- {page}: {', '.join(names)}" if names else f'- {page}' for page, names in pages.items()))]


def fixes_lines(fixes):
    if not fixes: return mg.fix_lines(fixes)
    more = [f'({len(fixes[key]) - FIXES_AT_MOST} more {what} are not listed)' for key, what in (('commits', 'commits'), ('files', 'files')) if len(fixes[key]) > FIXES_AT_MOST]
    return [*mg.fix_lines({key: fixes[key][:FIXES_AT_MOST] for key in ('commits', 'files')}), *more]


def unit_block(unit, lost):
    shown = {**unit, 'boxes': cut(unit['boxes']), 'foresay': cut(unit['foresay']), 'foresay_by_build': {build: cut(said) for build, said in unit['foresay_by_build'].items()}}
    lines = mg.unit_lines(shown)
    if not lost: return lines
    agreed = [line for line in lines if not line.startswith('  - in the pass before:')]      # every one of them agreed: the text says so once
    return [*agreed, f"  - miss group: {unit['group']}; pull request in the batch: {unit['pull']}{'' if unit['onBoth'] else '; lost ' + VARIES}"]


class Draft(typing.NamedTuple):
    title: str
    priority: str
    units: list          # what the text is to hold
    problem: typing.Callable      # of the units kept: the lines of `## Problem`
    fixes: list          # the lines of `## Earlier fixes of this symptom`
    lost: bool


def description(draft, units, too_long, passes):
    ports = ','.join(str(port) for port in sorted({u['port'] for u in units if u['port']}))
    without = sum(not u['port'] for u in units)
    pages = dict.fromkeys(page_of(u) for u in units)
    ids = sorted({u['group'] for u in units})
    rules = [f'- Read only the failing pages and the guard pages: `middleware/agreement/dev_loop.sh <out> --only {ports}`. No full pass.', mg.COMPARE_ON_PAGES.format(ports=ports)] if ports else []
    if without: rules.append(f'- {without} of the units are on pages with no port of the saved set, which `--only` does not take: read only them. No full pass.')
    now = passes['now']
    return '\n'.join([
        *(f'Miss group: {group}' for group in ids), '',
        '## Problem', '', *draft.problem(units),
        *([f'{too_long} more units are left out of this text for its length.'] if too_long else []), '',
        '## Units', '', *(line for unit in units for line in unit_block(unit, draft.lost)), '',
        '## Raw captures to read first', '',
        *captures_lines(units),
        f"- Foresay's own reading of the pass: {now['readings'] or 'not named in pass.json'}",
        f"- the table of units: {mg.table_of(now['out'])}", '',
        '## Earlier fixes of this symptom', '', *draft.fixes, '',
        '## Rules', '',
        "- Read the raw captures and NVDA's source for the rule before you name a cause.", *rules,
        '- A unit where the boxes saw a different page is not fixed by a rule: say so in the closing note.',
        '- A rule gets a unit test that fails without it.', '',
        '## Done when', '',
        f"On the failing pages only ({', '.join(str(page) for page in pages)}), each unit above agrees on both builds, or the closing note says why it cannot.", '',
        '## Time budget', '', '3 hours.', ''])


def fitted(draft, passes):
    """(the text, the units it holds). Whole pages go first, those of fewest units; then units of the one page left."""
    units = list(draft.units)
    while True:
        text = description(draft, units, len(draft.units) - len(units), passes)
        if len(text) <= LETTERS_AT_MOST or len(units) == 1: return text[:LETTERS_AT_MOST], units
        pages = collections.Counter(page_of(u) for u in units)
        if len(pages) > 1:
            fewest = min(reversed(list(pages)), key=pages.get)
            units = [u for u in units if page_of(u) != fewest]
        else: units = units[:-1]


def lost_draft(lost, fixes):
    free = [u for u in lost if not u['coveredBy']]
    if not free: return None
    covered = len(lost) - len(free)

    def problem(units):
        return [f'{len(units)} units agreed with the fleet in the pass before and miss now. They are listed by symptom (miss group): no cause is established. The pull request beside a unit is a pointer, not the cause.',
                *([f'{covered} more units were lost and are on an open ticket already, so they are left out.'] if covered else [])]

    lines = [f"- {rule}: {', '.join(c['ticket'] or c['sha'] for c in fixes[rule]['commits'][:FIXES_AT_MOST])}" for rule in sorted({u['rule'] for u in free}) if fixes.get(rule)]
    return Draft(f'fix(middleware): {len(free)} units that agreed in the pass before miss now', 'high', free, problem, lines or [mg.NOTHING_NAMED], True)


def group_draft(group, taken):
    """The text of a group's units that no open ticket covers and the lost units' text does not hold, or None."""
    free = [u for u in group['units'] if not u['coveredBy'] and mg.key_of(u) not in taken]
    if not free: return None
    with_lost = sum(not u['coveredBy'] and mg.key_of(u) in taken for u in group['units'])
    why = []
    if group['covered']: why.append(f"{group['covered']} are on open tickets ({', '.join(f'{key}: {n}' for key, n in group['by'].items())})")
    if with_lost: why.append(f'{with_lost} are in the text of the lost units')

    def problem(units):
        return [f"In {len(units)} units {group['sentence']}. The grouping is by symptom: no cause is established, and there may be more than one.",
                f"The group holds {len(group['units'])} units." + (f" Left out: {'; '.join(why)}." if why else '')]

    units = [{**u, 'group': group['id']} for u in free]
    return Draft(f"fix(middleware): {group['sentence']} ({len(group['units'])} units in the group)", 'medium', units, problem, fixes_lines(group['fixes']), False)


def ticket_texts(lost, groups, passes):
    """(the arguments of `file_ticket`, at most four, and what was left out). A unit the first text leaves out for its length stays in its group."""
    fixes = {rule.slug: mg.earlier_fixes(rule.fixes, REPOSITORY) for rule in mg.RULES if rule.slug in {u['rule'] for u in lost}}
    first = lost_draft(lost, fixes)
    texts = [(first, *fitted(first, passes))] if first else []
    taken = {mg.key_of(u) for _, _, kept in texts for u in kept}
    drafts = [d for d in (group_draft(group, taken) for group in groups) if d]
    texts += [(draft, *fitted(draft, passes)) for draft in drafts[:TICKETS_AT_MOST - len(texts)]]
    tickets, left = [], []
    for draft, text, kept in texts:
        tickets.append({'title': draft.title[:TITLE_AT_MOST], 'description': text, 'priority': draft.priority, 'repo': 'announcement-emulator'})
        if len(kept) < len(draft.units): left.append(f'{len(draft.units) - len(kept)} units left out of "{draft.title}" for its length')
    for draft in drafts[len(texts) - bool(first):]: left.append(f"no text, past the {TICKETS_AT_MOST}: {draft.units[0]['group']} ({len(draft.units)} units on no open ticket)")
    left.extend(f"no text, every unit on an open ticket: {g['id']} ({g['covered']} units)" for g in groups if g['covered'] == len(g['units']))
    return tickets, left


# ---- the report

def coverage(figure):
    if not figure: return 'not read'
    units, every = figure['units'], figure.get('allUnits')
    share = f'coverage {units} of {every} = {loop.rate(units, every):.1f}%' if every else 'coverage not told'
    return f"{figure['rate']:.2f}% ({figure['agreed']} of {units}; {share})"


def by_page(units):
    pages = collections.defaultdict(list)
    for unit in units: pages[page_of(unit)].append(unit)
    return [line for page, found in sorted(pages.items(), key=lambda p: str(p[0])) for line in (f'- {page}', *(f"  - {u['channel']} {u['i']} on {', '.join(u['builds'])}: {u['group']}; pull request: {u['pull']}" for u in found))]


def changed_section(title, units):
    both, one = [u for u in units if u['onBoth']], [u for u in units if not u['onBoth']]
    return [f'## Units {title}', '', f'On both builds: {len(both)}.', '', *by_page(both), '',
            f'On one build: {len(one)} ({title} {VARIES}).', '', *by_page(one), '']


def group_line(group):
    told = [f"{group['covered']} of {len(group['units'])} on an open ticket" + (f" ({', '.join(f'{key}: {n}' for key, n in group['by'].items())})" if group['by'] else '')]
    if group['holdsLine']: told.append(f"`Miss group:` line in {', '.join(group['holdsLine'])}")
    if group['alsoMentions']: told.append(f"also mentions the page: {', '.join(group['alsoMentions'])}")
    return f"- {group['id']}: {len(group['units'])} units ({group['sentence']}); {'; '.join(told)}"


def report_text(found):
    before, now = found['passes']['before'], found['passes']['now']
    lines = ['# The next batch', '', f"Before: pass {before['pass']}, commit {before['commit'][:10]}, {before['out']}", f"Now: pass {now['pass']}, commit {now['commit'][:10]}, {now['out']}", '',
             '## Figures (development, on seen pages)', '']
    for build, told in found['figures'].items(): lines.append(f"- {build}: before {coverage(told['before'])}; now {coverage(told['now'])}")
    lines += ['', '## The batch', '', *(f"- {p['name']} {p['title']}" for p in found['batch'] if p['moves'])]
    still = [p['name'] for p in found['batch'] if not p['moves']]
    if still: lines.append(f"Changed only what cannot move a figure: {', '.join(still)}")
    lines += ['', *changed_section('lost', found['lost']), *changed_section('won', found['won']),
              'Not comparable (the fleet text changed, or the unit is in one pass only): ' + (', '.join(f'{n} on {build}' for build, n in found['notComparable'].items()) or 'none') + '.', '',
              f"## Groups of misses on both builds ({sum(len(g['units']) for g in found['groups'])} units in {len(found['groups'])} groups)", '', *map(group_line, found['groups']), '',
              f"## Ticket texts ({len(found['tickets'])})", '']
    for ticket in found['tickets']: lines += [f"### {ticket['title']}", '', f"priority: {ticket['priority']}; repo: {ticket['repo']}", '', ticket['description']]
    lines += ['## Left out', '', f"- {found['missedOnOne']} units missed on one build are in no group.", *(f'- {line}' for line in found['leftOut'])]
    return '\n'.join(lines) + '\n'


def report(out_dir, before_dir, tickets_file, to=None):
    """Writes next-batch.md and next-batch.json and returns what they hold."""
    out_dir, before_dir = os.path.abspath(out_dir), os.path.abspath(before_dir)
    if os.path.realpath(out_dir) == os.path.realpath(before_dir): raise Refused(f'{out_dir} is the pass before itself')
    tickets = open_tickets(tickets_file)
    passes = {'before': pass_told(before_dir), 'now': pass_told(out_dir)}
    before, now = table(before_dir), table(out_dir)
    figures = {'before': linux_figures(before_dir), 'now': linux_figures(out_dir)}
    pulls = pulls_between(passes['before']['commit'], passes['now']['commit'])
    batch = [said_by(pull) for pull in pulls if pull.moves]
    lost, won, apart = changes(before, now)
    lost = [{**u, 'coveredBy': covered_by(tickets, u)} for u in changed_units(lost, now, before, batch)]
    won = changed_units(won, before, None, batch)
    grouped = mg.found_in(out_dir, before_dir, repository=REPOSITORY)
    groups = [group_entry(group, tickets) for group in grouped['groups']]
    texts, left = ticket_texts(lost, groups, passes)
    found = {'passes': passes, 'figures': {build: {side: figures[side].get(build) and {k: figures[side][build].get(k) for k in ('rate', 'agreed', 'units', 'allUnits')} for side in ('before', 'now')}
                                           for build in mg.newest_first({*figures['before'], *figures['now']})},
             'batch': [{'name': p.name, 'number': p.number, 'title': p.title, 'moves': p.moves} for p in pulls], 'lost': lost, 'won': won, 'notComparable': apart,
             'groups': groups, 'missedOnOne': grouped['counts']['one'], 'tickets': texts, 'leftOut': left}
    into = os.path.abspath(to or out_dir)
    os.makedirs(into, exist_ok=True)
    with open(os.path.join(into, 'next-batch.md'), 'w', encoding='utf-8') as f: f.write(report_text(found))
    with open(os.path.join(into, 'next-batch.json'), 'w', encoding='utf-8') as f: json.dump(found, f, ensure_ascii=False, indent=1)
    print(f"next batch: {len(lost)} units lost, {len(won)} won, {grouped['counts']['both']} missed on both builds in {len(groups)} groups, {len(texts)} ticket texts: {os.path.join(into, 'next-batch.md')}")
    return found


# ---- the commands

def keep_before(before, out_dir):
    """A copy under the out dir of what the report reads of the pass before: the tidy that ends the next pass may remove that pass."""
    kept = os.path.join(out_dir, 'before')
    for name in KEPT_BEFORE:
        os.makedirs(os.path.dirname(os.path.join(kept, name)), exist_ok=True)
        shutil.copyfile(os.path.join(before, name), os.path.join(kept, name))
    return kept


def batch_lines(last, batch):
    moving = [p for p in batch if p.moves]
    still = [p.name for p in batch if not p.moves]
    return [f"the batch since {last['commit'][:10]} (pass {last.get('pass') or 'unnamed'}): {len(moving)} merged that can move a figure", *(f'  {p.name} {p.title}' for p in moving),
            *([f"  and, changing only what cannot: {', '.join(still)}"] if still else [])]


def start(out_dir, tickets_file, name=None, wait=1800):
    out_dir, tickets_file = os.path.abspath(out_dir), os.path.abspath(tickets_file)
    open_tickets(tickets_file)      # a list that cannot be read is told before the pass, not after it
    last, batch, head = may_start()
    before = last['out']
    if os.path.realpath(before) == os.path.realpath(out_dir): raise Refused(f'{out_dir} is the pass before itself: give an out dir of its own')
    table(before); linux_figures(before); pass_told(before)      # and so is a pass before that cannot be compared with
    name = name or f'batch-{head[:8]}'
    claim(last['commit'], {'range': f"{last['commit']}..{head}", 'out': out_dir, 'home': os.path.abspath(loop.loop_home()), 'pass': name})
    for stale in ('next-batch.md', 'next-batch.json'):      # an earlier run's must not stand for this one
        with contextlib.suppress(FileNotFoundError): os.remove(os.path.join(out_dir, stale))
    kept = keep_before(before, out_dir)
    why = 'after a named batch: pull requests ' + ', '.join(p.name for p in batch if p.moves)
    print('\n'.join(batch_lines(last, batch)), flush=True)
    status = subprocess.run(['sh', DEV_LOOP, out_dir, '--full', why, '--pass', name, '--tickets', tickets_file, '--since', last['commit'], '--wait', str(wait)]).returncode
    if status:
        print(f'next_batch.py: the pass ended with {status}: no report is written', file=sys.stderr)
        return status
    report(out_dir, kept, tickets_file)
    return 0


def command_line():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    sub.add_parser('batch')
    s = sub.add_parser('start'); s.add_argument('out'); s.add_argument('--tickets', required=True); s.add_argument('--pass', dest='name'); s.add_argument('--wait', type=int, default=1800)
    r = sub.add_parser('report'); r.add_argument('out'); r.add_argument('--before', required=True); r.add_argument('--tickets', required=True); r.add_argument('--to')
    return ap


def main(argv):
    a = command_line().parse_args(argv)
    try:
        if a.command == 'start': return start(a.out, a.tickets, a.name, a.wait)
        if a.command == 'report': report(a.out, a.before, a.tickets, a.to)
        else: print('\n'.join([*batch_lines(*may_start()[:2]), 'a full pass may start now']))
    except Refused as e:
        print(f'next_batch.py: {e}', file=sys.stderr)
        return e.status
    except (mg.Refused, OSError, ValueError) as e:
        print(f'next_batch.py: {e}', file=sys.stderr)
        return FAILED
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
