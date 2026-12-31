"""When things happened in a capture (A11-1136): the page's age since its latest load, whether what changes follows it, and the focus events, keys and marks of both readers side by side.
A capture's marks are on its own clock (`atMs`), our key records and the Tab walk's presses on the epoch's (the walk's mark holds both, which ties the two), and the focus log counts from the moment its listener was installed."""
import collections, re, statistics

import measure

from two_readers import pace
from two_readers.design import GUIDEPUP, OWN

# How long a reader listens for the first words after a key, in ms; None for no limit but the next key, and a reader that is not here has a limit nobody has read. guidepup's is
# `CAPTURE_OPTIONS.captureOptions.initialTimeout` in screenreader-worker's src/capture-setup.ts: no capture records it, and ADR 0045 forbids reading it from the worker's checkout.
LISTENS_MS = {GUIDEPUP: 500, OWN: None}
ANSWERS_OF_A_KEY = ('routeChange', 'escape', 'field', 'typed', 'focusContext')
START_MARKS = {'transcript': 'afterStart', 'stops': 'walkStartReload', 'focusContext': 'contextStartReload', 'escape': 'keyboardReturn', 'field': 'typingLanding'}
NOISE = ('rendererMemory', 'boxMemory', 'sinceLastAnswer')
NO_KEY_TIMES = 'missing: this capture holds no time for its keys'
STEP = 1.0      # one second of a clock, one of a count
ALIKE_AGES = 1.0
MOST_ITEMS = 60


def marks(capture): return capture.get('diagnostics') or []


def loads(capture):
    """The capture-clock time of each load of the page, as pace.age_at counts one."""
    return [m['atMs'] - (m.get('waitedMs') or 0) for m in marks(capture) if m.get('event') == 'pageSettled']


def age_of(capture, at_ms):
    """The page's age in seconds at a capture-clock time, or None before the first load."""
    before = [load for load in loads(capture) if load <= at_ms]
    return None if at_ms is None or not before else round((at_ms - max(before)) / 1000, 1)


def channel_span(capture, channel):
    """(start, end) of the part that reads this channel, on the capture's clock; None for what no mark says."""
    if channel == 'typed': channel = 'field'      # one probe types and reads both
    event, kind = pace.MARKS.get(channel, (None, None))
    end_at = max((i for i, m in enumerate(marks(capture)) if m.get('event') == event and (kind is None or m.get('type') == kind)), default=None)
    end = None if end_at is None else marks(capture)[end_at]
    if channel == 'routeChange':      # from the mark that says what is being activated to the one that says what came of it
        start = next((m['atMs'] for m in reversed(marks(capture)[:end_at]) if m.get('event') == event and m.get('activating')), None)
    elif event == 'sweep':
        start = None if end is None or 'prevMs' not in end else end['atMs'] - end['prevMs'] - end.get('nextMs', 0)
    else:
        start = next((m['atMs'] for m in reversed(marks(capture)[:end_at]) if m.get('event') == START_MARKS.get(channel)), None)
    return start, None if end is None else end['atMs']


def epoch_offset(capture):
    """What to take from an epoch time to have it on the capture's clock, from the Tab walk's mark, or None."""
    walk = measure.last_mark(capture, 'walkPresses')
    return walk['walkEndedAtMs'] - walk['atMs'] if walk and walk.get('walkEndedAtMs') else None


def tab_presses(capture):
    """[capture-clock time] of each press of the Tab walk, in order; [] where the capture holds none."""
    offset = epoch_offset(capture)
    return [] if offset is None else [t - offset for t in measure.last_mark(capture, 'walkPresses').get('pressTimes') or []]


def key_records(capture):
    """[(capture-clock time, key, [phrases])] of every key of ours; [] where the capture has no record of them."""
    record, offset = measure.last_mark(capture, 'ownNvdaRecord'), epoch_offset(capture)
    if record is None or offset is None: return []
    return [(s['sentAtEpochMs'] - offset, s['key'], [u.get('phrase') for u in s.get('utterances') or []]) for s in record.get('steps') or [] if 'sentAtEpochMs' in s]


def part_of_answer(capture, channel):
    """(start, end), on the capture's clock, of the keys whose answer the channel is; None for what no mark says."""
    name = 'field' if channel == 'typed' else channel
    start, end = channel_span(capture, name)
    if name != 'routeChange' and end is not None:
        start = next((m['atMs'] for m in reversed(marks(capture)) if m.get('event') in pace.PROBES[name] and m['atMs'] <= end), None)
    return start, end


def late_answers(capture, channel):
    """[{number, words, ms, closedMs}] of the answers that came after their step had closed, of our keys in the channel's part; `number` is the key's in the record, `ms` is after the key.
    [] for a capture with no record of our keys, or no mark for the part."""
    start, end = part_of_answer(capture, channel)
    tied = pace.tied(capture)
    record, offset = measure.last_mark(tied, 'ownNvdaRecord'), epoch_offset(tied)
    if record is None or offset is None or start is None or end is None: return []
    return [{'number': n, 'words': s['lateAnswer'].get('phrase'), 'ms': s['lateAnswer'].get('ms'), 'closedMs': s.get('closedMs')}
            for n, s in enumerate(record.get('steps') or []) if s.get('lateAnswer') and 'sentAtEpochMs' in s and start <= s['sentAtEpochMs'] - offset <= end]


def focus_events(capture):
    """([(time, 'focusin name')], placed): on the capture's clock where the log's zero is known, else on its own."""
    log = ((capture.get('interaction') or {}).get('focusEvents') or {}).get('log') or []
    events = [(e['atMs'], f"{e['type']} {e.get('name')}") for e in log if not e.get('initial')]
    zero = None
    for mark in marks(capture):
        if mark.get('event') == 'focusEventListenerEarlyInstall' and not mark.get('already'): zero = mark['atMs']
        elif mark.get('event') == 'pageSettled' and zero is not None and mark['atMs'] > zero: zero = None      # the page was loaded again: the listener is gone
        elif mark.get('event') == 'focusEventLog': break
    return ([(zero + t, what) for t, what in events], True) if zero is not None else (events, False)


# ---- what changes

VALUE = re.compile(r'\d+(?::\d+)*')


def number(text):
    total = 0
    for part in text.split(':'): total = total * 60 + int(part)
    return total


def changing_value(said):
    """(kind, [value]) of what the captures have at one place: `clock` or `count` where one number alone differs among phrases of one shape, `state` where the words do, None where nothing changes."""
    words = ['absent' if s is None else s for s in said]
    if len(set(words)) < 2: return None, words
    shapes = {VALUE.sub('#', s) for s in words}
    if len(shapes) == 1:
        numbers = [VALUE.findall(s) for s in words]
        varying = [i for i in range(len(numbers[0])) if len({n[i] for n in numbers}) > 1]
        if len(varying) == 1:
            i = varying[0]
            clock = any(':' in n[i] for n in numbers) or 'second' in words[0].lower()
            return 'clock' if clock else 'count', [number(n[i]) for n in numbers]
    return 'state', words


def best_window(offsets):
    """(how many of the offsets lie within one step of one of them, their median)."""
    found = max(([o for o in offsets if abs(o - centre) <= STEP] for centre in offsets), key=len, default=[])
    return len(found), round(statistics.median(found), 1) if found else None


def best_cut(pairs):
    """(how many of (age, state) one age separates into two states, that age)."""
    ordered = sorted(pairs, key=lambda p: p[0])
    states = [state for state, _ in collections.Counter(state for _, state in pairs).most_common()]
    best, where = 0, None
    for i in range(len(ordered) + 1):
        if 0 < i < len(ordered) and ordered[i - 1][0] == ordered[i][0]: continue      # one age cannot lie on both sides of a cut
        for early in states:
            for late in states:
                if early == late: continue
                right = sum(s == early for _, s in ordered[:i]) + sum(s == late for _, s in ordered[i:])
                if right > best: best, where = right, ordered[min(i, len(ordered) - 1)][0]
    return best, where


def by_reader_alone(kind, rows):
    """How many of [(group, value)] the group's name alone would fit."""
    groups = collections.defaultdict(list)
    for group, value in rows: groups[group].append(value)
    if kind == 'state': return sum(collections.Counter(values).most_common(1)[0][1] for values in groups.values())
    return sum(best_window(values)[0] for values in groups.values())


def fit(kind, rows):
    """One moment against [(group, age, value)] of the captures that have it: how many follow the age, how many the group's name alone would fit."""
    ages = [age for _, age, _ in rows]
    out = {'of': len(rows), 'reader alone': by_reader_alone(kind, [(g, v) for g, _, v in rows]), 'ages': [min(ages), max(ages)]}
    if kind == 'state': out['fit'], out['cut at s'] = best_cut([(age, value) for _, age, value in rows])
    else:      # a value that counts up stays a fixed step below the age, one that counts down a fixed sum with it
        less, plus = best_window([age - value for _, age, value in rows]), best_window([age + value for _, age, value in rows])
        out['value'], (out['fit'], out['offset s']) = ('plus', plus) if plus[0] > less[0] else ('less', less)
    if out['fit'] == out['reader alone'] or max(ages) - min(ages) <= ALIKE_AGES: out['cannot tell time from the reader'] = True
    return out


def in_blocks(rows):
    """Whether the page's age fits every one of [(age, item)]: sorted by age, each item's captures stand together, and no one age holds two items."""
    ordered = sorted(rows, key=lambda row: row[0])
    if any(a == b and x != y for (a, x), (b, y) in zip(ordered, ordered[1:])): return False
    runs = [item for i, (_, item) in enumerate(ordered) if i == 0 or ordered[i - 1][1] != item]
    return len(runs) == len(set(runs))


def fits(kind, rows):
    """{moment: fit} over [(group, {moment: age}, value)], the best first."""
    if kind is None: return {}
    by_moment = collections.defaultdict(list)
    for group, ages, value in rows:
        for moment, age in ages.items():
            if age is not None: by_moment[moment].append((group, age, value))
    found = {moment: fit(kind, chosen) for moment, chosen in by_moment.items() if len(chosen) > 1}
    return dict(sorted(found.items(), key=lambda item: (-item[1]['fit'] / item[1]['of'], -item[1]['of'])))


def moments_of(capture, channel, key_at):
    """{moment: the page's age there}: the channel's start and end, the key at the unit, and each mark between the latest load and the start."""
    start, end = channel_span(capture, channel)
    out = {'channel start': None if start is None else age_of(capture, start), 'channel end': pace.age_at(capture, channel), 'key at the unit': None if key_at is None else age_of(capture, key_at)}
    if start is not None:
        since = max((load for load in loads(capture) if load <= start), default=None)
        for mark in marks(capture):
            if since is not None and since <= mark['atMs'] <= start and mark.get('event') not in NOISE:
                out[f"mark {mark['event']}{' ' + mark['type'] if mark.get('type') else ''}"] = age_of(capture, mark['atMs'])
    return out


# ---- side by side

def items(capture, window):
    """[(time, kind, what)] of the capture inside the window, in time order; a focus log that cannot be placed comes whole, on its own times."""
    start, end = window
    inside = lambda t: (start is None or t >= start) and (end is None or t <= end)
    found = [(m['atMs'], 'mark', m['event']) for m in marks(capture) if m.get('event') not in NOISE and inside(m['atMs'])]
    found += [(t, 'key', 'Tab') for t in tab_presses(capture) if inside(t)]
    events, placed = focus_events(capture)
    if placed: found += [(t, 'focus', what) for t, what in events if inside(t)]
    return sorted(found, key=lambda item: item[0])[:MOST_ITEMS], None if placed else events


def side_by_side(captured, window_of):
    """What each reader's captures hold around the unit, on one clock, and where the two first part. `captured` is {reader: [capture dict]}, `window_of(capture)` its (start, end)."""
    read = {reader: [items(c, window_of(c)) for c in captures] for reader, captures in captured.items() if captures}
    out = {'readers': {}, 'missing': []}
    held = {reader: {(kind, what if kind == 'mark' else None) for found, _ in lists for _, kind, what in found} for reader, lists in read.items()}
    both = set.intersection(*held.values()) if held else set()
    for reader, found in held.items():
        for other in set(held) - {reader}:
            names = sorted(f'{kind} {what}' if what else f'{kind} events' for kind, what in found - held[other])
            if names: out['missing'].append(f'{other} holds no {", ".join(names)} here, which {reader} does')
    for reader, lists in read.items():
        compared = [tuple((kind, what) for _, kind, what in found if (kind, what if kind == 'mark' else None) in both) for found, _ in lists]
        common, count = collections.Counter(compared).most_common(1)[0]
        found, unplaced = lists[compared.index(common)]
        origin = found[0][0] if found else 0
        out['readers'][reader] = {'captures with this sequence': count, 'of': len(lists), 'items': [{'ms': round(t - origin), 'kind': kind, 'what': what} for t, kind, what in found], 'compared': [list(x) for x in common]}
        if unplaced is not None: out['readers'][reader]['focus events not placed, on their own clock'] = [{'ms': t, 'what': what} for t, what in unplaced]
    out['first parting'] = parting(out['readers'])
    for reader in out['readers'].values(): del reader['compared']
    return out


def parting(readers):
    """The first place where the two readers' compared sequences differ, or None."""
    if len(readers) != 2: return None
    (first, a), (second, b) = readers.items()
    for i in range(max(len(a['compared']), len(b['compared']))):
        x, y = (sequence[i] if i < len(sequence) else None for sequence in (a['compared'], b['compared']))
        if x != y: return {'at item': i, 'after': ' '.join(a['compared'][i - 1]) if i else None, first: x and ' '.join(x), second: y and ' '.join(y)}
    return None
