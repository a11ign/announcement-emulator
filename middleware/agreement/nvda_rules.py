"""A11-1051: NVDA's rules, as the tools know them. A rule is a row of middleware/docs/rules.md (A11-1048); this reads that table, places a miss on a row by what differs
between the two texts (its symptom, not an established cause), and says which tickets fixed a rule before.

A fix commit carries the line `Rule: <id>` in its message; HISTORY below is the fixes made before that line and is not added to."""
import collections, os, re, subprocess, typing

REPOSITORY = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RULES_MD = os.path.join(REPOSITORY, 'middleware', 'docs', 'rules.md')
NO_RULE = 'no rule known'

HISTORY = {      # {rule id: the tickets whose commit or closing note says they changed what the rule decides}
    'off-screen': ('A11-622', 'A11-627', 'A11-660', 'A11-791', 'A11-865', 'A11-902', 'A11-931', 'A11-971', 'A11-982', 'A11-994', 'A11-999', 'A11-1027', 'A11-1039', 'A11-1045', 'A11-1048'),
    'clickable': ('A11-883', 'A11-909', 'A11-998', 'A11-1027'),
    'link-listed': ('A11-689', 'A11-1004', 'A11-1010', 'A11-1018', 'A11-1043', 'A11-1044'),
    'link-words': ('A11-607', 'A11-809', 'A11-866'),
    'name': ('A11-574', 'A11-781', 'A11-809', 'A11-934', 'A11-1008', 'A11-1055'),
    'stop-order': ('A11-942', 'A11-999', 'A11-1007'),
    'stop-states': ('A11-660', 'A11-971'),
    'graphic-listed': ('A11-1003', 'A11-1004', 'A11-1010', 'A11-1018'),
    'heading-listed': ('A11-1004', 'A11-1010'),
    'field-listed': ('A11-996', 'A11-1010'),
    'field-unavailable': ('A11-866',),
    'landmark-words': ('A11-770', 'A11-1043'),
    'list-count': ('A11-1043',),
    'typed': ('A11-770',),
}

LISTED = {'links': 'link-listed', 'graphics': 'graphic-listed', 'formFields': 'field-listed', 'landmarks': 'landmark-listed', 'lists': 'list-listed', 'headings': 'heading-listed',
          'frames': 'frame-listed', 'stops': 'stop-order', 'title': 'load-title', 'typed': 'typed'}
WORDS = (      # the rule that decides a word of NVDA's, first match first; a part that matches none is a name, a description or a value
    ('clickable', r'clickable'),
    ('field-unavailable', r'unavailable|read only'),
    ('link-words', r'visited|same page'),
    ('landmark-words', r'(.* )?landmark|region'),
    ('list-count', r'(list )?with \d+ items?|list'),
    ('heading-level', r'heading|level \d+'),
    ('stop-told', r'document|frame'),
    ('stop-states', r'focused|collapsed|expanded|(not )?(checked|pressed|selected)|half checked|has pop up|sub ?menu|required|invalid entry|multi line|busy|current( \w+)?|sorted( \w+)?'),
    ('role', r'link|button|toggle button|menu button|graphic|edit|combo box|check box|radio button|tab|tab control|menu item|menu|grouping|table|article|figure|slider|switch|search'),
)


class Rule(typing.NamedTuple):
    id: str
    kind: str
    words: str
    nvda: str
    chromium: str
    foresay: str      # runs, copies or approximates
    where: str


def parts(text):
    return [p.strip() for p in re.split(r',| \| ', text or '') if p.strip()]


def rule_of(row):
    """The id of the rule that decides what differs between the fleet's text and Foresay's, or None where no rule is known. Taken over from A11-1048's count_misses.py."""
    fleet, ours, channel = row['fleet_text_1'], row['foresay_text'], row['channel']
    if not fleet or not ours or row['same_control'] is False: return LISTED.get(channel)
    if bool(row['fleet_says_off_screen']) != bool(row['foresay_says_off_screen']): return 'off-screen'
    a, b = collections.Counter(parts(fleet)), collections.Counter(parts(ours))
    differ = list((a - b) + (b - a))
    if not differ: return 'stop-states' if parts(fleet) != parts(ours) else None
    for rule, pattern in WORDS:
        if any(re.fullmatch(pattern, part, re.IGNORECASE) for part in differ): return rule
    return 'name'


def in_full(cell, files):
    """The cell with each short file name of the table (`gecko.py:404`) written as its path."""
    return re.sub(r'`([\w.]+)(:[\d/]+)`', lambda m: f'`{files.get(m[1], m[1])}{m[2]}`', cell)


def cells_of(line): return [cell.strip() for cell in line.strip().strip('|').split('|')]


def read_rules(path=None):
    """{id: Rule}, in the table's order. Raises OSError or ValueError where there is no table to read."""
    with open(path or RULES_MD, encoding='utf-8') as f: text = f.read()
    before, found, rest = text.partition('<!-- rules -->')
    if not found or '<!-- /rules -->' not in rest: raise ValueError(f'no table between the rules markers ({path or RULES_MD})')
    files = dict(re.findall(r'^\| `([\w.]+)` \| `([^`]+)` \|$', before, re.MULTILINE))
    rows = [cells_of(line) for line in rest.split('<!-- /rules -->')[0].splitlines() if line.startswith('|')][2:]
    rules = {}
    for cells in rows:
        if len(cells) != 8: raise ValueError(f'the row of {cells[0]} has {len(cells)} columns, not 8')
        identity, kind, words, nvda, chromium, foresay, where, _ = cells
        rules[identity] = Rule(identity, kind, words, in_full(nvda, files), in_full(chromium, files), foresay, in_full(where, files))
    return rules


def number(key): return int(key.rsplit('-', 1)[1])


def named_in(message):
    """The ids of the `Rule:` lines of a commit's message."""
    return set(re.findall(r'^Rule: `?([a-z][a-z-]*)`?[ \t]*$', message, re.MULTILINE))


def keys_in(text): return {key.upper() for key in re.findall(r'\ba11-\d+\b', text, re.IGNORECASE)}


def committed(repository):
    """{rule id: {ticket keys}} of the `fix(` commits that carry the rule's line."""
    done = subprocess.run(['git', '-C', repository, 'log', '--no-merges', '-E', '--grep=^Rule: ', '--format=%x01%B'], capture_output=True, text=True, errors='replace')
    if done.returncode: raise ValueError(f'git log failed: {done.stderr.strip()}')
    found = collections.defaultdict(set)
    for message in done.stdout.split('\x01')[1:]:
        subject = message.partition('\n')[0]
        if not subject.startswith('fix('): continue
        for rule in named_in(message): found[rule] |= keys_in(subject) or keys_in(message)
    return found


def fixed_before(repository):
    """{rule id: [ticket keys]}, oldest number first: the history, and what fix commits have said since."""
    since = committed(repository)
    every = {rule: {*HISTORY.get(rule, ()), *since.get(rule, ())} for rule in {*HISTORY, *since}}
    return {rule: sorted(keys, key=number) for rule, keys in every.items() if keys}
