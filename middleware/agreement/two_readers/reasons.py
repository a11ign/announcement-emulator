"""Why a page or a unit of the comparison is not alike (A11-1178): the shape of a reason, and the rules that find one.

A reason is {"by": "tool", "why": text, "evidence": [{"capture", "step", "time"}]}, or says `reason not known`. `step` is the diagnostic mark or the probe, `time` says its unit; a field the capture does not hold is left out, never guessed.
A reason says what happened and never which reader is right. A person's reason is stored beside the tool's, never in its place. What is here goes into the public report, so it holds no page text (ADR 0047)."""
import collections, hashlib, re

import measure

from two_readers import channels
from two_readers.design import READERS

TOOL, PERSON = 'tool', 'person'
NOT_KNOWN = 'reason not known'
CLOCK, PAGE, PROBE = 'the clock cut it', 'the page', 'a probe of ours failed'
CHECKED = ('the clock cut neither side', 'each side agrees with itself')      # what was ruled out where no rule fits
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


def not_known(): return {'by': TOOL, 'why': NOT_KNOWN, 'checked': list(CHECKED)}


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
    have = ' and '.join(f'{reader} {counts[reader]}' for reader in READERS)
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


def of_unit(unit, by_reader):
    """(kind, reason) of a unit that is not alike, the first rule that fits. `unit` is compare's, `by_reader` the captures its values are in the order of."""
    if any(unit['cut'].values()): return CLOCK, by_the_clock(unit['channel'], by_reader)
    if any(len(set(values)) > 1 for values in unit['values'].values()): return PAGE, by_the_page(unit, by_reader)
    return NOT_KNOWN, not_known()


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
