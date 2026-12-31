"""Every unit of every page, sorted by the first class that fits (A11-1050): not asked of both, alike, the page, candidate. A unit is one phrase and which occurrence of it this is in its channel.
A probe that an error of ours stopped in any capture of the page is listed by name, and its channels are not asked of both and give no unit (A11-1122)."""
import collections, itertools, random, statistics

import measure

from two_readers import captures, channels, reasons

NOT_ASKED, ALIKE, THE_PAGE, CANDIDATE, CAUSED = 'not asked of both', 'alike', 'the page', 'candidate', 'caused by a reader'
PRESENT, ABSENT, IN_PLACE, MOVED = 'present', 'absent', 'in place', 'moved'
CAPTURES_A_SIDE = 3
AGAIN = 3      # more captures a reader of every candidate page
SEPARATED = CAPTURES_A_SIDE + AGAIN
CHANCE = 0.01
DRAWS = 20000
SEED = 1050


def keyed(phrases):
    """[(phrase, k)]: the k-th time, from 0, the phrase is in the list."""
    seen = collections.Counter()
    out = []
    for phrase in phrases:
        out.append((phrase, seen[phrase])); seen[phrase] += 1
    return out


def reference(lists):
    """The order the units of one channel are numbered in: the list most captures have (the first by its words on a tie), then what only others have."""
    counts = collections.Counter(tuple(words) for words in lists)
    modal = min(counts, key=lambda words: (-counts[words], words))
    units = keyed(modal)
    seen = set(units)
    for words in sorted(counts):
        for unit in keyed(words):
            if unit not in seen: seen.add(unit); units.append(unit)
    return units, list(modal)


def values_of(channel, units, modal, words):
    """What one capture has of each unit. For the Tab walk the order counts too, as `measure.stop_order` reads it."""
    here = set(keyed(words))
    out = [PRESENT if unit in here else ABSENT for unit in units]
    if channel == 'stops':
        order = measure.stop_order(modal, words)
        for i, (state, _) in enumerate(order): out[i] = {measure.AGREED: IN_PLACE, measure.ORDER: MOVED, measure.MISS: ABSENT}[state]
        out[len(order):] = [IN_PLACE if v == PRESENT else v for v in out[len(order):]]
    return out


def failed_probes(by_reader):
    """{`observed` entry: {reader: {captures, steps}}} of the probes of one page that an error of ours stopped in any capture."""
    found = collections.defaultdict(lambda: collections.defaultdict(list))
    for reader, captures in by_reader.items():
        for capture in captures:
            for name, why in measure.failed_probes(capture.capture).items(): found[name][reader].append(why['step'])
    return {name: {reader: {'captures': len(steps), 'steps': sorted(set(steps))} for reader, steps in readers.items()} for name, readers in sorted(found.items())}


def page_units(by_reader):
    """[{channel, number, phrase, values {reader: [value]}, cut {reader: captures}}] of one page's counted captures."""
    read = {reader: [channels.channels(c.record) for c in captures] for reader, captures in by_reader.items()}
    out = []
    failed = failed_probes(by_reader)
    for channel in channels.CHANNELS:
        if channels.OBSERVED.get(channel) in failed: continue
        lists = [one[channel] for found in read.values() for one in found]
        cut = {reader: sum(channels.cut(c.capture, channel) for c in by_reader[reader]) for reader in by_reader}
        if not any(lists):      # nothing was said: a channel the clock cut is still not alike, and stands as one unit with no phrase
            if any(cut.values()): out.append({'channel': channel, 'number': 0, 'phrase': None, 'cut': cut, 'values': {reader: [ABSENT] * len(by_reader[reader]) for reader in by_reader}})
            continue
        units, modal = reference(lists)
        values = {reader: [values_of(channel, units, modal, one[channel]) for one in read[reader]] for reader in by_reader}
        out += [{'channel': channel, 'number': i, 'phrase': phrase, 'cut': cut, 'values': {reader: [v[i] for v in values[reader]] for reader in by_reader}} for i, (phrase, _) in enumerate(units)]
    return out


def classify(unit):
    """The first class that fits. A sweep the clock cut is never called alike, whichever side it was."""
    if any(unit['cut'].values()): return NOT_ASKED
    sides = [set(values) for values in unit['values'].values()]
    if any(len(side) > 1 for side in sides): return THE_PAGE
    if len(set().union(*sides)) == 1: return ALIKE
    return CAUSED if min(len(v) for v in unit['values'].values()) >= SEPARATED else CANDIDATE


def pair_keys(captures):
    """A key that pairs the two readers' captures of one page: the box, and which of that box's captures it is."""
    seen = collections.Counter()
    out = []
    for capture in captures:
        out.append((capture.box, seen[capture.box])); seen[capture.box] += 1
    return out


def swaps(by_reader, units):
    """For one page, the statistic under every way of swapping the two readers' labels within each box: the sum over the page's units of how far apart the two readers' counts of each value are. The first is as read."""
    first, second = by_reader
    keys = {reader: pair_keys(by_reader[reader]) for reader in by_reader}
    paired = sorted(set(keys[first]) & set(keys[second]))
    at = {reader: {key: i for i, key in enumerate(keys[reader])} for reader in by_reader}
    out = []
    for pattern in itertools.product((False, True), repeat=len(paired)):
        total = 0
        for unit in units:
            difference = collections.Counter()
            for reader, sign in ((first, 1), (second, -1)):
                for i, value in enumerate(unit['values'][reader]): difference[value] += sign
            for key, swapped in zip(paired, pattern):
                if swapped:
                    difference[unit['values'][first][at[first][key]]] -= 2
                    difference[unit['values'][second][at[second][key]]] += 2
            total += sum(map(abs, difference.values()))
        out.append(total)
    return out


def how_often(pages, draws=DRAWS, seed=SEED):
    """{channel: {chance, units}}: whether the readers differ from each other, on the units that vary, more often than labels swapped at random would. `pages` is [(by_reader, units)]."""
    tables = collections.defaultdict(list)
    units = collections.Counter()
    for by_reader, found in pages:
        varying = collections.defaultdict(list)
        for unit in found:
            if classify(unit) == THE_PAGE: varying[unit['channel']].append(unit)
        for channel, chosen in varying.items():
            tables[channel].append(swaps(by_reader, chosen)); units[channel] += len(chosen)
    out = {}
    for channel, found in sorted(tables.items()):
        rng = random.Random(seed)
        as_read = sum(table[0] for table in found)
        at_least = sum(sum(rng.choice(table) for table in found) >= as_read for _ in range(draws))
        out[channel] = {'chance': (at_least + 1) / (draws + 1), 'units': units[channel]}
    return out


def seconds_a_page(counted, names):
    """{side: {pages: {port: median seconds}, overall: the median of those}} of the counted captures, from each capture's start to its end."""
    out = {}
    for reader in names:
        pages = {port: statistics.median(c.seconds for c in by_reader[reader]) for port, by_reader in sorted(counted.items()) if by_reader[reader]}
        out[reader] = {'pages': pages, 'overall': statistics.median(pages.values()) if pages else None}
    return out


def verdict(classes, failed=None):
    """A page's one word: apart where a reader may be the cause, else not asked of both where a probe of ours failed, else cut where the clock was, else whether the page moved."""
    if classes[CANDIDATE] or classes[CAUSED]: return 'apart'
    if failed: return NOT_ASKED
    if classes[NOT_ASKED]: return 'cut by the clock'
    return 'varies' if classes[THE_PAGE] else 'alike'


def capture_names(by_reader, not_counted):
    """Every capture of one page, counted or not: what a person's reason can name as its evidence."""
    return sorted(c.name for c in [*(c for found in by_reader.values() for c in found), *(row['capture'] for row in not_counted)])


def failure_messages(not_counted):
    """{capture's name: what failed} where the public report says less than that."""
    said = {row['capture'].name: '; '.join(why for why in row['reasons'] if reasons.public_refusal(why) != why) for row in not_counted}
    return {name: why for name, why in said.items() if why}


def worker_codes(counted, names):
    """{side: {worker code: counted captures}}."""
    return {name: dict(sorted(collections.Counter(str(c.worker_code) for by_side in counted.values() for c in by_side[name]).items())) for name in names}


def compare(counted, ports, draws=DRAWS, a_side=CAPTURES_A_SIDE, refused=(), sides=captures.Sides(), pressed=None):
    """The comparison of the design's pages. `counted` is {port: {side: [capture]}}, check's split by `sides`, `refused` check's, `ports` the pages, `a_side` the counted captures a side a page needs to be compared, `pressed` a keys.Keys where `--keys` was given.
    Returns (public report, words {port/channel/number: phrase} and {failed capture's name: its message})."""
    pages, rows, words, read, failures, names = {}, [], {}, [], [], {}
    for port in ports:
        by_reader = counted.get(port) or {side: [] for side in sides.names}
        not_counted = [row for row in refused if row['capture'].port == port and sides.holds(row['capture'])]
        names[port] = capture_names(by_reader, not_counted)
        words.update(failure_messages(not_counted))
        if min(len(by_reader[side]) for side in sides.names) < a_side:
            counts = {side: len(by_reader[side]) for side in sides.names}
            pages[port] = {'verdict': 'not compared', 'captures': counts, 'reason': reasons.left_out(counts, a_side, not_counted)}
            continue
        units = page_units(by_reader)
        failed = failed_probes(by_reader)
        failures += [{'port': port, 'probe': name, 'readers': readers} for name, readers in failed.items()]
        read.append((by_reader, units))
        classes, not_alike, said_before = collections.Counter(), [], collections.Counter()
        for unit in units:      # `k`: which time, from 0, the channel says the unit's words
            unit['k'] = said_before[unit['channel'], unit['phrase']]
            said_before[unit['channel'], unit['phrase']] += 1
        given = iter(reasons.of_units([unit for unit in units if classify(unit) != ALIKE], by_reader, sides, units, pressed))
        for unit in units:
            found = classify(unit)
            classes[found] += 1
            if found == ALIKE: continue
            kind, reason = next(given)
            not_alike.append((unit, kind, reason))
            rows.append({'port': port, 'channel': unit['channel'], 'number': unit['number'], 'class': found, 'values': {r: dict(collections.Counter(v)) for r, v in unit['values'].items()}, 'cut': unit['cut'],
                         'words hash': reasons.words_hash(unit['phrase'], unit['k']), 'reason': reason})
            words[f"{port}/{unit['channel']}/{unit['number']}"] = unit['phrase']
        pages[port] = {'verdict': verdict(classes, failed), 'units': dict(classes)}
        if pages[port]['verdict'] != ALIKE: pages[port]['reason'] = reasons.of_page(not_alike, by_reader)
    often = how_often(read, draws)
    report = {'pages': pages, 'verdicts': dict(collections.Counter(p['verdict'] for p in pages.values())), 'units': dict(sum((collections.Counter(p.get('units', {})) for p in pages.values()), collections.Counter())),
              'differences': rows, 'failed probes': failures, 'read again': sorted({row['port'] for row in rows if row['class'] == CANDIDATE}), 'how often': often,
              'worker codes': worker_codes(counted, sides.names),
              'channels not put down to the page': [channel for channel, found in often.items() if found['chance'] <= CHANCE], 'seconds a page': seconds_a_page(counted, sides.names),
              'captures': names}
    return report, words
