"""The fleet records that stand for the development pages today: read by port, to tell whether a capture is of the right page and which units they hold that the clean captures do not."""
import collections, functools, json, operator, os, re

import check_pages
import measure
import round2_records
import snapshot_homes

from two_readers import channels, compare
from two_readers.design import READERS

THREE_FIRST = ((18506, 'stops', 6), (18514, 'stops', 4), (18662, 'stops', 1))
LEVEL_PAGES = (18160, 18101)
NINE = ((18164, 'links', 69), (18166, 'formFields', 0), (18519, 'formFields', 19), (18521, 'landmarks', 6), (18602, 'graphics', 3), (18627, 'links', 52),
        (18679, 'stops', 38), (18712, 'frames', 1), (18712, 'landmarks', 1))
TREE_LEVEL, NOT_KNOWN = 'tree level', 'not known'
LEVEL_1 = re.compile(r'(?:\A|, )level 1(?:,|\Z)')


def current(rounds_file=check_pages.ROUNDS, committed_only=False):
    """{port: [the first capture's record, the second's]} of every saved page's committed records (with the ones the host keeps in their place, unless `committed_only`)."""
    middleware = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(rounds_file))))
    found = {}
    for round_dir in (found_round.dir for found_round in snapshot_homes.rounds(rounds_file) if not found_round.kept):      # a kept round has no committed records
        folder = os.path.join(middleware, round_dir)
        if not os.path.exists(os.path.join(folder, 'frozen-pages.json')): continue
        for name, data in sorted(round2_records.records_in(folder, committed_only).items()):
            match = re.fullmatch(r'capture-host-(\d+)-.*\.f(\d)\.json', name)
            if match: found.setdefault(int(match[1]), []).append(json.loads(data))
    return found


def at_unit(recorded, i, captured):
    """What a capture has where the record has unit `i` of this list: the same words, other words, or nothing."""
    matched, stands = measure.matching(recorded, captured)
    return recorded[i] if i in matched else stands.get(i)


def what_was_said(recorded, i, lists):
    """For unit `i` of a record's list, over one reader's captures: what each has there, and how many have the record's words, other words or nothing."""
    said = [at_unit(recorded, i, captured) for captured in lists]
    return said, dict(collections.Counter('as the record' if s == recorded[i] else 'absent' if s is None else 'other words' for s in said))


def probe_failed(channel, record, by_reader):
    """Whether an error of ours stopped this channel in the current record or in any counted capture (A11-1122): there is then nothing to set beside anything."""
    captured = [c.capture for captures in by_reader.values() for c in captures]
    return any(channels.failed(capture, channel) for capture in [(record or {}).get('capture'), *captured])


def named_unit(port, channel, i, records, by_reader):
    """One named unit of the current record: what every counted capture of each reader has there."""
    if probe_failed(channel, records.get(port, [None])[0], by_reader): return {'port': port, 'channel': channel, 'number': i, 'captures': {}, 'words': {}, 'note': 'a probe of ours failed'}
    recorded = channels.channels(records.get(port, [None])[0]) or {}
    out = {'port': port, 'channel': channel, 'number': i, 'captures': {}, 'words': {}}
    if i >= len(recorded.get(channel, [])): return {**out, 'note': 'the current record has no such unit'}
    words = recorded[channel]
    out['words']['record'] = words[i]
    for reader, captures in by_reader.items():
        said, out['captures'][reader] = what_was_said(words, i, [channels.channels(c.record)[channel] for c in captures])
        out['words'][reader] = said
        if LEVEL_1.search(words[i]): out.setdefault('level said first', {})[reader] = sum(1 for s in said if s and measure.LEVEL_SAID_FIRST.match(s))
    out['agree among themselves'] = len({s for said in (out['words'][r] for r in by_reader) for s in said}) == 1
    return out


def level_units(port, records):
    """The units of the current record of this page that say `level 1`."""
    recorded = channels.channels(records.get(port, [None])[0]) or {}
    return [(port, channel, i) for channel, words in recorded.items() for i, said in enumerate(words) if LEVEL_1.search(said) and item_level(said)]


def item_level(said):
    """Whether the level is a list or tree view item's, which NVDA moves to the front; a heading's stays where it is."""
    parts = said.split(', ')
    return 'heading' not in parts and bool(measure.LEVEL_ROLES & set(parts))


def inserted(recorded, captured):
    """What a capture has beside the record's units: the phrases that stand for none of them."""
    _, gaps = measure.alignment(recorded, captured)
    return collections.Counter(phrase for i1, i2, j1, j2 in gaps for phrase in captured[j1 + (i2 - i1):j2])


def to_replace(port, records, by_reader, assigned):
    """The units whose counted captures all agree and differ from the current record, each with what was left over on the box that made the record."""
    recorded = channels.channels(records.get(port, [None])[0])
    if recorded is None: return []
    captured = [channels.channels(c.record) for captures in by_reader.values() for c in captures]
    out = []
    for channel, words in recorded.items():
        if any(channels.cut(c.capture, channel) for captures in by_reader.values() for c in captures) or probe_failed(channel, records[port][0], by_reader): continue
        lists = [c[channel] for c in captured]
        for i, said in enumerate(words):
            at = {at_unit(words, i, other) for other in lists}
            if len(at) != 1 or (now := at.pop()) == said: continue
            left_over = assigned.get(f'{port}/{channel}/{i}') or (TREE_LEVEL if now and measure.level_moved(said.split(', '), now.split(', ')) else NOT_KNOWN)
            out.append({'port': port, 'channel': channel, 'number': i, 'left over': left_over, 'words': {'record': said, 'captures': now}})
        added = functools.reduce(operator.and_, (inserted(words, other) for other in lists))
        for n, phrase in enumerate(added.elements()):
            left_over = assigned.get(f'{port}/{channel}/added {n}') or NOT_KNOWN
            out.append({'port': port, 'channel': channel, 'number': f'added {n}', 'left over': left_over, 'words': {'record': None, 'captures': phrase}})
    return out


def ceiling(counted):
    """How many units differ between two counted captures by the same reader: the mean over every such pair of a page, summed over the pages. `counted` is {port: {reader: captures}}."""
    totals = collections.defaultdict(float)
    units = collections.defaultdict(int)
    for port, by_reader in counted.items():
        page = compare.page_units(by_reader)
        for reader in by_reader:
            for unit in page:
                values = unit['values'][reader]
                pairs = len(values) * (len(values) - 1) / 2
                differing = sum(1 for i in range(len(values)) for j in range(i + 1, len(values)) if values[i] != values[j])
                totals[reader] += differing / pairs
                units[reader] += bool(differing)
    return {reader: {'units differing between two captures': round(totals[reader], 1), 'units that differ in any pair': units[reader]} for reader in totals}


def report(counted, records, assigned=None, banner_ports=None):
    """The five points of the plan's "The second use". `words` keys hold page text: `public` leaves them out."""
    assigned = assigned or {}
    # only the pages the comparison compares: fewer captures than it asks for agree with each other too easily
    counted = {port: by_reader for port, by_reader in counted.items() if min(len(by_reader[reader]) for reader in READERS) >= compare.CAPTURES_A_SIDE}
    def named(units): return [named_unit(port, channel, i, records, counted[port]) if port in counted else {'port': port, 'channel': channel, 'number': i, 'note': 'not compared'} for port, channel, i in units]
    replace = [row for port in sorted(counted) for row in to_replace(port, records, counted[port], assigned)]
    return {'three units': named(THREE_FIRST), 'level 1 units': named([u for port in LEVEL_PAGES for u in level_units(port, records)]), 'nine units': named(NINE), 'ceiling': ceiling(counted),
            'to replace': replace, 'to replace by what was left over': dict(collections.Counter(row['left over'] for row in replace)),
            'consent banners': {'dirty ports': sorted(banner_ports)} if banner_ports is not None else 'open: A11-1084 has not settled its rule'}


def public(value):
    """The report without any page text (ADR 0047)."""
    if isinstance(value, dict): return {k: public(v) for k, v in value.items() if k != 'words'}
    if isinstance(value, list): return [public(v) for v in value]
    return value
