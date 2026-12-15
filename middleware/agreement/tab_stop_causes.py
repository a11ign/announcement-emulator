"""A kind and a named cause for every Tab-stop miss of round two's groups 5 (`unexplained, stops`) and 6 (`no counterpart, stops`), from the committed records alone (A11-607).

    python3 tab_stop_causes.py <round dir>        e.g. results/agreement-round-2, which prints the tables of results/tab-stop-causes/README.md

Kinds: (a) another control stands where NVDA's stop is, (b) the same control with other words, (c) no counterpart. Causes are a closed list (`CAUSES`); a unit has exactly one: what would still keep it from
agreeing. So a unit that lacks both `off screen` and `same page` is `off screen on focus`, and the causes this ticket fixes (`FIXED`) hold only units whose words differ by that alone.

A cause is told by the page and the index of the unit where a row of `WHERE` names them, else by the words of the two strings where they are enough, else by a row of `OTHER`, else by what the run did on the page
(passive-runs.json's lost events). Nothing is read from a browser: what was looked at live, to write a row, is said in the write-up, and is not an input here."""
import argparse, collections, os, re, sys, typing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import round2_records as records      # noqa: E402

UNEXPLAINED, NO_COUNTERPART = 'unexplained, stops', 'no counterpart, stops'
KINDS = {'a': 'another control', 'b': 'the same control, other words', 'c': 'no counterpart'}
FIXED = ('same page', 'combo box position', 'placeholder repeated')
CAUSES = FIXED + ('off screen on focus', 'selected text', 'lost focus move', 'opened by the focus', 'visited', 'left open', 'walk start', 'consent dialog', 'content differs', 'widget state', 'other')

STATE_WORDS = {'focused', 'off screen', 'same page', 'visited', 'linked', 'expanded', 'collapsed', 'current page'}
POSITION = re.compile(r'\d+ of \d+$')
PRIVATE_USE = re.compile('[-]')      # an icon font's glyph: a chevron that turns when a disclosure opens is in the name
ROLES_WITH_A_VALUE = {'edit', 'combo box'}


def span(first, last): return set(range(first, last + 1))


class Row(typing.NamedTuple):
    """A cause told by where the unit is: the page, and the fleet's numbers of its stops there. `why` is what in the records shows it."""
    cause: str
    page: str
    stops: set
    why: str


# Read before the words, which would name these units wrongly or not at all: a page or a walk that was not the same for both, and moves the records show were matched to another element.
WHERE = (
    Row('consent dialog', 'euronews.com', span(0, 6), "the fleet's whole walk is the 7 stops of the dialog (`our 479 partners`, `Agree and close`); the prediction's is the page's skip links"),
    Row('walk start', 'regex101.com', {0, *span(85, 96)}, "the prediction starts at the autofocused editor; the fleet meets the stops before it (85-96) at the end of its lap"),
    Row('walk start', 'caniuse.com', span(0, 4), "the fleet's first five stops are the navigation before the autofocused search field"),
    Row('left open', 'nps.gov', span(10, 31), "the fleet says `Open Menu, button, focused, expanded` and then walks the menu's 21 links"),
    Row('left open', 'catalog.data.gov', {0, 1, 2, 5}, "the fleet says `Here's how you know, button, focused, expanded` and `Hide filters, button, focused, expanded`"),
    Row('left open', 'fda.gov', {3}, "the fleet says `Here's how you know, button, focused, expanded`; the prediction `collapsed`"),
    Row('widget state', 'nps.gov', {1, 2, 90, 91}, "a third party's `Ask DOI` widget is an open edit field with four suggestions for the fleet and a collapsed button for the prediction"),
    Row('content differs', 'xe.com', {12, *span(15, 16), *span(18, 20), 26, 27, 29, 30, *span(31, 39), 41, *span(43, 47), *span(49, 53), *span(56, 64), *span(78, 80)},
     "a rates table and conversion links in the fleet's page, a chart and tabs in the prediction's, on both Linux builds (the macOS walks of the page are `page state`)"),
    Row('content differs', 'caniuse.com', span(39, 45), "an advertisement (`Qameta Software Inc.`, a `document, blank` frame) where the prediction has the site's own links"),
    Row('content differs', 'abebooks.co.uk', {34, 35}, "the two readings show different booksellers in the same places"),
    Row('content differs', 'canada.ca', {82}, "the prediction's run has a `Skip to Invitation Manager Popup` the fleet's page has not, and ran out one stop early"),
    Row('content differs', 'catalog.data.gov', {63, 64}, "other datasets at the end of the list (`plus 1 more`, `Crimes - 2001 to Present`)"),
    Row('content differs', 'timeanddate.com', {10, 12}, "the world clocks name other cities (`London` for `New York`)"),
    Row('lost focus move', 'timeanddate.com', {3, 4, 6}, "Linux only: the macOS readings of the same builds have NVDA's words (`Home slash`). The element was matched by the page script's name (`Home`, without the CSS-generated `/`)"),
    Row('lost focus move', 'canada.ca', {62}, "the prediction's `current page` link is the page's other `Taxes` link (the fleet's stop 15): the move was matched by name"),
)
# Read after the words: units whose cause is not established, with what is seen of each.
OTHER = (
    Row('other', 'regex101.com', {77}, "the fleet's editor says `Insert your, menu button` where the prediction has the whole placeholder"),
    Row('other', 'canada.ca', {48, 49}, "the feedback buttons `Yes` and `No` are in the fleet's walk and not the prediction's"),
    Row('other', 'caniuse.com', {24}, "`Next, button` is predicted as an unnamed `section`, on the Linux readings only"),
    Row('other', 'abebooks.co.uk', {27, 30}, "a focused carousel slide is predicted as a bare `section` where NVDA says all it holds, or not at all; why is not established"),
)


def words(text): return [PRIVATE_USE.sub('', word).strip() for word in (text or '').split(', ')]


def core(text):
    """The words less the state and position ones: what says which control it is."""
    return tuple(word for word in words(text) if word not in STATE_WORDS and not POSITION.match(word))


def within(short, long):
    """Whether `short` is `long` with words left out."""
    rest = iter(long)
    return all(word in rest for word in short)


def same_control(expected, predicted):
    """Whether two strings are of one control: the same name and role, and words added or left out, or another value in a field that holds one."""
    e, p = core(expected), core(predicted)
    if e[:2] != p[:2] or len(e) < 2: return False
    return e[1] in ROLES_WITH_A_VALUE or within(e, p) or within(p, e)


def words_differ(expected, predicted): return sorted(words(expected)) != sorted(words(predicted))


def twin_of(unit, others):
    """The predicted string of this unit's control: the one the matcher set beside it, else one of the same page and reading with the same core. The matcher (measure.matching) pairs a `replace` block by position, so a run of
    stops that each differ by a state word reads as each facing its neighbour. A stop with no counterpart has no twin: nothing was said at it."""
    if not unit['predicted']: return None
    if same_control(unit['expected'], unit['predicted']): return unit['predicted']
    mine = core(unit['expected'])
    if len(mine) < 2: return None      # `button, focused` names no control
    return next((p for p in others if core(p) == mine and words_differ(unit['expected'], p)), None)


def by_words(expected, predicted):
    """The cause the two strings of one control say by themselves, or None."""
    e, p = words(expected), words(predicted)
    missing, extra = collections.Counter(e) - collections.Counter(p), collections.Counter(p) - collections.Counter(e)
    if 'off screen' in missing: return 'off screen on focus'
    if 'visited' in missing: return 'visited'
    if 'combo box' in e and 'expanded' in missing and 'collapsed' in extra: return 'opened by the focus'
    if any(word.startswith('selected ') for word in missing): return 'selected text'
    if set(missing) == {'same page'} and not extra: return 'same page'
    if 'combo box' in e and not missing and extra and all(POSITION.match(word) for word in extra): return 'combo box position'
    if 'blank' in e and not missing and set(extra) == {e[0]}: return 'placeholder repeated'
    return None


def listed(rows, unit): return next((row for row in rows if row.page in unit['address'] and unit['i'] in row.stops), None)


def cause_of(unit, twin):
    """(cause, why) of one unit; `why` is what a row of `WHERE` or `OTHER` says, else empty."""
    row = listed(WHERE, unit)
    if row: return row.cause, row.why
    named = by_words(unit['expected'], twin) if twin else None
    if named: return named, ''
    if unit['group'] == UNEXPLAINED and 'off screen' in words(unit['expected']): return 'off screen on focus', ''
    row = listed(OTHER, unit)
    if row: return row.cause, row.why
    if unit['lost']: return 'lost focus move', ''
    return 'other', ''


def units_of(round_dir):
    """Every miss of the two groups in the listed readings, with what its run did on the page. The grouping is round2_records's own."""
    walks, found = records.fleet_walks(round_dir), list(records.listed_misses(round_dir))
    missed = collections.defaultdict(set)
    for build, reading, miss, _ in found:
        if miss['channel'] == 'stops': missed[build, reading, miss['address']].add(miss['i'])
    out = []
    for build, reading, miss, run in found:
        if miss['cause'] == 'page state': continue
        tail = records.tail_start(missed.get((build, reading, miss['address']), ()), walks.get(miss['address'], 0))
        group = records.group_of(miss, run, tail)
        if group in (UNEXPLAINED, NO_COUNTERPART):
            out.append({'group': group, 'build': build, 'reading': reading, 'address': miss['address'], 'i': miss['i'], 'expected': miss['expected'], 'predicted': miss['predicted'],
                        'lost': run['lostEvents']['pages'].get(miss['address'], 0)})
    return out


def attribute(units):
    """Each unit with its `kind`, `cause`, `why` and `twin`."""
    predicted = collections.defaultdict(list)
    for u in units:
        if u['predicted']: predicted[u['build'], u['reading'], u['address']].append(u['predicted'])
    out = []
    for u in units:
        twin = twin_of(u, predicted[u['build'], u['reading'], u['address']])
        kind = 'c' if u['group'] == NO_COUNTERPART else 'b' if twin else 'a'
        cause, why = cause_of(u, twin)
        out.append({**u, 'kind': kind, 'cause': cause, 'why': why, 'twin': twin, 'shifted': bool(twin) and twin != u['predicted']})
    return out


def site(address): return address.split('//')[1].split('/')[0].removeprefix('www.')


def table(header, rows):
    return '\n'.join(['| ' + ' | '.join(str(c) for c in row) + ' |' for row in [header, ['---'] * len(header), *rows]])


def ordered(units): return sorted({u['cause'] for u in units}, key=lambda c: (-sum(u['cause'] == c for u in units), c))


def by_kind(units):
    rows = [[cause, *(sum(u['cause'] == cause and u['kind'] == kind for u in units) for kind in KINDS), sum(u['cause'] == cause for u in units)] for cause in ordered(units)]
    totals = ['total', *(sum(u['kind'] == kind for u in units) for kind in KINDS), len(units)]
    return table(['cause', *(f'({k}) {v}' for k, v in KINDS.items()), 'units'], [*rows, totals])


def by_page(units):
    readings = sorted({(u['build'], u['reading']) for u in units}, reverse=True)
    rows = []
    for cause in ordered(units):
        of_cause = [u for u in units if u['cause'] == cause]
        for name, _ in collections.Counter(site(u['address']) for u in of_cause).most_common():
            of_page = [u for u in of_cause if site(u['address']) == name]
            rows.append([cause, name, *(sum((u['build'], u['reading']) == r for u in of_page) for r in readings), len(of_page)])
    return table(['cause', 'page', *(f"{build.split('.')[0]} {reading.removeprefix('devtools-')}" for build, reading in readings), 'units'], rows)


def quoted(text): return f"`{text if len(text) <= 90 else text[:87] + '...'}`" if text else 'nothing'


def examples(units):
    """One unit of each cause: NVDA's string, and the predicted one of the same control where there is one."""
    rows = []
    for cause in ordered(units):
        u = next(u for u in units if u['cause'] == cause)
        rows.append([cause, f"{site(u['address'])} {u['i']}", quoted(u['expected']), quoted(u['twin'] or u['predicted'])])
    return table(['cause', 'page and stop', 'NVDA', 'predicted'], rows)


def reasons(units):
    """What each row of `WHERE` and `OTHER` that named a unit says."""
    said = collections.Counter((u['cause'], site(u['address']), u['why']) for u in units if u['why'])
    return table(['cause', 'page', 'units', 'what shows it'], [[cause, name, n, why] for (cause, name, why), n in sorted(said.items())])


def text(units):
    shifted = sum(u['shifted'] for u in units)
    lines = [f"{len(units)} units: {sum(u['group'] == UNEXPLAINED for u in units)} `{UNEXPLAINED}`, {sum(u['group'] == NO_COUNTERPART for u in units)} `{NO_COUNTERPART}`.",
             f"{shifted} of the {UNEXPLAINED.split(',')[0]} ones are a control's words set beside its neighbour's by the matcher, and are (b)."]
    return '\n\n'.join(['\n'.join(lines), '### By kind and cause', by_kind(units), '### By page and reading', by_page(units), '### One example of each', examples(units), '### Named by page and stop', reasons(units)])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('round')
    print(text(attribute(units_of(ap.parse_args(argv).round))))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
