"""A11-1000: the misses of a pass grouped by how the two texts differ, each group written as a ticket body. dev_loop.sh --full runs it after the pass's table of units is built (units/README.md).

    python3 miss_groups.py build <out dir> [--before <out dir>] [--tickets <file>]
    python3 miss_groups.py previous          the out dir of the last full pass on this host, or nothing

`build` reads <out dir>/units/units.jsonl (the Linux reading's rows alone) and writes <out dir>/miss-groups.md and miss-groups.json. It takes the units missed on every Chromium build of the table (at least two) and
lists those missed on fewer apart. Under each unit of a saved page stands the command that prints its history (why.py, A11-1137), and not the history: that takes a replay of the page. A group is one row of `RULES`, the first that holds, and a direction: which side says it. It is a grouping by SYMPTOM and names no cause. `--tickets` is a JSON list of
{"key", "title", "text"} of the open tickets: no tracker is asked. The files quote third parties' pages, so they stay on the host (ADR 0047): only the summary at the head of miss-groups.md quotes none."""
import argparse, collections, json, os, re, shlex, subprocess, sys, typing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import only_pages                  # noqa: E402
import tab_stop_causes as causes   # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(HERE))
LINUX = 'devtools-linux'
FILES = ('miss-groups.md', 'miss-groups.json')
BOTH_MISSED, ONE_MISSED = 'missed on both', 'missed on one build'
NOT_GROUPED = 'not-grouped'
NOT_KNOWN = 'not known'
NOTHING_NAMED = 'git names no earlier fix'
NO_TICKETS = 'No list of open tickets was given: nothing is marked.'
COMPARE_ON_PAGES = '- To compare two trees, `middleware/agreement/compare_replays.py <base> --recordings <pass>:{ports}`, and the ports where the change fires; never on a whole pass.'      # A11-1034


class Refused(Exception):
    """What was asked cannot be done: the message says why."""


# ---- who said what. `of_row` is the one reader of the two columns, `sentence` the one place that words the direction

class Difference(typing.NamedTuple):
    boxes: typing.Optional[str]
    foresay: typing.Optional[str]
    boxes_only: tuple      # the words only the boxes say, in the order they say them
    foresay_only: tuple
    same_control: typing.Optional[bool]
    class_: str


def words(text): return [word for word in causes.words(text) if word] if text is not None else []


def only(said, other):
    """The words of `said` that `other` has not as many times."""
    left = collections.Counter(other)
    out = []
    for word in said:
        if left[word]: left[word] -= 1
        else: out.append(word)
    return tuple(out)


def difference(boxes, foresay, same_control=None, class_=''):
    return Difference(boxes, foresay, only(words(boxes), words(foresay)), only(words(foresay), words(boxes)), same_control, class_ or '')


def of_row(row): return difference(boxes=row['fleet_text_1'], foresay=row['foresay_text'], same_control=row['same_control'], class_=row['class'])


def sentence(rule, *, boxes, foresay):
    """`boxes` and `foresay`: whether that side says what the rule names."""
    if boxes and foresay: return f'the boxes say one {rule.noun} and Foresay says another'
    if boxes: return f'the boxes say {rule.says} and Foresay does not'
    if foresay: return f'Foresay says {rule.says} and the boxes do not'
    return 'the boxes and Foresay say the same words'


def direction(boxes, foresay):
    if boxes == foresay: return 'both'
    return 'boxes-only' if boxes else 'foresay-only'


# ---- the rules. A test gives (boxes says it, Foresay says it), or None where it does not hold

def who(d): return bool(d.boxes_only), bool(d.foresay_only)


def no_counterpart(d):
    if d.boxes is None or d.foresay is None: return d.boxes is not None, d.foresay is not None


def other_order(d):
    if not (d.boxes_only or d.foresay_only) and words(d.boxes) != words(d.foresay): return True, True


def same_words(d):
    if not (d.boxes_only or d.foresay_only): return False, False


def phrase(said):
    """The phrase is the whole difference."""
    def test(d):
        if d.boxes_only + d.foresay_only == (said,): return who(d)
    return test


def language(d):
    if d.class_.startswith('language'): return who(d)


LANDMARK = re.compile(r'(^|\s)landmark$')


def with_names(said, extra):
    """Whether the words `extra` of `said` are all of landmarks: each the word `... landmark` or the name said before one."""
    of_landmarks = {word for i, word in enumerate(said) if LANDMARK.search(word) for word in (word, *said[max(i - 1, 0):i])}
    return all(word in of_landmarks for word in extra)


def landmark(d):
    extra = d.boxes_only + d.foresay_only
    if any(LANDMARK.search(word) for word in extra) and with_names(words(d.boxes), d.boxes_only) and with_names(words(d.foresay), d.foresay_only): return who(d)


def on_the_document(d):
    said = 'document' in words(d.boxes), 'document' in words(d.foresay)
    if said[0] != said[1]: return said


STATES = ({'expanded', 'collapsed'}, {'checked', 'not checked'})


def other_state(d):
    if len(d.boxes_only) == 1 == len(d.foresay_only) and {*d.boxes_only, *d.foresay_only} in STATES: return True, True


COUNT = re.compile(r'(\d+ of \d+|with \d+ items?)$')


def other_position(d):
    if d.boxes_only and len(d.boxes_only) == len(d.foresay_only) and all(COUNT.match(word) for word in d.boxes_only + d.foresay_only): return True, True


def other_control(d):
    if d.same_control is False and d.boxes_only and d.foresay_only: return True, True


class Rule(typing.NamedTuple):
    slug: str
    says: str       # what one side says and the other does not
    test: typing.Callable
    fixes: typing.Optional[str] = None      # over the subjects of earlier `fix(` commits
    noun: str = 'text'      # where each side says its own


RULES = (      # the first that holds
    Rule('no-counterpart', 'the unit', no_counterpart),
    Rule('other-order', 'the words in their order', other_order, r'\border\b', 'order of the words'),
    Rule('same-words', 'the words', same_words),
    Rule('clickable', '"clickable"', phrase('clickable'), 'clickable'),
    Rule('off-screen', '"off screen"', phrase('off screen'), 'off[ -]?screen'),
    Rule('unavailable', '"unavailable"', phrase('unavailable'), 'unavailable'),
    Rule('visited', '"visited"', phrase('visited'), 'visited'),
    Rule('same-page', '"same page"', phrase('same page'), 'same[ -]page'),
    Rule('language', 'a language name', language, 'language', 'language name'),
    Rule('landmark', 'a landmark', landmark, 'landmark', 'landmark'),
    Rule('document', '"document"', on_the_document, r'\bdocument\b'),
    Rule('state', 'a state', other_state, 'expanded|collapsed|checked', 'state'),
    Rule('position', 'a position or count', other_position, r'\bposition|\bcount\b|\bof N\b', 'position or count'),
    Rule('other-control', 'a control', other_control, None, 'control'),
    Rule(NOT_GROUPED, 'words no rule names', who),
)


def ruled(d):
    """(the rule, boxes says it, Foresay says it)."""
    return next((rule, *said) for rule in RULES for said in [rule.test(d)] if said is not None)


# ---- the units of a table

def table_of(out_dir): return os.path.join(out_dir, 'units', 'units.jsonl')


def newest_first(builds): return sorted(builds, key=lambda build: [int(n) if n.isdigit() else 0 for n in build.split('.')], reverse=True)


def key_of(row): return row['round'], row['address'], row['channel'], row['i']


def read_table(out_dir):
    """({unit key: {build: row}}, the builds, newest first)."""
    units, builds = collections.defaultdict(dict), set()
    with open(table_of(out_dir), encoding='utf-8') as f:
        for line in f:
            row = json.loads(line)
            if row['reading'] != LINUX: continue
            units[key_of(row)][row['build']] = row
            builds.add(row['build'])
    return units, newest_first(builds)


def missed(rows): return [build for build, row in rows.items() if row['verdict'] == 'miss']


def missed_on_all(rows, builds): return len(builds) >= 2 and len(missed(rows)) == len(builds)


def newest(rows, builds): return next(rows[build] for build in builds if build in rows)


def state_before(key, row, before):
    """What the unit was in the pass before (`before`: its table, or None)."""
    if before is None: return NOT_KNOWN
    units, builds = before
    rows = units.get(key)
    if not rows: return 'not in that pass'
    if newest(rows, builds)['fleet_text_1'] != row['fleet_text_1']: return "the boxes' words changed"
    if missed_on_all(rows, builds): return BOTH_MISSED
    if missed(rows): return ONE_MISSED
    return 'agreed' if all(r['verdict'] == 'agree' for r in rows.values()) else 'left out of the figure'


def read_before(out_dir, before_dir):
    if not before_dir or os.path.realpath(before_dir) == os.path.realpath(out_dir) or not os.path.exists(table_of(before_dir)): return None
    return read_table(before_dir)


def history_command(out_dir, port, channel, i):
    """The command that says why Foresay said what it did of a unit (why.py, A11-1137), from the repository's root; None for a page with no port of the saved set, which it does not take."""
    return f'python3 middleware/agreement/why.py {shlex.quote(os.path.abspath(out_dir))} {port} {channel} {i}' if port else None


def unit_entry(key, rows, builds, before):
    row = newest(rows, builds)
    said = {build: rows[build]['foresay_text'] for build in builds if build in rows}
    return {'round': key[0], 'address': key[1], 'port': row['port'], 'channel': key[2], 'i': key[3], 'boxes': row['fleet_text_1'], 'foresay': row['foresay_text'],
            'foresay_by_build': said if len(set(said.values())) > 1 else {}, 'before': state_before(key, row, before)}


def with_history(unit, out_dir):
    """The entry as miss-groups.md has it: with the command that prints its history. next_batch.py's ticket texts take the entry without."""
    return {**unit, 'history': history_command(out_dir, unit['port'], unit['channel'], unit['i'])}


def place(unit): return f"{unit['port'] or unit['address']} {unit['channel']} {unit['i']}"


def order_of(unit): return unit['port'] or 0, unit['address'], unit['channel'], unit['i'], unit['round']


# ---- what earlier fixes of the same group changed

BEFORE_THE_SPLIT = ':/middleware/runtime/predict.py'      # where the predictor was until A11-1001: without it git names none of the fixes made before

def earlier_fixes(expression, repository=REPOSITORY):
    """{'commits': [{sha, ticket, subject}], 'files': [...]} of the `fix(` commits of the predictor whose subject matches, or None where git names none."""
    if not expression: return None
    done = subprocess.run(['git', '-C', repository, 'log', '--no-merges', '--name-only', '--format=%x01%h%x09%s', '--', *only_pages.PREDICTOR_PATHS, BEFORE_THE_SPLIT], capture_output=True, text=True, errors='replace')
    commits, files = [], collections.Counter()
    for block in done.stdout.split('\x01')[1:]:
        head, *names = block.split('\n')
        sha, subject = head.split('\t', 1)
        if not subject.startswith('fix(') or not re.search(expression, subject, re.IGNORECASE): continue
        ticket = re.search(r'\ba11-\d+\b', subject, re.IGNORECASE)
        commits.append({'sha': sha, 'ticket': ticket.group().upper() if ticket else None, 'subject': subject})
        files.update(name for name in names if name and is_product(name))
    if not commits: return None
    return {'commits': commits, 'files': sorted(files, key=lambda name: (-files[name], name))}


def is_product(path):
    """Neither a test nor a document."""
    name = os.path.basename(path)
    return not (name.startswith('test_') or '.test.' in name or name.endswith('.md'))


# ---- the open tickets

CHANNELS = {'stop': 'stops', 'link': 'links', 'heading': 'headings', 'landmark': 'landmarks', 'graphic': 'graphics', 'list': 'lists', 'frame': 'frames', 'formfield': 'formFields', 'field': 'field', 'typed': 'typed', 'title': 'title'}
CHANNELS.update({plural.lower(): plural for plural in list(CHANNELS.values())})
CHANNEL = '(?:' + '|'.join(sorted(CHANNELS, key=len, reverse=True)) + ')'
JOIN = r'(?:\s*,\s*and\s+|\s*,\s*|\s+and\s+)'
INDEX = r'\d{1,4}(?:\s*[-–]\s*\d{1,4})?\b'      # one, or a range
ANOTHER = rf'{JOIN}(?:{CHANNEL}\s+)?{INDEX}(?!\s+(?:{CHANNEL}|builds?|units?)\b)'      # not the count in `and 2 links`
NAMED = re.compile(rf'\b(\d{{5}})\s+({CHANNEL}\s+{INDEX}(?:{ANOTHER})*)', re.IGNORECASE)


def named_units(text):
    """{(port, channel, i)} a ticket names as the tickets do: `18663 headings 17`, `headings 31, links 30` going on from the same page, `stops 30-33`. What stands in brackets is what was said there, and is passed over,
    unless it names a port."""
    fewer = 1
    while fewer: text, fewer = re.subn(r'\((?![^()]*\b\d{5}\s)[^()]*\)', '', text)
    named = set()
    for port, run in NAMED.findall(text.replace('`', '')):
        channel = None
        for word, first, last in re.findall(rf'({CHANNEL}\s+)?(\d+)(?:\s*[-–]\s*(\d+))?', run, re.IGNORECASE):
            channel = CHANNELS[word.strip().lower()] if word else channel
            named.update((int(port), channel, i) for i in range(int(first), int(last or first) + 1))
    return named


def read_tickets(path):
    try:
        with open(path, encoding='utf-8') as f: tickets = json.load(f)
        return [{'key': t['key'], 'text': t['text'] or '', 'title': t['title']} for t in tickets]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refused(f'the list of open tickets cannot be read ({path}): {e!r}') from None


def covering(group_id, units, tickets):
    """The tickets that cover a group, and how much of it each does."""
    found = []
    for ticket in tickets:
        line = re.search(rf'^[\s>*-]*Miss group: `?{re.escape(group_id)}`?\s*$', ticket['text'], re.MULTILINE) is not None
        named = named_units(ticket['text'])
        n = sum((u['port'], u['channel'], u['i']) in named for u in units)
        if line or n: found.append({'key': ticket['key'], 'title': ticket['title'], 'named': n, 'of': len(units), 'by_line': line})
    return found


def mark(cover):
    if cover['by_line']: return f"{cover['key']} holds its `Miss group:` line"
    return f"{cover['key']} names {cover['named']} of {cover['of']} units"


# ---- the text

def quoted(text): return 'nothing' if text is None else json.dumps(text, ensure_ascii=False)


def unit_lines(unit):
    said = [f"  - Foresay on {build}: {quoted(text)}" for build, text in unit['foresay_by_build'].items()] or [f"  - Foresay: {quoted(unit['foresay'])}"]
    command = [f"  - history: `{unit['history']}`"] if unit.get('history') else []
    return [f"- {place(unit)} ({unit['address']})", f"  - boxes: {quoted(unit['boxes'])}", *said, f"  - in the pass before: {unit['before']}", *command]


def fix_lines(fixes):
    if not fixes: return [NOTHING_NAMED]
    commits = [f"- {c['sha']} {c['ticket'] or 'no ticket key'}: {c['subject']}" for c in fixes['commits']]
    return [*commits, '', 'Product files they changed, most often first:', *(f'- {name}' for name in fixes['files'])]


def body(group, table):
    ports = ','.join(str(port) for port in sorted({u['port'] for u in group['units'] if u['port']}))
    covered = [mark(c) for c in group['covered']]
    without = sum(not u['port'] for u in group['units'])
    pages = [f'- Read only these pages and the guard pages: `middleware/agreement/dev_loop.sh <out> --only {ports}`. No full pass.', COMPARE_ON_PAGES.format(ports=ports)] if ports else []
    if without: pages.append(f'- {without} of the units are on pages with no port of the saved set, which `--only` does not take: read only them. No full pass.')
    return '\n'.join([
        f"# fix(middleware): {group['title']}", '',
        f"Miss group: {group['id']}", *(['', 'Open tickets: ' + '; '.join(covered)] if covered else []), '',
        '## Problem', '',
        f"In {len(group['units'])} units {group['sentence']}. The grouping is by symptom: no cause is established, and there may be more than one.", '',
        '## Units', '',
        *(line for unit in group['units'] for line in unit_lines(unit)), '',
        '## Evidence', '', table, '',
        '## Earlier fixes of this symptom', '',
        *fix_lines(group['fixes']), '',
        '## Rules', '',
        "- Read the raw captures and NVDA's source for the rule before you name a cause.",
        *pages,
        '- A unit where the boxes saw a different page is not fixed by a rule: say so in the closing note.',
        '- A rule gets a unit test that fails without it.', '',
        '## Done when', '',
        'Each unit agrees on both builds, or the closing note says why it cannot. No guard page loses a unit.', ''])


def cell(value): return str(value).replace('|', '\\|')


def missed_before(units):
    if all(u['before'] == NOT_KNOWN for u in units): return NOT_KNOWN
    return sum(u['before'] in (BOTH_MISSED, ONE_MISSED) for u in units)


def summary(found, listed):
    """The head of the file: it quotes no page."""
    builds = ', '.join(found['builds'])
    counts = found['counts']
    lines = ['# Misses of a pass, grouped by symptom', '',
             f"Pass: {found['pass'] or NOT_KNOWN}. Commit: {found['commit'] or NOT_KNOWN}. Builds: {builds}.",
             f"Missed on both builds: {counts['both']}, in {len(found['groups'])} groups. Missed on one build: {counts['one']}.",
             f"The pass before: {found['before'] or NOT_KNOWN}.", 'No cause is named: the grouping is by what differs between the two texts.']
    if len(found['builds']) < 2: lines.append('This table holds one build, so no unit is missed on both: all its misses are in the one-build list.')
    if not listed: lines.append(NO_TICKETS)
    lines += ['', '| group | who said what | units | pages | missed before | covered by |', '| --- | --- | --- | --- | --- | --- |']
    for g in found['groups']:
        covered = '; '.join(f"{c['key']} ({'its line' if c['by_line'] else str(c['named']) + ' of ' + str(c['of'])})" for c in g['covered'])
        row = [g['id'], g['sentence'], len(g['units']), len({u['address'] for u in g['units']}), missed_before(g['units']), covered or '-']
        lines.append('| ' + ' | '.join(cell(c) for c in row) + ' |')
    return '\n'.join(lines) + '\n'


def one_build_lines(unit):
    others = ', '.join(f'{verdict} on {build}' for build, verdict in unit['others'].items()) or 'no other build'
    return [*unit_lines(unit), f"  - missed on {', '.join(unit['missed_on'])}; {others}"]


def text_of(found, listed):
    one = [line for unit in found['one_build'] for line in one_build_lines(unit)]
    return '\n'.join([summary(found, listed), *(g['body'] for g in found['groups']), '# Missed on one build', '', *(one or ['None.']), ''])


# ---- a pass

def groups_of(units, builds, before, out_dir):
    """The groups of the units missed on every build: {(rule, direction): group}."""
    groups = {}
    for key, rows in units.items():
        if not missed_on_all(rows, builds): continue
        rule, boxes, foresay = ruled(of_row(newest(rows, builds)))
        side = direction(boxes, foresay)
        group = groups.setdefault((rule, side), {'id': f'{side}/{rule.slug}', 'rule': rule.slug, 'sentence': sentence(rule, boxes=boxes, foresay=foresay), 'units': []})
        group['units'].append(with_history(unit_entry(key, rows, builds, before), out_dir))
    return groups


def one_build_of(units, builds, before, out_dir):
    found = []
    for key, rows in units.items():
        of = [build for build in builds if build in rows and rows[build]['verdict'] == 'miss']
        if not of or missed_on_all(rows, builds): continue
        unit = with_history(unit_entry(key, {build: rows[build] for build in of}, builds, before), out_dir)      # the texts of a build that missed
        others = {build: rows[build]['verdict'] if build in rows else 'no row' for build in builds if build not in of}
        found.append({**unit, 'missed_on': of, 'others': others})
    return sorted(found, key=order_of)


def check_each_once(groups, units, builds):
    """Every unit missed on every build is in exactly one group."""
    wanted = collections.Counter(key for key, rows in units.items() if missed_on_all(rows, builds))
    grouped = collections.Counter(key_of(u) for g in groups for u in g['units'])
    if grouped != wanted: raise Refused(f'the groups hold {sum(grouped.values())} units and {sum(wanted.values())} are missed on both builds: nothing is written')


def found_in(out_dir, before_dir=None, tickets=(), repository=REPOSITORY):
    """What miss-groups.json holds."""
    try: units, builds = read_table(out_dir)
    except (OSError, ValueError, KeyError) as e: raise Refused(f'the table of units cannot be read ({table_of(out_dir)}): {e!r}') from None
    try: before = read_before(out_dir, before_dir)
    except (OSError, ValueError, KeyError) as e:
        print(f'miss_groups.py: the table of the pass before cannot be read: {e!r}', file=sys.stderr)
        before = None
    told = only_pages.load_if_there(os.path.join(out_dir, 'pass.json'))
    groups = []
    for (rule, _), group in groups_of(units, builds, before, out_dir).items():
        group['units'].sort(key=order_of)
        group['fixes'] = earlier_fixes(rule.fixes, repository)
        group['covered'] = covering(group['id'], group['units'], tickets)
        group['title'] = f"{group['sentence']} ({len(group['units'])} units)"
        groups.append(group)
    check_each_once(groups, units, builds)
    groups.sort(key=lambda g: (g['rule'] == NOT_GROUPED, -len(g['units']), g['id']))
    for group in groups: group['body'] = body(group, os.path.abspath(table_of(out_dir)))
    one = one_build_of(units, builds, before, out_dir)
    return {'version': 1, 'pass': told.get('pass') or os.path.basename(os.path.abspath(out_dir)), 'commit': told.get('commit'), 'builds': builds,
            'counts': {'both': sum(len(g['units']) for g in groups), 'one': len(one)}, 'before': os.path.abspath(before_dir) if before else None, 'groups': groups, 'one_build': one}


def build(out_dir, before_dir=None, tickets_file=None, repository=REPOSITORY):
    for name in FILES:      # an earlier run's must not stand for this one
        if os.path.exists(os.path.join(out_dir, name)): os.remove(os.path.join(out_dir, name))
    listed = tickets_file is not None
    found = found_in(out_dir, before_dir, read_tickets(tickets_file) if listed else [], repository)
    with open(os.path.join(out_dir, FILES[0]), 'w', encoding='utf-8') as f: f.write(text_of(found, listed))
    with open(os.path.join(out_dir, FILES[1]), 'w', encoding='utf-8') as f: json.dump(found, f, ensure_ascii=False, indent=1)
    return found


def previous():
    return only_pages.load_if_there(only_pages.last_full_file()).get('out') or ''


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('previous')
    asked = commands.add_parser('build')
    asked.add_argument('out'); asked.add_argument('--before'); asked.add_argument('--tickets')
    a = parser.parse_args(argv)
    if a.command == 'previous':
        out = previous()
        if out: print(out)
        return 0
    try: found = build(a.out, a.before, a.tickets)
    except Refused as e:
        print(f'miss_groups.py: {e}', file=sys.stderr)
        return 1
    print(f"misses: {found['counts']['both']} on both builds in {len(found['groups'])} groups, {found['counts']['one']} on one build: {os.path.join(a.out, FILES[0])}")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
