#!/usr/bin/env python3
"""Fail on a row of middleware/docs/rules.md that does not say where its rule is in NVDA and in Chromium (A11-1048).

    check_rules.py [<rules.md>]

A cell names a file and line (`gecko.py:404`, Chromium's as `win.cc:8248/8248` for 159/160). Only the Chromium cell of a rule named in `WITHOUT_CHROMIUM` may say
`none: <why>` in its place: a rule Chromium decides nothing of. It reads the table's form; it does not open the sources."""
import pathlib, re, sys

NVDA = re.compile(r'`[\w./]+\.(py|cpp):\d+`')
CHROMIUM = re.compile(r'`[\w./]+\.cc:\d+/\d+`')
NONE_WITH_A_REASON = re.compile(r'none: \S')
FORESAY = ('runs', 'copies', 'approximates')
WITHOUT_CHROMIUM = ('typed', 'empty-piece', 'entered-containers')      # the characters are the test's own keys; an empty piece is how NVDA's side writes its own sequence down; what is entered is counted against what NVDA itself spoke last


def faults(text):
    if '<!-- rules -->' not in text or '<!-- /rules -->' not in text: return ['no table between the rules markers']
    lines = [line for line in text.split('<!-- rules -->')[1].split('<!-- /rules -->')[0].splitlines() if line.startswith('|')][2:]
    if not lines: return ['the table has no rows']
    found = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        if len(cells) != 8:
            found.append(f'{cells[0]}: {len(cells)} columns, not 8'); continue
        rule, _, _, nvda, chromium, foresay, _, _ = cells
        if not NVDA.search(nvda): found.append(f'{rule}: no file and line for NVDA')
        if not (CHROMIUM.search(chromium) or (rule in WITHOUT_CHROMIUM and NONE_WITH_A_REASON.match(chromium))): found.append(f'{rule}: no file and line for Chromium')
        if foresay not in FORESAY: found.append(f'{rule}: Foresay is {foresay!r}, not one of {", ".join(FORESAY)}')
    return found


if __name__ == '__main__':
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parents[3] / 'docs' / 'rules.md')
    found = faults(path.read_text(encoding='utf-8'))
    for fault in found: print(fault)
    sys.exit(1 if found else 0)
