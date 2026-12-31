"""Our reader at guidepup's pace (A11-1126): the answer for each of the 34 units A11-1050 left unexplained on nine pages, or for the units a file names (A11-1156).

    python3 -m two_readers.pace <kept jobs> <fresh jobs> --kept-code <worker code> ... --code <worker code> ... --homes <page home> ...
        [--kept-retries <job id> ...] [--retries <job id> ...] [--units <csv with port,channel,number>] --out <report.json> --detail <words.json>

Run from middleware/agreement. `<kept jobs>` are A11-1050's captures, `<fresh jobs>` hold the new ones, and each set counts by `check.check` under its own worker codes. A request with `ownPace`
is a paced capture. A unit is judged by whether a capture has it, as A11-1050 judged it.
A unit whose answer rests on the paced captures gets none where one of them sent the unit's key more than 5 s after the pace made it due, or where that key cannot be placed: it did not test the page's time there (A11-1156). What `--out` writes holds no page text; `--detail` holds the words and stays on the host (ADR 0047).
It fails unless there are as many units as asked for (34 without `--units`) and each has one of the three answers."""
import argparse, collections, csv, datetime, difflib, json, sys

import measure

from two_readers import __main__ as cli, captures as fetched, channels, check, compare, records
from two_readers.design import GUIDEPUP, OWN
from two_readers.reasons import public_refusal

PORTS = (18107, 18109, 18170, 18176, 18511, 18606, 18634, 18654, 18708)
EXPLAINED = {(18708, 'transcript', 158)}      # the report of A11-1050 puts it down to guidepup
UNITS = 34
PACED = 'paced'
KEPT = {GUIDEPUP: 'kept guidepup', OWN: 'kept own'}
TIME, READER, NEITHER = "the page's time", 'the reader, or something other than time', 'neither: the page varies'
NO_ANSWER = 'no answer'
ANSWERS = (TIME, READER, NEITHER)
KEY_CAUSE = 'the key our add-on presses (A11-1130)'
PACED_NEEDED = 2
LATE_MS = 5000
HAS = (compare.PRESENT, compare.IN_PLACE)
MARKS = {'transcript': ('readThrough', None), 'headings': ('sweep', 'heading'), 'landmarks': ('sweep', 'landmark'), 'links': ('sweep', 'link'), 'formFields': ('sweep', 'formField'),
         'lists': ('sweep', 'list'), 'frames': ('sweep', 'frame'), 'graphics': ('sweep', 'graphic'), 'stops': ('focusOrder', None), 'escape': ('dialogEscape', None),
         'field': ('typedFeedback', None), 'focusContext': ('focusContext', None), 'routeChange': ('routeChange', None)}
# The probes, read by their keys together because what they say is not one key's words, each with the marks its part can begin at
PROBES = {'routeChange': ('afterPressReload',), 'escape': ('keyboardReturn', 'focusEventLog'), 'field': ('typingLanding', 'dialogEscapeBrowseRestored'), 'focusContext': ('contextStartReload',)}


def age_at(capture, channel):
    """The page's age, in seconds since its latest load, when the part that reads this channel ended; None where the capture has no such mark."""
    event, kind = MARKS.get(channel, (None, None))
    loaded = age = None
    for mark in capture.get('diagnostics') or []:
        if mark.get('event') == 'pageSettled': loaded = mark['atMs'] - (mark.get('waitedMs') or 0)
        if mark.get('event') == event and (kind is None or mark.get('type') == kind) and loaded is not None: age = round((mark['atMs'] - loaded) / 1000, 1)
    return age


def ended_on_budget(capture, channel):
    if channel == 'transcript': return (measure.last_mark(capture, 'readThrough') or {}).get('stopReason') == 'budget'
    entry = (capture.get('observed') or {}).get(channels.OBSERVED.get(channel)) or {}
    return 'budget' in (entry.get('stop') or {}).values()


def pace_faults(capture):
    """Why this paced capture did not hold its pace: no record of it, a checkpoint that never came, or one reached more than 5 s late."""
    record = measure.last_mark(capture, 'ownPace')
    if record is None: return ['no ownPace mark']
    faults = [f"missing {point['event']} {point.get('type', '')} {point['nth']}" for point in record.get('missing') or []]
    return faults + [f"{point['event']} {point.get('type', '')} {point['nth']} was {(point['ageMs'] - point['askedAgeMs']) / 1000:.1f} s late"
                     for point in record.get('checkpoints') or [] if point['ageMs'] - point['askedAgeMs'] > LATE_MS]


def tied(capture):
    """The capture, and where it has no Tab walk to tie our keys' clock to its marks', tied by `capturedAt`, which is when `done` was written (as own-pace.ts ties them)."""
    from two_readers import moments      # moments reads this module
    offset, done, captured = moments.epoch_offset(capture), measure.last_mark(capture, 'done'), capture.get('capturedAt')
    if offset is None and done and captured:
        ended = datetime.datetime.fromisoformat(captured.replace('Z', '+00:00')).timestamp() * 1000
        capture = {**capture, 'diagnostics': [*capture['diagnostics'], {'event': 'walkPresses', 'atMs': done['atMs'], 'walkEndedAtMs': ended}]}
    return capture


def key_records(capture):
    """moments.key_records of the capture, tied."""
    from two_readers import moments
    return moments.key_records(tied(capture))


def key_lateness(capture, checkpoints):
    """How late, in ms, each of key_records was sent after the request's pace made it due; None where no checkpoint held it. It follows the worker's `createPace` (own-nvda/pace.ts)."""
    from two_readers import moments      # moments reads this module
    index = {(p['event'], p.get('type'), p['nth']): at for at, p in enumerate(checkpoints)}
    keys = key_records(capture)
    events = sorted([(m['atMs'], 0, m) for m in moments.marks(capture) if 'atMs' in m] + [(t, 1, key) for t, key, _ in keys], key=lambda e: e[:2])
    seen, out = collections.Counter(), []
    loaded = held = last = None
    cursor = count = 0
    for at_ms, is_key, item in events:
        if not is_key:
            event, kind = item.get('event'), item.get('type') if isinstance(item.get('type'), str) else None
            if event == 'pageSettled': loaded, held = at_ms - (item.get('waitedMs') or 0), None
            seen[(event, kind)] += 1
            found = index.get((event, kind, seen[(event, kind)]))
            if found is not None and found >= cursor: cursor, count, held = found + 1, 0, found if found < len(checkpoints) - 1 else None
            continue
        if item == 'typed' and last == 'typed':      # a run of typed characters is one key call
            out.append(out[-1])
            continue
        last = item
        if held is None or loaded is None:
            out.append(None)
            continue
        point = checkpoints[held]
        share = 0 if not count else min(count / point['keys'], 1) if point['keys'] else 1
        out.append(at_ms - loaded - point['ageMs'] - share * point['spanMs'])
        count += 1
    return out


def position(reference, words, i):
    """(the index in `words` that stands where `reference[i]` does, which is len(words) where nothing follows; whether `words` has anything at that place)."""
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, reference, words, autojunk=False).get_opcodes():
        if i1 <= i < i2: return j1 + (i - i1 if tag == 'equal' else min(i - i1, max(j2 - j1 - 1, 0))), tag != 'delete'
    return len(words), False


def probe_keys(capture, channel):
    """The indexes, in moments.key_records, of all the keys of a probe's part: what a probe says is not one key's words. [] where its part has no beginning."""
    from two_readers import moments
    end = moments.channel_span(capture, channel)[1]
    if end is None: return []
    start = next((m['atMs'] for m in reversed(moments.marks(capture)) if m.get('event') in PROBES[channel] and m['atMs'] <= end), None)
    return [] if start is None else [n for n, (t, _, _) in enumerate(key_records(capture)) if start <= t <= end]


def word_key(capture, channel, words, reference, i):
    """The index, in moments.key_records and in a list, of the key that said what the capture has at the unit's place, or, where it has nothing there, of the next one after what
    it said before; [] where neither can be found. `words` is the capture's channel, `reference[i]` the unit."""
    from two_readers import moments
    start, end = moments.channel_span(capture, channel)
    if end is None: return []
    keys = key_records(capture)
    part = [n for n, (t, _, _) in enumerate(keys) if (start is None or t >= start) and t <= end]
    said = [(n, phrase) for n in part for phrase in keys[n][2]]
    matched = {}
    for block in difflib.SequenceMatcher(None, words, [phrase for _, phrase in said], autojunk=False).get_matching_blocks():
        for offset in range(block.size): matched[block.a + offset] = said[block.b + offset][0]
    at, there = position(reference, words, i)
    if there and at in matched: return [matched[at]]
    before = [matched[j] for j in matched if j < at]
    return [n for n in part if n > max(before)][:1] if before else []


def unit_keys(capture, channel, words, reference, i):
    """The indexes, in moments.key_records, of the keys the unit's answer rests on; [] where they cannot be placed."""
    return probe_keys(capture, channel) if channel in PROBES else word_key(capture, channel, words, reference, i)


def key_fault(paced, channel, lists, unit_at):
    """Why a paced capture did not test the page's time at the unit, or None. `lists` is each paced capture's channel, `unit_at` (the reference words, the unit's index)."""
    for c, words in zip(paced, lists):
        found = unit_keys(c.capture, channel, words, *unit_at) if unit_at else []
        late = key_lateness(c.capture, c.body['ownPace']['checkpoints']) if found else []
        if not found or any(late[n] is None for n in found): return 'a paced capture holds no paced key that can be placed at the unit'
        worst = max(late[n] for n in found)
        if worst > LATE_MS: return f'a paced capture sent the key at the unit {worst / 1000:.1f} s late'
    return None


def place(unit):
    return (unit['channel'], unit['phrase'], unit['k'])


def numbered(units):
    """The units of one page with `k`: which occurrence of its words in its channel each is."""
    seen = collections.Counter()
    for unit in units:
        unit['k'] = seen[(unit['channel'], unit['phrase'])]; seen[(unit['channel'], unit['phrase'])] += 1
    return units


def unexplained(kept, wanted=None):
    """[(port, number, unit)]: the units `wanted` names as (port, channel, number); without it, those the kept captures of the nine pages separate six against six, less the one already explained."""
    out = []
    for port in PORTS if wanted is None else sorted({port for port, _, _ in wanted}):
        if not all((kept.get(port) or {}).get(reader) for reader in (GUIDEPUP, OWN)): continue
        out += [(port, unit['number'], unit) for unit in numbered(compare.page_units(kept[port]))
                if ((port, unit['channel'], unit['number']) in wanted if wanted is not None
                    else compare.classify(unit) == compare.CAUSED and (port, unit['channel'], unit['number']) not in EXPLAINED)]
    return out


def units_in(path):
    """{(port, channel, number)} of a file of rows such as A11-1132's units.csv."""
    with open(path, encoding='utf-8', newline='') as f: units = {(int(row['port']), row['channel'], int(row['number'])) for row in csv.DictReader(f)}
    if not units: sys.exit(f'{path} names no unit')
    return units


def groups_of(kept, fresh):
    """{group: captures} of one page: the kept two, the fresh two, and the paced, which check.check counts with ours."""
    own = fresh.get(OWN) or []
    return {KEPT[GUIDEPUP]: kept[GUIDEPUP], KEPT[OWN]: kept[OWN], GUIDEPUP: fresh.get(GUIDEPUP) or [],
            OWN: [c for c in own if 'ownPace' not in c.body], PACED: [c for c in own if 'ownPace' in c.body]}


def has(values):
    return {value in HAS for value in values}


def words_at(phrases, captured):
    """What each capture has where the list `phrases` = (its words, the unit's index) has the unit."""
    recorded, i = phrases
    return [records.at_unit(recorded, i, words) for words in captured]


def third_thing(phrases, lacking, paced):
    """Whether a paced capture that lacks the unit says in its place what the side that lacks it never says. Where that side's own words differ, any other value is one of them."""
    said = set(words_at(phrases, lacking))
    return len(said) == 1 and any(word not in said for word in words_at(phrases, paced))


def judge(values, place_words=None):
    """(answer, cause, note) of one unit. `values` is {group: [value]}; `place_words(having, lacking)` says whether paced said a third thing."""
    kept_g, kept_own = has(values[KEPT[GUIDEPUP]]), has(values[KEPT[OWN]])
    fresh_g, fresh_own = has(values[GUIDEPUP]), has(values[OWN])
    if not fresh_g or not fresh_own: return NO_ANSWER, None, 'no fresh guidepup or unpaced capture'
    changed = [name for name, fresh, kept in ((GUIDEPUP, fresh_g, kept_g), (OWN, fresh_own, kept_own)) if not fresh <= kept]
    if GUIDEPUP not in changed and fresh_own == kept_g and fresh_own != kept_own: return READER, KEY_CAUSE, None
    note = f"the fresh {' and '.join(changed)} capture does not agree with the kept ones" if changed else None
    g = fresh_g if GUIDEPUP in changed else kept_g | fresh_g
    u = fresh_own if OWN in changed else kept_own | fresh_own
    if len(g) > 1 or len(u) > 1 or g == u: return NEITHER, None, note
    paced = has(values[PACED])
    if len(values[PACED]) < PACED_NEEDED: return NO_ANSWER, None, f'{len(values[PACED])} paced capture(s), {PACED_NEEDED} are needed'
    if len(paced) > 1 or (place_words and place_words(g, u)): return NEITHER, None, note
    return (TIME if paced == g else READER), None, note


def lacking_words(values, read, having_paced):
    """The words lists of the side that lacks the unit: its fresh captures, and its kept ones only where the fresh agree with them."""
    lacking = OWN if having_paced == GUIDEPUP else GUIDEPUP
    return read[lacking] + (read[KEPT[lacking]] if has(values[lacking]) <= has(values[KEPT[lacking]]) else [])


def withheld(groups, channel, cause):
    """Why the captures give no answer whatever they say, or None: the clock cut the channel, or a paced part ended on its budget where guidepup's did not."""
    if any(channels.cut(c.capture, channel) for name in (GUIDEPUP, OWN, PACED) for c in groups[name]): return 'cut by the clock: read the page again with a higher maxMs'
    if cause is None and any(ended_on_budget(c.capture, channel) for c in groups[PACED]) and not any(ended_on_budget(c.capture, channel) for c in groups[GUIDEPUP]):
        return 'a paced part ended on its budget where guidepup did not'
    return None


def reference_of(unit, lists):
    """(the words of the list the unit is numbered in, its index there), from the lists of the captures that have it."""
    for words in lists:
        found = [i for i, key in enumerate(compare.keyed(words)) if key == (unit['phrase'], unit['k'])]
        if found: return words, found[0]
    return None


def answer(unit, groups):
    """One unit's row against the page's five groups of captures."""
    channel = unit['channel']
    read = {name: [channels.channels(c.record)[channel] for c in found] for name, found in groups.items()}
    page = numbered(compare.page_units(groups))
    found = next((u for u in page if place(u) == place(unit)), None)
    ages = {name: [age_at(c.capture, channel) for c in captures] for name, captures in groups.items()}
    if found is None: return {'answer': NO_ANSWER, 'note': 'a probe of ours failed, so the channel is not compared', 'captures': {}, 'age': ages}, {}

    phrases = reference_of(unit, [words for lists in read.values() for words in lists])

    def said_third(g, u):
        if True in has(found['values'][PACED]): return False
        return third_thing(phrases, lacking_words(found['values'], read, GUIDEPUP if True in g else OWN), read[PACED])

    verdict, cause, note = judge(found['values'], said_third)
    stopped = withheld(groups, channel, cause)
    if not stopped and cause is None and verdict != NO_ANSWER and found['values'][PACED]: stopped = key_fault(groups[PACED], channel, read[PACED], phrases)
    if stopped: verdict, cause, note = NO_ANSWER, None, stopped
    row = {'answer': verdict, 'captures': {name: {'has': sum(v in HAS for v in values), 'of': len(values)} for name, values in found['values'].items()}, 'age': ages}
    row.update({key: value for key, value in (('cause', cause), ('note', note)) if value})
    words = {'unit': unit['phrase'], 'in its place': {name: words_at(phrases, lists) for name, lists in read.items()}} if phrases else {}
    return row, words


def report(kept, fresh, wanted=None):
    """(public report, words) of `kept` and `fresh`, each what check.check counted."""
    rows, words = [], {}
    for port, number, unit in unexplained(kept, wanted):
        groups = groups_of(kept[port], fresh.get(port) or {})
        row, said = answer(unit, groups)
        rows.append({'port': port, 'channel': unit['channel'], 'number': number, **row})
        words[f"{port}/{unit['channel']}/{number}"] = said
    faults = {c.name: found for by_reader in fresh.values() for c in by_reader.get(OWN, []) if 'ownPace' in c.body for found in [pace_faults(c.capture)] if found}
    return {'units': rows, 'answers': dict(collections.Counter(row['answer'] for row in rows)), 'pace not held': faults}, words


def unfinished(result, units=None):
    """Why the report cannot stand: not the number of units asked for (34), or one without one of the three answers."""
    rows, units = result['units'], UNITS if units is None else units
    out = [f'{len(rows)} units, not {units}'] if len(rows) != units else []
    return out + [f"{row['port']}/{row['channel']}/{row['number']}: {row.get('note', row['answer'])}" for row in rows if row['answer'] not in ANSWERS]


def main(argv):
    ap = argparse.ArgumentParser(prog='two_readers.pace', description=__doc__.split('\n\n')[0])
    ap.add_argument('kept'); ap.add_argument('fresh'); ap.add_argument('--kept-code', nargs='+', action='extend', required=True); ap.add_argument('--code', nargs='+', action='extend', required=True); ap.add_argument('--homes', nargs='+', required=True)
    ap.add_argument('--kept-retries', nargs='+', default=[]); ap.add_argument('--retries', nargs='+', default=[]); ap.add_argument('--out', required=True); ap.add_argument('--detail', required=True)
    ap.add_argument('--units')
    a = ap.parse_args(argv)
    counted = []
    for jobs, code, retries in ((a.kept, set(a.kept_code), a.kept_retries), (a.fresh, set(a.code), a.retries)):
        found, refused, _ = cli.counted_of(argparse.Namespace(jobs=jobs, code=code, homes=a.homes, retries=retries), records.current())
        for row in refused:
            if jobs == a.fresh: print(f"{row['capture'].name}: {'; '.join(map(public_refusal, row['reasons']))}")
        counted.append(found)
    wanted = units_in(a.units) if a.units else None
    result, words = report(*counted, wanted)
    for path, value in ((a.out, result), (a.detail, words)):
        with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1, ensure_ascii=False); f.write('\n')
    print(json.dumps({key: result[key] for key in ('answers', 'pace not held')}, indent=1))
    problems = unfinished(result, None if wanted is None else len(wanted))
    if problems: sys.exit('\n'.join(problems))


if __name__ == '__main__': main(sys.argv[1:])
