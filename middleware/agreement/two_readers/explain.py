"""Why two readers differ, as far as what is kept shows it (A11-1136): no box, no new capture.

    python3 -m two_readers.explain <page port> [<channel> <unit number>] [--jobs <dir>] [--records <dir>] [--homes <page home> ...] [--out <dir>] [--show] [--foresay <out dir>]

Run from middleware/agreement. For each unit that separates the readers it puts side by side what every kept capture says, the page's age, whether what changes follows it, what happened around it, and the page's own
code for the element. It prints evidence and never a verdict. The full text and the JSON hold page text and go under the records folder on the host; the terminal gets a summary without any (ADR 0047).

`--foresay <out dir>` (A11-1137), off by default, adds what Foresay says at each unit and its history, by `why.py`: <out dir> is a pass whose readings were recorded. It replays the page once, which takes minutes."""
import argparse, collections, json, os, sys, tempfile

import measure

from two_readers import captures, channels, compare, moments, pace, page_code, records
from two_readers.design import GUIDEPUP, OWN, READERS

RECORDS = os.path.join(os.path.expanduser('~'), '.local', 'share', 'a11ign', 'fleet-records')
PACED = 'own, paced'
NO_CAUSE = 'no cause found in what is kept'
LOOKED_AT = ('the words of every channel', "the page's age", 'a match with time', 'focus events, keys and marks', "the page's code")
DIFFERS = (compare.CANDIDATE, compare.CAUSED)
RUN = 4      # lines of the read-through that may name one thing together
SHOWN_FITS = 6
SHOWN_PLACES = 30


def group_of(capture): return PACED if 'ownPace' in capture.body else capture.reader


def identity(capture): return (capture.job, capture.port, capture.path, capture.reader, capture.box, capture.number)


def succeeded(capture): return measure.fleet_channels(capture.record) is not None


def kept(root, ports):
    """[(job folder, capture)] of every kept capture of the pages, those under a folder named `void` left out."""
    out = []
    for folder in captures.job_folders(root):
        if 'void' in os.path.relpath(folder, root).split(os.sep): continue
        try: out += [(folder, capture) for capture in captures.load_job(folder, ports)]
        except (OSError, ValueError, KeyError) as e: print(f'two_readers.explain: a job folder is left out, {type(e).__name__}: {folder}', file=sys.stderr)
    return out


def set_of(folder):
    """The nearest folder named `jobs` above a job's folder, or None."""
    above = os.path.dirname(os.path.abspath(folder))
    while os.path.basename(above) not in ('jobs', ''): above = os.path.dirname(above)
    return above if os.path.basename(above) == 'jobs' else None


def numbering_captures(found, jobs):
    """(set folder, {reader: captures}) that the units and their numbers come from: `jobs`, else the newest set with three unpaced captures of each reader."""
    sets = collections.defaultdict(lambda: {reader: [] for reader in READERS})
    for folder, capture in found:
        name = os.path.abspath(jobs) if jobs else set_of(folder)
        inside = not jobs or os.path.abspath(folder).startswith(name + os.sep) or os.path.abspath(folder) == name
        if name and inside and succeeded(capture) and group_of(capture) != PACED and capture.reader in READERS: sets[name][capture.reader].append(capture)
    need = 1 if jobs else compare.CAPTURES_A_SIDE
    usable = {name: by_reader for name, by_reader in sets.items() if all(len(by_reader[reader]) >= need for reader in READERS)}
    if not usable: raise ValueError(f'no set holds {need} unpaced captures of each reader for this page' + (f' under {jobs}' if jobs else ''))
    name = max(usable, key=lambda n: max(c.job for found_ in usable[n].values() for c in found_))
    return name, usable[name]


def units_of(by_reader):
    """{(channel, number): unit with `class` and `k`} of the set's captures."""
    units = pace.numbered(compare.page_units(by_reader))
    return {(u['channel'], u['number']): {**u, 'class': compare.classify(u)} for u in units}


class Page:
    """What is read once for all the units of one page."""
    def __init__(self, port, numbering, evidence, homes):
        seen = {}
        for capture in [*(c for found in numbering.values() for c in found), *evidence]: seen.setdefault(identity(capture), capture)
        self.port = port
        self.captures = [c for c in seen.values() if succeeded(c)]
        self.failed = sorted(c.name for c in seen.values() if not succeeded(c))
        self.read = {identity(c): channels.channels(c.record) for c in self.captures}
        self.numbering = numbering
        path = next(c.path for found in numbering.values() for c in found)
        directory = page_code.find_snapshot(port, path, homes)
        self.saved, self.no_saved = None, None if directory else 'no saved page: no home has a snapshot for this port and path'
        if directory:
            try: self.saved = page_code.SavedPage(directory)
            except (OSError, ValueError, KeyError) as e: self.no_saved = f'the saved page could not be read: {type(e).__name__}'


def place_of(unit, page):
    """(the words of the list the unit is numbered in, its index there), or None for a unit with no phrase."""
    if unit['phrase'] is None: return None
    return pace.reference_of(unit, [page.read[identity(c)][unit['channel']] for found in page.numbering.values() for c in found])


def said_at(unit, place, page):
    """[(capture, what it has at the place)] over the captures that can say: a channel cut by the clock or stopped by an error of ours says nothing."""
    out = []
    for capture in page.captures:
        if channels.cut(capture.capture, unit['channel']) or channels.failed(capture.capture, unit['channel']): continue
        words = page.read[identity(capture)][unit['channel']]
        out.append((capture, records.at_unit(place[0], place[1], words) if place else None))
    return out


def runs(words, longest):
    """(phrase or neighbouring phrases, content key) of one list."""
    for n in range(1, longest + 1):
        for i in range(len(words) - n + 1):
            chosen = words[i:i + n]
            yield ' | '.join(chosen), page_code.key(''.join(part for phrase in chosen for part in page_code.parts(phrase)))


def other_channels(unit, said, page):
    """{reader group: {channel: {phrase: captures}}} of every channel that names the same thing as the unit."""
    wanted = {page_code.key(''.join(page_code.parts(words))) for _, words in said if words} | {page_code.key(''.join(page_code.parts(unit['phrase'])))}
    wanted = {w for w in wanted if page_code.names_something(w)}
    out = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for capture in page.captures:
        for channel, words in page.read[identity(capture)].items():
            if channel == unit['channel']: continue
            for phrase in {phrase for phrase, content in runs(words, RUN if channel == 'transcript' else 1) if content in wanted}: out[group_of(capture)][channel][phrase] += 1
    return {group: {channel: dict(found) for channel, found in by_channel.items()} for group, by_channel in out.items()}


def reference_stop(unit, place, page):
    """The press, from 0, of the Tab walk that reached the unit in a capture that has it, or None."""
    if unit['channel'] != 'stops' or not place: return None
    for capture in page.captures:
        if page.read[identity(capture)]['stops'] == place[0]:
            return measure.first_lap((capture.capture.get('interaction') or {}).get('focusOrder') or [])[0][place[1]][0]
    return None


def occurrence(unit, words, listed):
    """Which time, from 0, the capture said these words at the unit's place, or None where it cannot be told."""
    said = listed.count(words)
    if said == 1: return 0
    return unit['k'] if words == unit['phrase'] and unit['k'] < said else None


def steps_of(capture, channel):
    """Our key records of the part that reads this channel; all of them where no mark says when that was."""
    start, end = moments.channel_span(capture, channel)
    return [step for step in moments.key_records(capture) if (start is None or step[0] >= start) and (end is None or step[0] <= end)]


def keys_near(capture, unit, words, listed, press):
    """(the time of the key at the unit, [(time, key)] near it) as the capture holds them: the Tab walk's presses for either reader, every key for ours."""
    if press is not None:
        presses = moments.tab_presses(capture)
        near = [(t, f'Tab {i + 1}') for i, t in enumerate(presses) if abs(i - press) <= 1]
        return (presses[press] if press < len(presses) else None), near
    steps, nth = steps_of(capture, unit['channel']), occurrence(unit, words, listed)
    found = [i for i, (_, _, phrases) in enumerate(steps) if words in phrases]
    if nth is None or nth >= len(found): return None, []
    at = found[nth]
    return steps[at][0], [(t, key) for t, key, _ in steps[max(0, at - 2):at + 3]]


def row_of(capture, unit, words, listed, press):
    """What one capture shows for the unit."""
    channel = unit['channel']
    key_at, near = keys_near(capture.capture, unit, words, listed, press)
    start, _ = moments.channel_span(capture.capture, channel)
    row = {'group': group_of(capture), 'capture': capture.name, 'worker code': (capture.capture.get('environment') or {}).get('workerCode'), 'said': words,
           'age at start s': None if start is None else moments.age_of(capture.capture, start), 'age at end s': pace.age_at(capture.capture, channel),
           'keys': [{'key': key, 'age s': moments.age_of(capture.capture, t)} for t, key in near] or moments.NO_KEY_TIMES}
    if row['group'] == PACED: row['pace'] = pace.pace_faults(capture.capture)
    return row, moments.moments_of(capture.capture, channel, key_at)


def window_of(unit, press):
    """(start, end) of what is put side by side: from the Tab before the unit's stop to the one after it, else the channel's own span."""
    def window(capture):
        if press is not None:
            presses = moments.tab_presses(capture)
            if presses: return presses[max(0, min(press - 1, len(presses) - 1))], presses[min(press + 1, len(presses) - 1)]
        return moments.channel_span(capture, unit['channel'])
    return window


def focus_names(page):
    return {e.get('name') for c in page.captures for e in ((c.capture.get('interaction') or {}).get('focusEvents') or {}).get('log') or []}


def code_for(unit, said, kind, page):
    if page.saved is None: return {'missing': [page.no_saved], 'places': [], 'on the whole page': []}
    phrases = sorted({words for _, words in said if words} | ({unit['phrase']} if unit['phrase'] else set()))
    return page.saved.for_unit(phrases, focus_names(page), kind in ('clock', 'count'))


def numbers_named(phrase):
    """The numbers a phrase, or a run of the read-through's lines, holds beside its roles (`level 3` is none of them)."""
    return tuple(sorted(n for line in phrase.split(' | ') for part in page_code.parts(line) for n in moments.VALUE.findall(part)))


def disagreement(others, rows):
    """Whether a reader that says one number at the unit says another for the same thing in another channel."""
    for group, by_channel in others.items():
        here = {numbers_named(row['said']) for row in rows if row['group'] == group and row['said']}
        if here and any(numbers_named(phrase) not in here for found in by_channel.values() for phrase in found): return True
    return False


def found_something(unit):
    follows = any(f['fit'] == f['of'] >= 4 and f['ages'][1] - f['ages'][0] > moments.ALIKE_AGES for f in unit['time'].values())
    return bool(follows or unit['side by side']['first parting'] or unit['code']['places'] or unit['code']['on the whole page'] or unit['readers disagree across channels'])


def missing_of(unit):
    out = list(unit['side by side']['missing']) + list(unit['code']['missing'])
    for group in sorted({row['group'] for row in unit['captures'] if row['keys'] == moments.NO_KEY_TIMES}): out.append(f'{group}: a capture holds no time for the keys here')
    if any(row['age at start s'] is None for row in unit['captures']): out.append("a capture holds no mark for the channel's start")
    return out


# ---- what Foresay says (A11-1137)

NO_LIST = 'Foresay has no list for this channel'
NO_PLACE = 'the unit has no phrase, so it has no place in a list'


class NoPage(Exception):
    """The pass holds no page on the port: the message has the port alone, so the terminal can have it."""


class Foresay:
    """What `why.py` gives of one page of a pass, replayed once, at the first unit that needs it; a replay that failed is told of every such unit, and not tried again. It only ever adds to a unit: whatever
    goes wrong here is told as `missing`."""
    def __init__(self, out_dir, port):
        import why      # here alone: it brings the runtime's and the pass's modules, which nothing needs without `--foresay`
        self.why, self.out_dir, self.port, self.replayed, self.failure = why, out_dir, port, None, None

    def table(self):
        """The pass's table's rows of the page, of the newest build that has it, in one round."""
        rows = self.why.page_rows(self.out_dir, self.port)
        if not rows: raise NoPage(f'the table of units holds no page on port {self.port}')
        newest = max(rows, key=self.why.version)
        return [row for row in rows if (row['build'], row['round']) == (newest['build'], newest['round'])]

    def replay(self):
        rows = self.table()
        readings = self.why.readings_of(self.out_dir)
        self.why.reading_turn.wait_while_alone('two_readers.explain')
        with tempfile.TemporaryDirectory(prefix='explain-') as work:
            records, prediction, history = self.why.replayed_page(self.out_dir, readings, rows[0], os.path.realpath(work))
        return self.why.Page(records, prediction, history, rows), rows

    def page(self):
        if self.failure: raise self.failure
        if self.replayed is None:
            try: self.replayed = self.replay()
            except (Exception, SystemExit) as e:      # replay_pass.py refuses with SystemExit
                self.failure = e
                raise
        return self.replayed

    def at(self, channel, place):
        """{said, rows, notes} of the unit at `place` (the words of its list, its index there), or {missing}, with `shown` where the terminal must not have the reason: it can quote the page (ADR 0047)."""
        if channel not in measure.CHANNELS: return {'missing': NO_LIST}
        if place is None: return {'missing': NO_PLACE}
        try: return self.said_at(channel, *place)
        except NoPage as e: return {'missing': str(e)}
        except (Exception, SystemExit) as e: return {'missing': f'{type(e).__name__}: {e}', 'shown': type(e).__name__}

    def said_at(self, channel, words, index):
        """Foresay's list is placed against the unit's as the measure places it against the fleet's."""
        page, table = self.page()
        said = page.lists.get(channel, [])
        placed = self.why.build_units.scored_places(channel, [{'expected': w, 'predicted': w} for w in words], said)
        units = [{'channel': channel, 'i': i, 'foresay_index': placed.get(i), 'foresay_text': said[placed[i]] if i in placed else None} for i in range(len(words))]
        found = self.why.answer(units[index], units, page)
        other = [self.why.OTHER_ANSWER] if page.words_differ(page.lists, channel, table) else []
        return {'said': units[index]['foresay_text'], 'rows': found['rows'], 'notes': [*other, *found['notes']]}


def foresay_lines(found, words):
    """The lines of what Foresay says at a unit; without `words`, the functions and outcomes alone."""
    out = ['6. What Foresay says']
    if 'missing' in found: return out + [f"  missing: {found['missing'] if words or 'shown' not in found else found['shown'] + ', the full output says why'}"]
    if words:
        import why
        out += [f"  {found['said']!r}" if found['said'] is not None else '  nothing', *(f'  {note}' for note in found['notes'])]
        return out + [f'  {line}' for row in found['rows'] for line in why.row_text(row).split('\n')]
    out.append(f"  {'said at this place' if found['said'] is not None else 'nothing said at this place'}; {len(found['rows'])} rows of history")
    return out + [f"  {row['outcome']['outcome']}: " + ', '.join(f"{part['function']} {part['file']}:{part['line']}" for part in row['parts']) for row in found['rows']]


def explain_unit(unit, page, foresay=None):
    place = place_of(unit, page)
    said = said_at(unit, place, page)
    press = reference_stop(unit, place, page)
    built = [row_of(capture, unit, words, page.read[identity(capture)][unit['channel']], press) for capture, words in said]
    rows = [row for row, _ in built]
    kind, values = moments.changing_value([words for _, words in said]) if said else (None, [])
    by_reader = {reader: [c.capture for c, _ in said if group_of(c) == reader] for reader in READERS}
    others = other_channels(unit, said, page)
    out = {'channel': unit['channel'], 'number': unit['number'], 'phrase': unit['phrase'], 'captures': rows, 'other channels': others, 'changes as': kind,
           'time': moments.fits(kind, [(row['group'], ages, value) for (row, ages), value in zip(built, values)]),
           'side by side': moments.side_by_side(by_reader, window_of(unit, press)), 'code': code_for(unit, said, kind, page)}
    out['readers disagree across channels'] = disagreement(others, rows)
    out['missing'] = missing_of(out)
    if not found_something(out): out['found'] = NO_CAUSE
    if foresay: out['foresay'] = foresay.at(unit['channel'], place)
    return out


def explain(port, numbering, evidence, homes, wanted=None, foresay_out=None):
    """{page, units} for the units `wanted` [(channel, number)], by default every one that separates the readers. A unit that fails is named with its error. `foresay_out` is a pass to say Foresay's side from."""
    foresay = Foresay(foresay_out, port) if foresay_out else None
    page = Page(port, numbering, evidence, homes)
    units = units_of(numbering)
    if wanted is None: wanted = [place for place, unit in units.items() if unit['class'] in DIFFERS]
    out = {'page': port, 'captures': dict(collections.Counter(group_of(c) for c in page.captures)), 'captures that did not succeed': page.failed, 'units': []}
    if page.saved: out['saved page'] = {'clock': page.saved.clock, 'timers': page.saved.timers}
    for channel, number in wanted:
        try:
            if (channel, number) not in units: raise ValueError('the set has no such unit')
            out['units'].append(explain_unit(units[(channel, number)], page, foresay))
        except Exception as e: out['units'].append({'channel': channel, 'number': number, 'error': f'{type(e).__name__}: {e}'})      # one unit's failure does not lose the others
    return out


# ---- what is written

def ages_line(rows):
    out = []
    for group in sorted({row['group'] for row in rows}):
        for moment in ('age at start s', 'age at end s'):
            ages = [row[moment] for row in rows if row['group'] == group and row[moment] is not None]
            out.append(f"{group} {moment[:-2]}: {f'{min(ages)} to {max(ages)} s' if ages else 'missing'}")
    return '; '.join(out)


def fit_line(moment, f):
    offset = f", age {f['value']} value {f['offset s']} s" if f.get('offset s') is not None else f", cut at {f['cut at s']} s" if f.get('cut at s') is not None else ''
    cannot = '; the captures cannot tell time from the reader' if f.get('cannot tell time from the reader') else ''
    return f"{moment}: {f['fit']} of {f['of']} follow the page's age{offset}; the reader's name alone fits {f['reader alone']}{cannot}"


def place_line(place, words):
    once = ' once' if place.get('once') else ''
    out = f"{place['file']} line {place['line']} column {place['column']}: {place['kind']}{once}"
    if not words: return out
    extra = ''.join(f' [{name}: {place[name]}]' for name in ('options', 'constants', 'names') if place.get(name))
    return f"{out}{extra}\n        {place['excerpt']}"


def unit_text(unit, words):
    """The lines of one unit; without `words`, none that holds page text or an address."""
    head = f"== {unit['channel']} {unit['number']}"
    if 'error' in unit: return [head, f"  failed: {unit['error'] if words else unit['error'].split(':')[0]}"]
    out = [head + (f": {unit['phrase']}" if words else '')]
    if words:
        out.append('1. What each capture has there')
        said = collections.defaultdict(list)
        for row in unit['captures']: said[(row['group'], row['said'])].append(f"{row['capture']} [{row['worker code']}]")
        out += [f'  {group}: {what!r} in {len(names)}: {", ".join(names)}' for (group, what), names in said.items()]
        out += [f'  also {group}, {channel}: {phrase!r} in {n}' for group, by_channel in unit['other channels'].items() for channel, found in by_channel.items() for phrase, n in found.items()]
    else:
        out.append(f"  {len({row['said'] for row in unit['captures']})} different things said at this place; {sum(len(found) for by in unit['other channels'].values() for found in by.values())} phrases of other channels name it"
                   + (', and a reader disagrees with itself across channels' if unit['readers disagree across channels'] else ''))
    out += ["2. The page's age", f"  {ages_line(unit['captures'])}"]
    if words: out += [f"  {row['group']} {row['capture']}: " + (row['keys'] if isinstance(row['keys'], str) else ', '.join(f"{k['key']} at {k['age s']} s" for k in row['keys'])) for row in unit['captures']]
    out += [f"  {row['capture']} did not hold its pace: {'; '.join(row['pace'])}" for row in unit['captures'] if row.get('pace')]
    out.append(f"3. Match with time: {unit['changes as'] or 'nothing changes here'}")
    out += [f'  {fit_line(moment, f)}' for moment, f in list(unit['time'].items())[:SHOWN_FITS]]
    out += side_text(unit['side by side'], words)
    out.append("5. The page's code")
    code = unit['code']
    if words and code.get('elements') is not None: out.append(f"  elements: {code['elements']}; names searched: {code['names']}; dropped as on more than {page_code.MOST_ELEMENTS_A_NAME} elements: {code['names dropped']}")
    for title, found in (('names the element', code['places']), ('on the whole page, plays, pauses or moves the focus', code['on the whole page'])):
        out.append(f'  {title}: {len(found)}')
        out += [f'    {place_line(place, words)}' for place in found[:SHOWN_PLACES]]
    out += [f'  missing: {what}' for what in (unit['missing'] if words else [])]
    if not words: out.append(f"  {len(unit['missing'])} things are missing, listed in the full output")
    if unit.get('found'): out.append(f"  {unit['found']}. Looked at: {', '.join(LOOKED_AT)}")
    if 'foresay' in unit: out += foresay_lines(unit['foresay'], words)
    return out


def side_text(side, words):
    out = ['4. Side by side']
    parting = side['first parting']
    if parting:
        shown = {k: v for k, v in parting.items() if words or k == 'at item'}
        out.append(f'  first parting: {shown}')
    else: out.append('  no parting in what both hold')
    for reader, found in side['readers'].items():
        out.append(f"  {reader}: this sequence in {found['captures with this sequence']} of {found['of']}")
        if not words: continue
        out += [f"    {item['ms']:>7} ms  {item['kind']} {item['what']}" for item in found['items']]
        out += [f"    unplaced {item['ms']:>7}  {item['what']}" for item in found.get('focus events not placed, on their own clock', [])]
    return out


def text(result, words=True):
    head = [f"page {result['page']}: captures {result['captures']}" + (f", set {result['set']}" if words and result.get('set') else ''), f"saved page: {result.get('saved page', 'missing')}",
            "units are numbered over the set's captures that succeeded; `compare` numbers over those that count, so a number can differ: check the words"]
    if words: head += [f'did not succeed, not used: {name}' for name in result['captures that did not succeed']]
    else: head.append(f"{len(result['captures that did not succeed'])} captures did not succeed and are not used")
    if not result['units']: head.append('no unit separates the readers')
    return '\n'.join(head + [line for unit in result['units'] for line in unit_text(unit, words)]) + '\n'


def inside_checkout(folder):
    above = os.path.abspath(folder)
    while True:
        if os.path.exists(os.path.join(above, '.git')): return True
        if above == os.path.dirname(above): return False
        above = os.path.dirname(above)


def write(result, out):
    """[the full text's path, the JSON's]. Raises ValueError for a folder inside a git checkout: what is written holds page text."""
    if inside_checkout(out): raise ValueError(f'{out} is inside a git checkout: the output holds page text and stays out of it (ADR 0047)')
    os.makedirs(out, exist_ok=True)
    name = '-'.join(f"{u['channel']}-{u['number']}" for u in result['units']) if len(result['units']) == 1 else 'all'
    paths = [os.path.join(out, f'{name}.txt'), os.path.join(out, f'{name}.json')]
    with open(paths[0], 'w', encoding='utf-8') as f: f.write(text(result))
    with open(paths[1], 'w', encoding='utf-8') as f: json.dump(result, f, indent=1, ensure_ascii=False); f.write('\n')
    return paths


def of_comparison(rows, counted, jobs, root, homes, out):
    """`compare`'s run of this: every unit it classes as separating the readers, on the captures it counted, into `<out>/<page>/`. Returns a line for each unit and page that could not be explained; none stops the others."""
    wanted = collections.defaultdict(list)
    for row in rows:
        if row['class'] in DIFFERS: wanted[row['port']].append((row['channel'], row['number']))
    if not wanted: return []
    evidence, failed = kept(root, set(wanted)), []
    for port, units in sorted(wanted.items()):
        try:
            result = {'set': os.path.abspath(jobs), **explain(port, counted[port], [c for _, c in evidence if c.port == port], homes, units)}
            write(result, os.path.join(out, str(port)))
        except Exception as e:      # the type alone: a message can quote the page (ADR 0047)
            failed += [f"{port} {channel} {number}: not explained, {type(e).__name__}" for channel, number in units]
            continue
        failed += [f"{port} {unit['channel']} {unit['number']}: not explained, {unit['error'].split(':')[0]}" for unit in result['units'] if 'error' in unit]
    return failed


def main(argv):
    ap = argparse.ArgumentParser(prog='two_readers.explain', description=__doc__.split('\n\n')[0])
    ap.add_argument('page', type=int); ap.add_argument('channel', nargs='?', choices=channels.CHANNELS); ap.add_argument('unit', nargs='?', type=int)
    ap.add_argument('--jobs'); ap.add_argument('--records', default=RECORDS); ap.add_argument('--homes', nargs='+'); ap.add_argument('--out'); ap.add_argument('--show', action='store_true'); ap.add_argument('--foresay', metavar='OUT_DIR')
    a = ap.parse_args(argv)
    if (a.channel is None) != (a.unit is None): ap.error('a channel and a unit number go together')
    out = a.out or os.path.join(a.records, 'explain', str(a.page))
    if inside_checkout(out): sys.exit(f'two_readers.explain: {out} is inside a git checkout: the output holds page text and stays out of it (ADR 0047)')
    found = kept(a.records, {a.page})
    if a.jobs: found += [(folder, c) for folder in captures.job_folders(a.jobs) for c in captures.load_job(folder, {a.page})]
    try: name, numbering = numbering_captures(found, a.jobs)
    except ValueError as e: sys.exit(f'two_readers.explain: {e}')
    homes = a.homes or page_code.known_homes()
    result = {'set': name, **explain(a.page, numbering, [c for _, c in found], homes, None if a.channel is None else [(a.channel, a.unit)], a.foresay)}
    paths = write(result, out)
    print(text(result, words=a.show), end='')
    print('\n'.join(paths))


if __name__ == '__main__': main(sys.argv[1:])
