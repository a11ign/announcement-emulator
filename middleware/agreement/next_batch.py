"""A11-1015: from a merged batch of fixes to the next tickets, in one command (results/dev-loop/README.md says how a run uses it).

    python3 next_batch.py batch                                                              the batch, and whether a full pass may start now. Starts nothing
    python3 next_batch.py start  <out dir> --tickets <file> [--pass <name>] [--wait <s>] [--exam <name>]     the checks, one full pass (dev_loop.sh --full), then the report
    python3 next_batch.py report <out dir> --before <out dir> --tickets <file> [--to <dir>] [--exam <name>]  the report alone, on passes already read
    python3 next_batch.py guards <construct>                                                                 the pages of the last full pass that hold what a change touches (construct_pages.py, A11-1093)

It ends with 3 where the batch is empty, 4 where a full pass or an exam runs or waits, 5 where a pass for this batch was already read, 2 where anything else is wrong, and `start` with the status of a pass that failed.
The report is next-batch.md and next-batch.json: the figures and their coverage beside the last exam's (--exam, a folder under middleware/results; without it, the exam of the highest number), the units lost and won,
the misses of the pass and the exam by NVDA's rule (nvda_rules.py) against the open tickets (--tickets, the file miss_groups.py takes) and at most four ticket texts, one a rule. It files nothing, publishes nothing, touches no box, changes no pin and starts no exam. Both files quote third parties' pages, so they stay on the host (ADR 0047): the command prints counts and paths only."""
import argparse, collections, contextlib, fcntl, glob, json, os, re, shutil, subprocess, sys, typing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop as loop            # noqa: E402
import miss_groups as mg           # noqa: E402
import nvda_rules as rules         # noqa: E402
import only_pages                  # noqa: E402
from production_exam import EXAM_ARCHIVE      # noqa: E402
import reading_turn                # noqa: E402
import round2_records as records   # noqa: E402
import snapshot_homes              # noqa: E402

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
LEVELS = ('names this unit', 'changed this rule', 'names this page')      # strongest first
NOT_TOLD = 'not told'
EXAM = re.compile(r'production-exam-(\d+)')      # a name with a suffix (`production-exam-4-a11-765`) is no exam of its own
EXAM_HOMES = os.path.join('.local', 'share', 'a11ign')      # under HOME, one folder an exam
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
    rules: set           # of the `Rule:` lines of its `fix(` commits
    tickets: set         # the keys its title and its `fix(` commits name
    added: str


def said_by(pull):
    lines = [line[1:] for line in git('diff', '--no-renames', f'{pull.sha}^1', pull.sha).split('\n') if line.startswith('+') and not line.startswith('+++ ')]
    units = set().union(*(mg.named_units(line) for line in lines if re.search(r'\d{5}', line)))
    messages = git('log', '--no-merges', '--format=%x01%B', f'{pull.sha}^1..{pull.sha}').split('\x01')[1:]      # of a squashed one, its own
    fixes = [message for message in messages if message.startswith('fix(')]
    named = set().union(*map(rules.named_in, fixes))
    tickets = set().union(rules.keys_in(pull.title), *(rules.keys_in(message.partition('\n')[0]) for message in fixes))
    return Said(pull, units, named, tickets, '\n'.join(lines))


def holds_port(text, port): return bool(port) and re.search(rf'(?<!\d){port}(?!\d)', text) is not None


def pull_line(unit, rule, batch):
    """The strongest thing the batch says of the unit. It is a pointer, never the cause."""
    tests = (lambda s: (unit['port'], unit['channel'], unit['i']) in s.units,
             lambda s: rule in s.rules or not s.tickets.isdisjoint(rules.HISTORY.get(rule, ())),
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
    alone = reading_turn.read_alone()      # A11-1197: slot 1 held shared, the oldest holder may be a few pages with a full pass behind it
    return f'a full pass or an exam holds {lock}: {alone[1]}' if alone else None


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


def is_a_few_pages(pid): return reading_turn.is_few(reading_turn.read(f'{reading_turn.PROC}/{pid}/cmdline').split('\0'))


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


def rule_or_none_known(row): return rules.rule_of(row) or rules.NO_RULE


def changed_units(changed, table_of_miss, before_table, batch):
    """The lost (or won) units, those of every build first, each with its rule and what the batch says of it. `table_of_miss`: the pass in which it is a miss."""
    units, builds = table_of_miss
    found = []
    for key, of in changed.items():
        rows = {build: units[key][build] for build in of}
        rule = rule_or_none_known(mg.newest(rows, builds))
        entry = mg.unit_entry(key, rows, builds, before_table)
        found.append({**entry, 'builds': of, 'onBoth': len(builds) >= 2 and len(of) == len(builds), 'rule': rule, 'pull': pull_line(entry, rule, batch)})
    return sorted(found, key=lambda unit: (not unit['onBoth'], mg.order_of(unit)))


# ---- the last exam

def results_of(name, *path): return os.path.join(REPOSITORY, 'middleware', 'results', name, *path)


def rates_of(name):
    """{build: the file of its committed Linux figure}."""
    found = glob.glob(os.path.join(glob.escape(results_of(name)), 'held-out', '*', loop.LINUX, 'rates.json'))
    return {path.split(os.sep)[-3]: path for path in found}


def exam_name(named, builds):
    """The exam `named`, or the one of the highest number with a figure for each of `builds`, or None where there is none."""
    if named:
        if os.path.basename(named) != named or not rates_of(named): raise Refused(f'no exam {named}: no held-out/<build>/{loop.LINUX}/rates.json under {results_of(named)}')
        return named
    exams = [(int(match[1]), name) for name in os.listdir(results_of('.')) if (match := EXAM.fullmatch(name))] if os.path.isdir(results_of('.')) else []
    return next((name for _, name in sorted(exams, reverse=True) if set(builds) <= set(rates_of(name))), None)


def exam_figure(path, coverage_of_build):
    try:
        headline = loop.load(path)['headline']
        return {'rate': loop.rate(headline['agreed'], headline['units']), 'agreed': headline['agreed'], 'units': headline['units'], 'allUnits': coverage_of_build.get('all')}
    except (OSError, ValueError, KeyError, TypeError): return None


def exam_home(name): return os.path.join(os.path.expanduser('~'), EXAM_HOMES, name)


def units_of_exam(units, exam): return [u for u in units if exam and u['source'] == exam.name]


def exam_table(name, seen):
    """(the exam's table of units, its round renamed to the exam, without the pages of the pass in `seen`; None), or (None, why it cannot be read)."""
    folder = exam_home(name)
    try: units, builds = mg.read_table(folder)
    except (OSError, ValueError, KeyError) as e: return None, f'the table of units of {name} cannot be read on this host ({mg.table_of(folder)}: {type(e).__name__}): the counts are of the pass alone'
    renamed = {(name, *key[1:]): {build: {**row, 'round': name} for build, row in rows.items()} for key, rows in units.items() if key[1] not in seen}
    return (renamed, builds), None


class Exam(typing.NamedTuple):
    name: str
    commit: str          # of Foresay as the exam read it
    figures: dict        # {build: figure or None}
    table: typing.Optional[tuple]
    unread: typing.Optional[str]


def read_exam(name, seen):
    if not name: return None
    covered = only_pages.load_if_there(results_of(name, 'coverage.json')).get('readings', {})
    commit = only_pages.load_if_there(results_of(name, 'freeze-readings.json')).get('foresayCommit')
    figures = {build: exam_figure(path, covered.get(build, {})) for build, path in rates_of(name).items()}
    return Exam(name, commit[:10] if commit else 'a commit that is not told', figures, *exam_table(name, seen))


def as_foresay_was(exam): return f"The units of {exam.name} are as Foresay was at `{exam.commit}`; a unit may be fixed since."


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


# ---- the misses by rule

def missed_by_rule(table_of_source, source, before):
    """(rule, unit) for each rule a missed unit falls on: each (unit, build) that is in the figure and missed is placed by its own row."""
    units, builds = table_of_source
    for key, rows in units.items():
        placed = collections.defaultdict(list)
        for build in builds:
            row = rows.get(build)
            if row and row['in_figure'] and row['verdict'] != 'agree': placed[rule_or_none_known(row)].append(build)
        missed = sum(map(len, placed.values()))
        for rule, of in placed.items():
            entry = mg.unit_entry(key, {build: rows[build] for build in of}, builds, before)
            yield rule, {**entry, 'builds': of, 'onEvery': missed == len(builds), 'source': source}


def says_rule(text, rule):
    """Whether a text that has no `Rule:` line seems to be about the rule: an id of one word only in backticks, since it is also a word of speech."""
    if rule == rules.NO_RULE: return False
    said = rf"(?<![\w-]){rule.replace('-', '[- ]')}(?![\w-])" if '-' in rule else f'`{rule}`'
    return re.search(said, text, re.IGNORECASE) is not None


def agreed_before(unit, rule, lost, batch):
    """The builds of the unit that agreed in the pass before, with what the batch says of it, or None. `lost`: {(unit key, build)}."""
    builds = [build for build in unit['builds'] if (mg.key_of(unit), build) in lost]
    return {'builds': builds, 'pull': pull_line(unit, rule, batch)} if builds else None


def rule_entry(rule, units, tickets, earlier, lost, batch):
    units = sorted(({**u, 'coveredBy': covered_by(tickets, u), 'lost': agreed_before(u, rule, lost, batch)} for u in units), key=lambda u: (not u['onEvery'], mg.order_of(u)))
    line = re.compile(rf"^[\s>*-]*Rule: `?{re.escape(rule)}`?[ \t]*$", re.MULTILINE)
    holds = sorted(t.key for t in tickets if line.search(t.everything))
    return {'id': rule, 'units': units, 'earlier': earlier.get(rule, []), 'by': dict(collections.Counter(key for u in units for key in u['coveredBy'])),
            'covered': sum(bool(u['coveredBy']) for u in units), 'holdsLine': holds, 'mayBeAbout': sorted(t.key for t in tickets if t.key not in holds and says_rule(t.everything, rule))}


def distinct(units): return len({mg.key_of(u) for u in units})


def rule_order(entry):
    """Rules fixed before first, then the most units; `no rule known` last."""
    return entry['id'] == rules.NO_RULE, not entry['earlier'], -distinct(entry['units']), entry['id']


def rules_missed(sources, tickets, earlier, lost, batch):
    """The entries of the rules that hold a miss, in order. `sources`: (table, name, the table before it)."""
    by_rule = collections.defaultdict(list)
    for table_of_source, source, before in sources:
        for rule, unit in missed_by_rule(table_of_source, source, before): by_rule[rule].append(unit)
    return sorted((rule_entry(rule, units, tickets, earlier, lost, batch) for rule, units in by_rule.items()), key=rule_order)


def pages_of(units): return len({page_of(u) for u in units})


def counted(units): return f'{len(units)} on {pages_of(units)}' if units else '0'


def counts_of(units, columns):
    """{(source, build): the units missed there}."""
    return {(source, build): [u for u in units if u['source'] == source and build in u['builds']] for source, build in columns}


# ---- the ticket texts

def cut(text):
    if text is None or len(text) <= QUOTE_AT_MOST: return text
    return f'{text[:QUOTE_AT_MOST]} [cut: {len(text)} letters in all]'


def page_of(unit): return unit['port'] or unit['address']


def listed_round(name):
    """The Round of rounds.txt whose folder is named `name`, or None where none is, or the file is not there."""
    path = os.path.join(REPOSITORY, SCORED_ROUNDS)
    if not os.path.exists(path): return None
    return next((found for found in snapshot_homes.rounds(path) if os.path.basename(found.dir) == name), None)


def records_of(unit):
    """(where the fleet's records of the unit's page are, their names), for each place that holds one: a record `host-records.json` names is the host's file, else a member of the round's archive."""
    folder = os.path.join(REPOSITORY, 'middleware', 'results', unit['round'])
    jobs_file, jobs_named, archive = os.path.join(folder, records.JOBS), f"middleware/results/{unit['round']}/{records.JOBS}", f"middleware/results/{unit['round']}/{records.ARCHIVE}"
    round_ = listed_round(unit['round'])
    if round_ and round_.kept:      # A11-1238: its archive is on the host, and its job notes where the repository has none
        kept = os.path.join(snapshot_homes.shared_folder(), round_.kept)
        archive = os.path.join(kept, records.ARCHIVE)
        if not os.path.exists(jobs_file): jobs_file = jobs_named = os.path.join(kept, records.JOBS)
    jobs = only_pages.load_if_there(jobs_file).get('jobs', [])
    names = next((job['names'][unit['address']] for job in reversed(jobs) if unit['address'] in job.get('names', {})), {})
    held = only_pages.load_if_there(os.path.join(folder, records.HOST_RECORDS))
    found = collections.defaultdict(list)
    for _, name in sorted(names.items()):
        where = f"In {records.host_path(held['folder'], '')}" if name in held.get('records', {}) else f"Members of {archive}"
        found[where].append(name)
    return found or {f"{jobs_named} names no record of": []}


def captures_lines(units):
    """Each place once, its pages' records under it."""
    places = collections.defaultdict(dict)
    for unit in units:
        for where, names in records_of(unit).items(): places[where][page_of(unit)] = names
    return [line for where, pages in places.items() for line in (f'{where}:', *(f"- {page}: {', '.join(names)}" if names else f'- {page}' for page, names in pages.items()))]


def marks_of(unit):
    """What a text says of a unit beside its reference, in brackets so that `named_units` passes over it."""
    marks = [] if unit['onEvery'] else [f"missed on {', '.join(unit['builds'])} only"]
    lost = unit['lost']
    if lost:
        which = '' if lost['builds'] == unit['builds'] else f" on {', '.join(lost['builds'])}"
        marks.append(f'agreed in the pass before{which}' + ('' if lost['pull'] == NOT_TOLD else f"; {lost['pull']}"))
    if unit['coveredBy']: marks.append(f"on {', '.join(unit['coveredBy'])}")
    return '; '.join(marks)


def in_runs(indexes):
    """`0, 2-5`: three or more that follow one another are a range, which `mg.named_units` reads."""
    runs = []
    for i in sorted(indexes):
        if runs and i == runs[-1][-1] + 1: runs[-1].append(i)
        else: runs.append([i])
    return ', '.join(f'{run[0]}-{run[-1]}' if len(run) > 2 else ', '.join(map(str, run)) for run in runs)


def reference_lines(units, exam):
    """Every unit by reference, a line a page, in the form `mg.named_units` reads."""
    pages = collections.defaultdict(lambda: collections.defaultdict(list))
    for unit in units: pages[page_of(unit), unit['source']][unit['channel'], marks_of(unit)].append(unit['i'])
    lines = []
    for (page, source), groups in pages.items():
        named = ', '.join(f"{channel} {in_runs(indexes)}" + (f' ({marks})' if marks else '') for (channel, marks), indexes in groups.items())
        lines.append(f'- {page} {named}' + (f' (of {source})' if exam and source == exam.name else ''))
    return lines


def word_lines(unit):
    shown = {**unit, 'boxes': cut(unit['boxes']), 'foresay': cut(unit['foresay']), 'foresay_by_build': {build: cut(said) for build, said in unit['foresay_by_build'].items()}}
    return [line for line in mg.unit_lines(shown) if not line.startswith('  - in the pass before:')]      # the references say what was agreed


class Told(typing.NamedTuple):
    """What every text is made of besides its rule."""
    rules: dict          # {id: rules.Rule}
    passes: dict
    exam: typing.Optional[Exam]


def rule_lines(rule, told):
    if rule == rules.NO_RULE:
        return ['## The rule', '', "No row of `middleware/docs/rules.md` decides these units. Find the function in NVDA's or Chromium's source that does, add its row to that table, and make Foresay follow it.", '']
    row = told.rules[rule]
    return ['## The rule', '', row.words, '', f'- NVDA: {row.nvda}', f'- Chromium (159/160): {row.chromium}', f'- Foresay ({row.foresay}): {row.where}', '']


def earlier_lines(entry):
    if not entry['earlier']: return []
    folders = {key: f'middleware/results/dev-loop/{key.lower()}/' for key in entry['earlier']}
    return ['## Earlier tickets', '', *(f'- {key}' + (f': {folder}' if os.path.isdir(os.path.join(REPOSITORY, folder)) else '') for key, folder in folders.items()), '',
            'This rule was fixed before and still misses: **replace** what Foresay does for it, and add no branch. First read why the earlier attempts did not hold.', '']


def problem_lines(entry, told):
    units, exam = entry['units'], told.exam
    columns = dict.fromkeys((u['source'], build) for u in units for build in u['builds'])
    counts = '; '.join(f'{source}, {build}: {counted(found)}' for (source, build), found in counts_of(units, columns).items())
    return ['## Problem', '', f"{distinct(units)} units on {pages_of(units)} pages miss. Units on pages: {counts}.",
            'A unit is placed by its symptom, what differs between the two texts, and not by an established cause: first confirm in the source that this rule decides it. '
            'A unit it does not decide is named in the closing note and gets no special case.',
            *([f'A unit marked as missed on one build only {VARIES[len("on one build: it "):]}.'] if not all(u['onEvery'] for u in units) else []),
            *([as_foresay_was(exam)] if units_of_exam(units, exam) else []), '']


def test_lines(units, exam):
    listed = listed_round(exam.name) if exam else None
    of_exam = [] if listed and listed.snapshots else units_of_exam(units, exam)      # A11-1238: an exam rounds.txt names is read with --only, as any page of the set
    ports = ','.join(str(port) for port in sorted({u['port'] for u in units if u['port'] and u not in of_exam}))
    without = sum(not u['port'] for u in units)
    lines = [f'- Read only the failing pages and the guard pages: `middleware/agreement/dev_loop.sh <out> --only {ports}`.', mg.COMPARE_ON_PAGES.format(ports=ports)] if ports else []
    if of_exam: lines.append(f"- {distinct(of_exam)} of the units are on pages of {exam.name}, which are not in the development set: this line has to be merged into `{SCORED_ROUNDS}` first, and `--only` then reads them: "
                             f"`results/{exam.name} secondary asked snapshots={exam.name} kept={exam.name}/{EXAM_ARCHIVE}`. That folder is the one `production_exam.py pack` makes in the exam's home.")
    if without: lines.append(f'- {without} of the units are on pages with no port of the saved set, which `--only` does not take: read only them.')
    return ['## How to test', '', *lines, '- Make small generated pages that exercise the rule from every side. No full pass.', '- The rule gets a unit test that fails without it.',
            '- A unit where the boxes saw a different page is not fixed by a rule: say so in the closing note.', '- The fix commit carries the `Rule:` line at the head of this text.', '']


def capture_section(units, with_words, told):
    exam, now = told.exam, told.passes['now']
    of_the_pass = [u for u in with_words if u not in units_of_exam(with_words, exam)]
    lines = ['## Raw captures to read first', '', *captures_lines(of_the_pass),
             f"- Foresay's own reading of the pass: {now['readings'] or 'not named in pass.json'}", f"- the table of units: {mg.table_of(now['out'])}"]
    if units_of_exam(units, exam):
        home = exam_home(exam.name)
        lines.append(f"- of {exam.name}, its records and readings under {home}/ and its table of units {mg.table_of(home)}")
    return [*lines, '']


def description(entry, with_words, told):
    units = entry['units']
    without = distinct(units) - distinct(with_words)
    return '\n'.join([
        f"Rule: {entry['id']}", '',
        *problem_lines(entry, told), *rule_lines(entry['id'], told), *earlier_lines(entry),
        '## Units', '', *reference_lines(units, told.exam), '',
        '## Their words', '', *(line for unit in with_words for line in word_lines(unit)),
        *([f'{without} units have no words here, for the length of this text: read them in the table of units.'] if without else []), '',
        *capture_section(units, with_words, told), *test_lines(units, told.exam),
        '## Done when', '',
        'Foresay follows the rule for every page and generated pages cover it; each unit above agrees on both builds, or the closing note says why it cannot; no unit that agrees is lost on the pages read.', '',
        '## Time budget', '', '3 hours.', ''])


def fitted(entry, told):
    """(the text, the units it has words of). Every unit is referenced; only the words are cut for length: whole pages first, those of fewest units, then units of the one page left."""
    units = list(entry['units'])
    while True:
        text = description(entry, units, told)
        if len(text) <= LETTERS_AT_MOST or not units: return text, units
        pages = collections.Counter(page_of(u) for u in units)
        if len(pages) > 1:
            fewest = min(reversed(list(pages)), key=pages.get)
            units = [u for u in units if page_of(u) != fewest]
        else: units = units[:-1]


def title_of(entry):
    units = f"{distinct(entry['units'])} units on {pages_of(entry['units'])} pages"
    if entry['id'] == rules.NO_RULE: return f'fix(middleware): find the rule of {units} that no rule is known for'
    if entry['earlier']: return f"fix(middleware): replace what Foresay does for rule {entry['id']}, which misses {units}"
    return f"fix(middleware): make Foresay follow rule {entry['id']}, which misses {units}"


def wants_text(entry): return not entry['holdsLine'] and entry['covered'] < len(entry['units'])


def chosen(entries):
    """The entries that get a text: in order, `no rule known` always among the four where it wants one."""
    wanting = [e for e in entries if wants_text(e)]
    unknown = [e for e in wanting if e['id'] == rules.NO_RULE]
    return [e for e in wanting if e['id'] != rules.NO_RULE][:TICKETS_AT_MOST - len(unknown)] + unknown


def ticket_texts(entries, told):
    """(the arguments of `file_ticket`, at most four, one a rule, and what was left out)."""
    tickets, left, texts = [], [], chosen(entries)
    for entry in texts:
        text, with_words = fitted(entry, told)
        high = entry['earlier'] or any(u['lost'] for u in entry['units'])
        tickets.append({'title': title_of(entry)[:TITLE_AT_MOST], 'description': text, 'priority': 'high' if high else 'medium', 'repo': 'announcement-emulator'})
        without = distinct(entry['units']) - distinct(with_words)
        if without: left.append(f"{without} units of {entry['id']} are named without their words, for the length of the text")
    for entry in entries:
        if entry in texts: continue
        if wants_text(entry): left.append(f"no text, past the {TICKETS_AT_MOST}: {entry['id']} ({distinct(entry['units'])} units)")
        else: left.append(f"no text, on open tickets ({', '.join(sorted({*entry['holdsLine'], *entry['by']}))}): {entry['id']} ({distinct(entry['units'])} units)")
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
    return [line for page, found in sorted(pages.items(), key=lambda p: str(p[0])) for line in (f'- {page}', *(f"  - {u['channel']} {u['i']} on {', '.join(u['builds'])}: {u['rule']}; pull request: {u['pull']}" for u in found))]


def changed_section(title, units):
    both, one = [u for u in units if u['onBoth']], [u for u in units if not u['onBoth']]
    return [f'## Units {title}', '', f'On both builds: {len(both)}.', '', *by_page(both), '',
            f'On one build: {len(one)} ({title} {VARIES}).', '', *by_page(one), '']


def figure_lines(found):
    exam = found['exam']
    lines = ['## Figures (development, on seen pages; the last exam, on pages it had not seen)', '']
    for build, told in found['figures'].items():
        unseen = f"; on unseen pages ({exam['name']}, Foresay at {exam['commit']}) {coverage(exam['figures'].get(build))}" if exam else ''
        lines.append(f"- {build}: before {coverage(told['before'])}; now {coverage(told['now'])}{unseen}")
    if not exam: return [*lines, '', 'No exam with a committed figure for each build was found: nothing here says how Foresay matches on pages it had not seen.']
    return [*lines, '', exam['unread'][0].upper() + exam['unread'][1:] + '.' if exam['unread'] else exam['asItWas']]


def open_cell(entry):
    said = [f"{entry['covered']} of {len(entry['units'])} on {', '.join(entry['by'])}"] if entry['by'] else []
    if entry['holdsLine']: said.append(f"`Rule:` line in {', '.join(entry['holdsLine'])}")
    if entry['mayBeAbout']: said.append(f"may be about it: {', '.join(entry['mayBeAbout'])}")
    return '; '.join(said) or '-'


def rule_table(entries, columns, told):
    """One line a rule, `no rule known` last, then the totals."""
    def line(*cells): return '| ' + ' | '.join(mg.cell(c) for c in cells) + ' |'
    head = [line('Rule', *(f'{source}, {build}' for source, build in columns), 'Foresay', 'Fixed before by', 'Open tickets'), '|' + ' --- |' * (len(columns) + 4)]
    body = [line(e['id'], *map(counted, counts_of(e['units'], columns).values()), told.rules[e['id']].foresay if e['id'] in told.rules else '-', ', '.join(e['earlier']) or '-', open_cell(e)) for e in entries]
    every = [unit for e in entries for unit in e['units']]
    return [f'## Misses by rule ({distinct(every)} units; units on pages)', '', *head, *body, line('all', *map(counted, counts_of(every, columns).values()), '-', '-', '-')]


def report_text(found, table_lines):
    before, now = found['passes']['before'], found['passes']['now']
    lines = ['# The next batch', '', f"Before: pass {before['pass']}, commit {before['commit'][:10]}, {before['out']}", f"Now: pass {now['pass']}, commit {now['commit'][:10]}, {now['out']}", '',
             *figure_lines(found)]
    lines += ['', '## The batch', '', *(f"- {p['name']} {p['title']}" for p in found['batch'] if p['moves'])]
    still = [p['name'] for p in found['batch'] if not p['moves']]
    if still: lines.append(f"Changed only what cannot move a figure: {', '.join(still)}")
    lines += ['', *changed_section('lost', found['lost']), *changed_section('won', found['won']),
              'Not comparable (the fleet text changed, or the unit is in one pass only): ' + (', '.join(f'{n} on {build}' for build, n in found['notComparable'].items()) or 'none') + '.', '',
              *table_lines, '',
              f"## Ticket texts ({len(found['tickets'])})", '']
    for ticket in found['tickets']: lines += [f"### {ticket['title']}", '', f"priority: {ticket['priority']}; repo: {ticket['repo']}", '', ticket['description']]
    lines += ['## Left out', '', *(f'- {line}' for line in found['leftOut'])]
    return '\n'.join(lines) + '\n'


def rule_json(entry, columns):
    counts = {f'{source}, {build}': {'units': len(found), 'pages': pages_of(found)} for (source, build), found in counts_of(entry['units'], columns).items()}
    return {**entry, 'counts': counts}


def sources_of(passes, before, now, exam):
    """(table, name, the table before it) of the pass, and of the exam where its units could be read."""
    found = [(now, passes['now']['pass'], before)]
    if exam and exam.table: found.append((exam.table, exam.name, None))
    return found


def report(out_dir, before_dir, tickets_file, to=None, exam_named=None):
    """Writes next-batch.md and next-batch.json and returns what they hold."""
    out_dir, before_dir = os.path.abspath(out_dir), os.path.abspath(before_dir)
    if os.path.realpath(out_dir) == os.path.realpath(before_dir): raise Refused(f'{out_dir} is the pass before itself')
    tickets = open_tickets(tickets_file)
    passes = {'before': pass_told(before_dir), 'now': pass_told(out_dir)}
    before, now = table(before_dir), table(out_dir)
    figures = {'before': linux_figures(before_dir), 'now': linux_figures(out_dir)}
    exam = read_exam(exam_name(exam_named, figures['now']), {key[1] for key in now[0]})
    pulls = pulls_between(passes['before']['commit'], passes['now']['commit'])
    batch = [said_by(pull) for pull in pulls if pull.moves]
    lost, won, apart = changes(before, now)
    lost_at = {(key, build) for key, builds in lost.items() for build in builds}
    lost = [{**u, 'coveredBy': covered_by(tickets, u)} for u in changed_units(lost, now, before, batch)]
    won = changed_units(won, before, None, batch)
    sources = sources_of(passes, before, now, exam)
    columns = [(source, build) for (_, builds), source, _ in sources for build in builds]
    entries = rules_missed(sources, tickets, rules.fixed_before(REPOSITORY), lost_at, batch)
    told = Told(rules.read_rules(), passes, exam)
    texts, left = ticket_texts(entries, told)
    found = {'passes': passes, 'figures': {build: {side: figures[side].get(build) and {k: figures[side][build].get(k) for k in ('rate', 'agreed', 'units', 'allUnits')} for side in ('before', 'now')}
                                           for build in mg.newest_first({*figures['before'], *figures['now']})},
             'exam': exam and {'name': exam.name, 'commit': exam.commit, 'figures': exam.figures, 'unread': exam.unread, 'asItWas': as_foresay_was(exam)},
             'batch': [{'name': p.name, 'number': p.number, 'title': p.title, 'moves': p.moves} for p in pulls], 'lost': lost, 'won': won, 'notComparable': apart,
             'rules': [rule_json(e, columns) for e in entries], 'tickets': texts, 'leftOut': left}
    into = os.path.abspath(to or out_dir)
    os.makedirs(into, exist_ok=True)
    with open(os.path.join(into, 'next-batch.md'), 'w', encoding='utf-8') as f: f.write(report_text(found, rule_table(entries, columns, told)))
    with open(os.path.join(into, 'next-batch.json'), 'w', encoding='utf-8') as f: json.dump(found, f, ensure_ascii=False, indent=1)
    missed = distinct([u for e in entries for u in e['units']])
    print(f"next batch: {len(lost)} units lost, {len(won)} won, {missed} missed on {len(entries)} rules, {len(texts)} ticket texts: {os.path.join(into, 'next-batch.md')}")
    if exam and exam.unread: print(f'next_batch.py: {exam.unread}')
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


def start(out_dir, tickets_file, name=None, wait=1800, exam=None):
    out_dir, tickets_file = os.path.abspath(out_dir), os.path.abspath(tickets_file)
    open_tickets(tickets_file)      # a list that cannot be read is told before the pass, not after it
    last, batch, head = may_start()
    before = last['out']
    if os.path.realpath(before) == os.path.realpath(out_dir): raise Refused(f'{out_dir} is the pass before itself: give an out dir of its own')
    table(before); pass_told(before)      # and so is a pass before that cannot be compared with
    exam_name(exam, linux_figures(before))
    rules.read_rules()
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
    report(out_dir, kept, tickets_file, exam_named=exam)
    return 0


def command_line():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    sub.add_parser('batch')
    g = sub.add_parser('guards'); g.add_argument('construct', help='what a change touches; an unknown name lists the known ones')
    s = sub.add_parser('start'); s.add_argument('out'); s.add_argument('--tickets', required=True); s.add_argument('--pass', dest='name'); s.add_argument('--wait', type=int, default=1800); s.add_argument('--exam')
    r = sub.add_parser('report'); r.add_argument('out'); r.add_argument('--before', required=True); r.add_argument('--tickets', required=True); r.add_argument('--to'); r.add_argument('--exam')
    return ap


def main(argv):
    a = command_line().parse_args(argv)
    try:
        if a.command == 'start': return start(a.out, a.tickets, a.name, a.wait, a.exam)
        if a.command == 'report': report(a.out, a.before, a.tickets, a.to, a.exam)
        elif a.command == 'guards':
            import construct_pages      # here: it loads the runtime's modules, which no other command wants
            print('\n'.join(construct_pages.run(a.construct)))
        else: print('\n'.join([*batch_lines(*may_start()[:2]), 'a full pass may start now']))
    except Refused as e:
        print(f'next_batch.py: {e}', file=sys.stderr)
        return e.status
    except (mg.Refused, only_pages.Refused, OSError, ValueError) as e:
        print(f'next_batch.py: {e}', file=sys.stderr)
        return FAILED
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
