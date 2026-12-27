#!/usr/bin/env python3
"""Lay the misses of a pass over the rules of middleware/docs/rules.md (A11-1048): counts of units and pages, no page's words (ADR 0047).

    count_misses.py <name>=<units.jsonl> [<name>=<units.jsonl> ...]

A miss falls on the rule that decides what differs between the two texts. That is its symptom, not an established cause. Each miss falls on one rule, the first that
applies in `rule_of`, or on `no rule found`."""
import collections, json, re, sys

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
    ('stop-states', r'focused|collapsed|expanded|(not )?(checked|pressed|selected)|half checked|has pop up|sub ?menu|required|invalid entry|selected|multi line|busy|current( \w+)?|sorted( \w+)?'),
    ('role', r'link|button|toggle button|menu button|graphic|edit|combo box|check box|radio button|tab|tab control|menu item|menu|grouping|table|article|figure|slider|switch|search'),
)


def parts(text):
    return [p.strip() for p in re.split(r',| \| ', text or '') if p.strip()]


def rule_of(row):
    fleet, ours, channel = row['fleet_text_1'], row['foresay_text'], row['channel']
    if fleet and ours and bool(row['fleet_says_off_screen']) != bool(row['foresay_says_off_screen']): return 'off-screen'
    if not fleet or not ours or row['same_control'] is False: return LISTED.get(channel, 'no rule found')
    a, b = collections.Counter(parts(fleet)), collections.Counter(parts(ours))
    differ = list((a - b) + (b - a))
    if not differ: return 'stop-states' if parts(fleet) != parts(ours) else 'no rule found'
    for rule, pattern in WORDS:
        if any(re.fullmatch(pattern, part, re.IGNORECASE) for part in differ): return rule
    return 'name'


def misses(path):
    with open(path, encoding='utf-8') as lines:
        for line in lines:
            row = json.loads(line)
            if row['in_figure'] and row['verdict'] != 'agree': yield row


def main(args):
    counts, columns = collections.defaultdict(lambda: collections.defaultdict(list)), []
    for arg in args:
        name, path = arg.split('=', 1)
        for row in misses(path):
            column = (name, row['build'].split('.')[0])
            if column not in columns: columns.append(column)
            counts[rule_of(row)][column].append((row['port'], row['channel']))
    columns.sort()
    print('| Rule | ' + ' | '.join(f'{name}, Chromium {build}' for name, build in columns) + ' |')
    print('| --- |' + ' --- |' * len(columns))
    total = lambda rule: sum(len(units) for units in counts[rule].values())
    for rule in sorted(counts, key=lambda rule: (-total(rule), rule)):
        cells = [counts[rule].get(column, []) for column in columns]
        print(f'| {rule} | ' + ' | '.join(f'{len(units)} on {len({port for port, _ in units})}' if units else '0' for units in cells) + ' |')
    print('| all | ' + ' | '.join(f'{sum(len(counts[r].get(c, [])) for r in counts)} on {len({p for r in counts for p, _ in counts[r].get(c, [])})}' for c in columns) + ' |')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1:])
