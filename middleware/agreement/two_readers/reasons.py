"""Why a page or a unit of the comparison is not alike (A11-1178): the shape of a reason, and the rules that find one.

A reason is {"by": "tool", "why": text, "evidence": [{"capture", "step", "time"}]}, or says `reason not known`. `step` is the diagnostic mark or the probe, `time` says its unit; a field the capture does not hold is left out, never guessed.
A reason says what happened and never which reader is right. A person's reason is stored beside the tool's, never in its place. What is here goes into the public report, so it holds no page text (ADR 0047)."""
import collections, hashlib, json, re

import measure

from two_readers import channels

TOOL, PERSON = 'tool', 'person'
NOT_KNOWN = 'reason not known'
CLOCK, PAGE, PROBE = 'the clock cut it', 'the page', 'a probe of ours failed'
LATE, MOVING, KEYS = 'late words', 'a moving part', "the page's own keys"
CHECKED = ('the clock cut neither side', 'each side agrees with itself')      # what was ruled out of every unit no rule fits
NOT_LATE, NOT_MOVING = 'no late words account for it', 'no moving part accounts for it'      # the same, of the units those rules apply to
NOT_TRIED, NOT_PRESSED = 'the keys were not tried without a reader (--keys)', 'the keys could not be tried without a reader'
NOT_PARTED = "the sides' own keys do not part the focus up to the unit's key"
HAS = ('present', 'in place')      # compare's values of a capture that has the unit
ALIKE, ABSENT = 'alike', 'absent'
UNSUCCESSFUL = 'it did not succeed: '
MESSAGE_ELSEWHERE = 'the capture failed, its message is in the detail file'
FIXED_FAILURES = (UNSUCCESSFUL + 'no structure', UNSUCCESSFUL + 'its record is not in the fetched job')      # check's own words
NOT_APPLIED = 'reasons by a person not applied'
OF_A_PERSON = 'reasons by a person'
# the failures known by their fixed words (screenreader-worker's js-dialog-watch.ts, hard-timeout.ts and capture-pure.ts); only the parts named here are taken from the message
KNOWN_FAILURES = (
    (re.compile(r'page opened a JavaScript (alert|confirm|prompt|beforeunload) dialog:'), 'a JavaScript dialog ({})'),
    (re.compile(r'capture exceeded the hard timeout of (\d+) ms'), 'the hard timeout of {} ms'),
    (re.compile(r'the server answered HTTP (\d{3}) for '), 'the page server answered HTTP {}'),
)


def not_known(*also): return {'by': TOOL, 'why': NOT_KNOWN, 'checked': [*CHECKED, *also]}


def public_refusal(why):
    """One of check's reasons as the public report may say it: a failure's message can quote the page and holds the page server's address."""
    if not why.startswith(UNSUCCESSFUL) or why in FIXED_FAILURES: return why
    for pattern, kind in KNOWN_FAILURES:
        found = pattern.match(why[len(UNSUCCESSFUL):])
        if found: return UNSUCCESSFUL + kind.format(*found.groups())
    return MESSAGE_ELSEWHERE


# ---- pages left out

def refusal(row):
    out = {'capture': row['capture'].name, 'why': '; '.join(public_refusal(why) for why in row['reasons'])}
    if row['capture'].http_status not in (None, 200): out['http status'] = row['capture'].http_status
    return out


def left_out(counts, needed, refused):
    """Why a page is not compared. `counts` is {reader: captures that count}, `refused` check's rows of this page."""
    if not refused and not any(counts.values()): return {'by': TOOL, 'why': 'no capture of this page in this run', 'evidence': []}
    have = ' and '.join(f'{side} {n}' for side, n in counts.items())
    return {'by': TOOL, 'why': f'captures that count: {have}; {needed} a side are needed', 'evidence': [refusal(row) for row in refused]}


# ---- units

def moment(capture, channel):
    """{step, time} of the end of the part that read this channel, as far as the capture marks it."""
    from two_readers import pace      # pace reads __main__, which reads compare, which reads this module
    event, kind = pace.MARKS.get(channel, (None, None))
    if not any(m.get('event') == event and (kind is None or m.get('type') == kind) for m in capture.get('diagnostics') or []): return {}
    age = pace.age_at(capture, channel)
    return {'step': f'{event} {kind}' if kind else event, **({} if age is None else {'time': f'page age {age} s'})}


def cut_moment(capture, channel):
    name = channels.OBSERVED.get(channel)
    if ((capture.get('observed') or {}).get(name) or {}).get('asked') is False: return {'step': name}      # skipped: the part never ran, so it has no end
    return moment(capture, channel) or ({'step': name} if name else {})


def by_the_clock(channel, by_reader):
    evidence, found = [], []
    for reader, captures in by_reader.items():
        cut = [c for c in captures if channels.cut(c.capture, channel)]
        if cut: found.append(f'{reader} in {len(cut)} of {len(captures)} captures')
        evidence += [{'capture': c.name, **cut_moment(c.capture, channel)} for c in cut]
    return {'by': TOOL, 'why': f"{CLOCK}: {', '.join(found)}", 'evidence': evidence}


def by_the_page(unit, by_reader):
    """A side that differs from itself: one capture that has the unit and one of the same side that does not (or, in the Tab walk, has it elsewhere)."""
    channel, evidence, found = unit['channel'], [], []
    for reader, values in unit['values'].items():
        if len(set(values)) < 2: continue
        first = next(i for i, value in enumerate(values) if value != ABSENT)
        other = next(i for i, value in enumerate(values) if value != values[first])
        found.append(f"{reader} differs from itself ({', '.join(f'{value} in {n}' for value, n in collections.Counter(values).items())})")
        evidence += [{'capture': by_reader[reader][i].name, **moment(by_reader[reader][i].capture, channel), 'unit': values[i]} for i in (first, other)]
    return {'by': TOOL, 'why': f"{PAGE}: {'; '.join(found)}", 'evidence': evidence}


def answer_words(channel, phrase):
    """The words a key's answer is in the unit: a probe's unit is one field of its answer as JSON, the other channels' are the words themselves. None where the unit holds no words."""
    if channel not in channels.PROBE_CHANNELS.values(): return phrase or None
    value = json.loads(phrase.split(': ', 1)[1])
    return value if isinstance(value, str) and value else None


def says(channel, late, words):
    """Whether a late answer holds the unit's words: `typed` is numbered by the word, the others by the whole phrase."""
    return words in late['words'].split() if channel == 'typed' else words == late['words']


def late_words(unit, by_side, sides):
    """The reason where one side has the words only after the other has stopped listening, else None: every capture of the side that has them holds them as a late answer, later than the other side listens, and no capture of the other side has them."""
    from two_readers import moments      # moments reads pace, which reads __main__, which reads compare, which reads this module
    channel = unit['channel']
    if channel not in moments.ANSWERS_OF_A_KEY or unit['phrase'] is None: return None
    words = answer_words(channel, unit['phrase'])
    having = [side for side, values in unit['values'].items() if all(value in HAS for value in values)]
    lacking = [side for side, values in unit['values'].items() if all(value == ABSENT for value in values)]
    if words is None or len(having) != 1 or len(lacking) != 1: return None
    (side,), (other,) = having, lacking
    listens = moments.LISTENS_MS.get(sides.reader_of(other))
    if listens is None: return None
    def held(capture): return [late for late in moments.late_answers(capture.capture, channel) if says(channel, late, words)]
    found = [(capture, [late for late in held(capture) if late['ms'] > listens]) for capture in by_side[side]]
    if not all(late for _, late in found) or any(held(capture) for capture in by_side[other]): return None
    times = [late[0]['ms'] for _, late in found]
    return {'by': TOOL, 'why': f'{LATE}: {side} has the words {min(times)} to {max(times)} ms after the key, in {len(found)} of {len(found)} captures; {other} listens {listens} ms',
            'evidence': [{'capture': capture.name, 'step': f"key {late[0]['number']}", 'time': f"{late[0]['ms']} ms after the key"} for capture, late in found]}


def items_at(unit, by_side, read):
    """(the list the unit is numbered in and its index there, [(side, capture, what it has at that place)]). `read` is {capture name: its channels}."""
    from two_readers import pace, records      # as above, and records reads compare
    lists = {side: [read[capture.name][unit['channel']] for capture in captures] for side, captures in by_side.items()}
    place = pace.reference_of(unit, [words for found in lists.values() for words in found])
    return place, [(side, capture, records.at_unit(*place, words)) for side, captures in by_side.items() for capture, words in zip(captures, lists[side])]


def could_move(said):
    """Whether a side by itself met two items, an item was met by both sides, and two items were each met twice (one odd capture stands at either end of any order)."""
    met = collections.defaultdict(set)
    for side, _, item in said:
        if item is not None: met[side].add(item)
    twice = [item for item, n in collections.Counter(item for _, _, item in said if item is not None).items() if n > 1]
    return any(len(items) > 1 for items in met.values()) and len(met) > 1 and bool(set.intersection(*met.values())) and len(twice) > 1


def ages_at(unit, place, said, read):
    """[(step, the page's age there, or None where no mark says)] of each capture of `said`: the key's age where it holds the time of the key that said the item, else the part's start, as `explain` prints it."""
    from two_readers import explain, moments      # as above; explain reads compare
    channel = unit['channel']
    press = explain.reference_stop(unit, place, [(capture, read[capture.name]['stops']) for _, capture, _ in said])
    out = []
    for _, capture, item in said:
        key_at = None if item is None else explain.keys_near(capture.capture, unit, item, read[capture.name][channel], press)[0]
        step, at = (f'key in {channel}', key_at) if key_at is not None else (f'start of {channel}', moments.channel_span(capture.capture, channel)[0])
        out.append((step, None if at is None else moments.age_of(capture.capture, at)))
    return out


def moving_reason(said, ages, numbers, sides):
    """The reason of a part whose items the page's age orders: for each item its position, the captures of each side that met it and the page's ages, with the first and last capture of each as evidence.
    A position is the number of the item's own unit in the channel (`numbers` is {words: number}), which the detail file gives the words of."""
    blocks = collections.defaultdict(list)
    for (step, age), (_, capture, item) in sorted(zip(ages, said), key=lambda row: row[0][1]): blocks[item].append((age, step, capture))
    met = collections.Counter((item, side) for side, _, item in said)
    parts, items = [], 0
    for item, found in blocks.items():
        items += item is not None
        name = 'nothing' if item is None else f'item {items} (unit {numbers[item]})'
        counts = ', '.join(f'{side} {met[item, side]}' for side in sides)
        parts.append(f"{name} met by {counts} captures, at page age {found[0][0]} to {found[-1][0]} s")
    ends = [one for found in blocks.values() for one in (found[:1] if len(found) == 1 else (found[0], found[-1]))]
    return {'by': TOOL, 'why': f"{MOVING}: {items} items at this place, in turn by the page's age (at the key, or at the part's start where a capture holds no key time): {'; '.join(parts)}",
            'evidence': [{'capture': capture.name, 'step': step, 'time': f'page age {age} s'} for age, step, capture in ends]}


def moving_part(unit, by_side, read, numbers):
    """The reason where the unit's place holds an item that moves with time, else None: what `could_move` asks, and the page's age fits every capture, as the side's name then cannot."""
    from two_readers import moments
    if unit['phrase'] is None: return None
    place, said = items_at(unit, by_side, read)
    if not could_move(said): return None
    ages = ages_at(unit, place, said, read)
    if any(age is None for _, age in ages) or not moments.in_blocks([(age, item or ABSENT) for (_, age), (_, _, item) in zip(ages, said)]): return None
    return moving_reason(said, ages, numbers[unit['channel']], by_side)


def keys_apply(unit, sides):
    """Whether the unit follows key presses and the sides' keys can differ: two versions of one reader press the same ones."""
    from two_readers import keys      # keys reads pace, which reads this module
    return unit['channel'] in keys.FOLLOWS_KEYS and unit['phrase'] is not None and sides.reader is None


def own_keys(unit, by_side, sides, read, pressed):
    """(reason, None) where the sides' own keys leave the focus on different elements at or before the unit's key, else (None, what was checked). `pressed` is a keys.Keys, or None without `--keys`."""
    if not keys_apply(unit, sides): return None, None
    if pressed is None: return None, NOT_TRIED
    from two_readers import keys, moments      # as above
    tried = keys.of_unit(pressed.tried(unit['channel'], by_side, sides), unit, by_side, read)
    if 'missing' in tried or tried['unit key'] is None: return None, NOT_PRESSED
    at = tried['parts at']
    if at is None or not tried['of the keys'] or at > tried['unit key']: return None, NOT_PARTED
    found = tried['sides']
    presses = ' and '.join(f"{side}'s keys (Control before {sum(a['control'] for a in one['actions'][:at + 1])} of the first {at + 1})" for side, one in found.items())
    by_name = {capture.name: capture for captures in by_side.values() for capture in captures}
    def age(one):
        capture = by_name[one['capture']].capture
        presses_at = moments.tab_presses(capture) if unit['channel'] == 'stops' else []
        return moments.age_of(capture, presses_at[at]) if at < len(presses_at) else one['start age s']
    return {'by': TOOL, 'why': f"{KEYS}: in plain Chromium {tried['browser']} with no reader, {presses} leave the focus on different elements after key {at + 1} of the part",
            'evidence': [{'capture': one['capture'], 'step': f'key {at + 1}', 'time': f'page age {age(one)} s'} for one in found.values()]}, None


def checks_run(unit, by_side):
    """What the two rules could rule out: nothing of late words with no record of any key, nothing of a moving part where a capture does not mark the part's start."""
    from two_readers import moments
    channel = unit['channel']
    if unit['phrase'] is None: return []
    found = [capture.capture for captures in by_side.values() for capture in captures]
    run = (NOT_LATE, channel in moments.ANSWERS_OF_A_KEY and any(measure.last_mark(c, 'ownNvdaRecord') for c in found)), (NOT_MOVING, all(moments.channel_span(c, channel)[0] is not None for c in found))
    return [check for check, could in run if could]


def of_unit(unit, by_side, sides, read, numbers, pressed=None):
    """(kind, reason) of a unit that is not alike, the first rule that fits. `unit` is compare's, `by_side` the captures its values are in the order of, `sides` what is compared, `read` {capture name: its channels},
    `numbers` {channel: {words: the number of their first unit}}, `pressed` what `--keys` presses with.
    A moving part is asked before the page: a side that met two items of it also differs from itself."""
    if any(unit['cut'].values()): return CLOCK, by_the_clock(unit['channel'], by_side)
    if reason := moving_part(unit, by_side, read, numbers): return MOVING, reason
    if any(len(set(values)) > 1 for values in unit['values'].values()): return PAGE, by_the_page(unit, by_side)
    if reason := late_words(unit, by_side, sides): return LATE, reason
    reason, checked = own_keys(unit, by_side, sides, read, pressed)
    if reason: return KEYS, reason
    return NOT_KNOWN, not_known(*checks_run(unit, by_side), *([checked] if checked else []))


def of_units(units, by_side, sides, page, pressed=None):
    """[(kind, reason)] of one page's units that are not alike; `page` is every unit of the page. A probe's empty answer is the other face of the words that came late for the same field, and takes their reason."""
    read = {capture.name: channels.channels(capture.record) for captures in by_side.values() for capture in captures}
    numbers = collections.defaultdict(dict)
    for unit in page: numbers[unit['channel']].setdefault(unit['phrase'], unit['number'])
    found = [of_unit(unit, by_side, sides, read, numbers, pressed) for unit in units]
    late = {(unit['channel'], unit['phrase'].split(': ', 1)[0]): (unit, reason) for unit, (kind, reason) in zip(units, found) if kind == LATE and unit['channel'] in channels.PROBE_CHANNELS.values()}
    for i, unit in enumerate(units):
        if found[i][0] not in (NOT_KNOWN, KEYS) or unit['channel'] not in channels.PROBE_CHANNELS.values() or unit['phrase'] is None: continue
        field, value = unit['phrase'].split(': ', 1)
        twin, reason = late.get((unit['channel'], field), (None, None))
        if twin and value == '""' and all(set(unit['values'][side]) != set(twin['values'][side]) for side in unit['values']): found[i] = LATE, reason
    return found


def failed_probes(by_reader):
    """[(probe, evidence)] of the probes an error of ours stopped: their channels give no unit, so the page's reason is where they are told."""
    found = collections.defaultdict(list)
    for captures in by_reader.values():
        for capture in captures:
            for name, why in measure.failed_probes(capture.capture).items(): found[name].append({'capture': capture.name, 'step': why['step']})
    return sorted(found.items())


def of_page(units, by_reader):
    """Why a compared page is not alike: its units counted by the kind of their reason, with the evidence of the first of each, and the probes that failed. `units` is [(unit, kind, reason)] of those not alike."""
    counts, evidence = collections.Counter(kind for _, kind, _ in units), []
    for wanted in counts:
        unit, _, reason = next(found for found in units if found[1] == wanted)
        evidence += [{'channel': unit['channel'], 'number': unit['number'], **one} for one in reason.get('evidence', [])]
    why = [f"{kind}: {n} unit{'s' if n > 1 else ''}" for kind, n in counts.items()]
    for name, captures in failed_probes(by_reader):
        why.append(f'{PROBE}: {name}, whose channels give no unit'); evidence += captures
    return {'by': TOOL, 'why': '; '.join(why), 'evidence': evidence}


# ---- a person's reason

def words_hash(phrase, occurrence):
    """Ties a stored reason to its unit's words, and to which time they are said (from 0): a unit's number can move between runs."""
    return hashlib.sha256(f"{occurrence}\n{phrase or ''}".encode('utf-8')).hexdigest()[:12]


def page_of(table, port):
    """A report's table by page, as compare makes it (int keys) or as read back from its JSON (str)."""
    return table.get(port, table.get(str(port)))


def target(report, entry):
    """The page or unit row of `report` that a person's reason is about. Raises ValueError where it has no such one, or the reason's evidence is not in it."""
    port = entry['page']
    if 'captures' not in report: raise ValueError('the report lists no captures: make it again with this version of compare')
    page = page_of(report['pages'], port)
    if page is None: raise ValueError(f'the report has no page {port}')
    if not entry['evidence']: raise ValueError('a reason needs the evidence it names')
    unknown = [one['capture'] for one in entry['evidence'] if one['capture'] not in (page_of(report['captures'], port) or [])]
    if unknown: raise ValueError(f"the report has no capture of page {port} named {'; '.join(unknown)}")
    if 'channel' not in entry:
        if page['verdict'] == ALIKE: raise ValueError(f'page {port} is alike')
        return page
    name = f"page {port} {entry['channel']} {entry['number']}"
    row = next((r for r in report['differences'] if (r['port'], r['channel'], r['number']) == (port, entry['channel'], entry['number'])), None)
    if row is None: raise ValueError(f'{name} is not a unit the report has as not alike')
    if 'words hash' in entry and entry['words hash'] != row['words hash']: raise ValueError(f"the words of {name} have changed since the reason was stored")
    return row


def of_a_person(report, port, unit, role, why, captures):
    """The entry to store: `unit` is (channel, number), or None for the page itself. Raises ValueError where `target` would."""
    if not role.strip() or not why.strip(): raise ValueError('a reason needs who gives it and why')
    entry = {'by': PERSON, 'role': role, 'why': why, 'evidence': [{'capture': name} for name in captures], 'page': port}
    if unit: entry.update(channel=unit[0], number=unit[1])
    found = target(report, entry)
    if unit: entry['words hash'] = found['words hash']
    return entry


def carry(report, stored):
    """Puts each stored reason beside the tool's, in place; one that no longer fits is listed under NOT_APPLIED with why."""
    for entry in stored:
        try: found = target(report, entry)
        except ValueError as e: report.setdefault(NOT_APPLIED, []).append({**entry, 'why not': str(e)})
        else: found.setdefault(OF_A_PERSON, []).append({key: entry[key] for key in ('by', 'role', 'why', 'evidence')})
