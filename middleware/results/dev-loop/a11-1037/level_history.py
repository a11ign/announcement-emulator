"""A11-1037: where a box says "level N" at the first list item with a level of its Tab walk, against what its NVDA had
said before. NVDA says it first unless it was the level it last said first.

    python3 -I level_history.py <folder of jobs, each fetched with `fleet job fetch <id> --to <folder>`>

Prints pages, boxes, times and places only, never what a page says (ADR 0047). Exits 1 where a capture does not fit,
or where no capture has such a stop."""
import json
import pathlib
import re
import sys
from urllib.parse import urlsplit

LEVEL = re.compile(r'(?:^|, )level (\d+)(?=,|$)')


def list_level(said):
    found = LEVEL.search(said) if 'list item' in said else None
    return found and found.group(1)


def focus_reports(record):
    """What NVDA said of a focused object. The speech of page text puts a level last and sets nothing."""
    interaction = record.get('interaction') or {}
    reports = [*(interaction.get('focusOrder') or []),
               (interaction.get('focusContext') or {}).get('control'),
               (interaction.get('routeChange') or {}).get('nextFocusAfter')]
    return [said for said in reports if isinstance(said, str)]


def starts_nvda(mark):
    """An NVDA that was reused, or found already running, or that failed to start, is not a new one."""
    return (mark.get('event') == 'nvdaStart' and mark.get('ok') is not False
            and not mark.get('reused') and not mark.get('adopted'))


def captures_by_box(folder):
    boxes = {}
    for manifest in pathlib.Path(folder).glob('fj-*/manifest.json'):
        for entry in json.loads(manifest.read_text())['captures']:
            record = json.loads((manifest.parent / entry['file']).read_text())['capture']
            boxes.setdefault(entry['box'], []).append(
                (entry['finishedAt'], urlsplit(entry['page']).port, entry['pass'], record))
    return {box: sorted(rows, key=lambda row: row[:3]) for box, rows in sorted(boxes.items())}


def first_stop_with_a_level(record):
    walk = (record.get('interaction') or {}).get('focusOrder') or []
    return next(((stop, list_level(said), said.startswith('level ')) for stop, said in enumerate(walk)
                 if list_level(said)), None)


def judge(rows):
    """One box's captures in order, as (fits, page, pass, time, stop, said first, what had said the level before)."""
    levels_said, said_by, start_seen = set(), '', False
    for at, page, number, record in rows:
        marks = record.get('diagnostics') or []
        if any(map(starts_nvda, marks)):
            levels_said, start_seen = set(), True
        walked = first_stop_with_a_level(record)
        if walked:
            stop, level, said_first = walked
            probed = next((mark['stops'] for mark in marks
                           if mark.get('event') == 'focusContext' and mark.get('stops')), 0)
            if stop < probed:
                before = f'focusContext ({probed} stops)'
            else:
                before = said_by if level in levels_said else None
            # "Nothing" can only be said of an NVDA that was seen to start.
            fits = said_first == (before is None) and (before is not None or start_seen)
            yield fits, page, number, at[11:19], stop, said_first, before or ('nothing' if start_seen else 'not known')
        levels = {level for level in map(list_level, focus_reports(record)) if level}
        if levels:
            levels_said, said_by = levels, f'{page} at {at[11:19]}'


def main(folder):
    right = wrong = 0
    for box, rows in captures_by_box(folder).items():
        for fits, page, number, at, stop, said_first, before in judge(rows):
            right, wrong = right + fits, wrong + (not fits)
            print('ok ' if fits else 'BAD', page, f'pass {number}', box, at, f'stop {stop}',
                  'first' if said_first else 'last ', '| said before by:', before)
    print(f'{right} as expected, {wrong} not')
    return 0 if right and not wrong else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
