"""A11-1299: strict agreement, where a unit that was not compared counts as a miss, and the lines that stand beside it: pages and whole walks with no miss, words missing and not expected, and what moved since the pass before.
Every number here is its own line. The figure of exact agreement and the coverage keep their meaning: this file reads the rows and page statuses measure.py wrote and changes neither.

    python3 strict_agreement.py against <out> [--before <out of the pass before>]      appends to <out>/dev-figure.txt what moved, from both passes' tables of units (units/units.jsonl)
    python3 strict_agreement.py exam <score dir> <results dir> <exam> <side> ...      writes strict.txt and strict.json of an exam's sides into its results folder

A count is {name: number}; None stands for `not recorded` (a pass scored before this file lacks it) and is never read as 0. Nothing here holds a page's words."""
import argparse, collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lost_pages      # noqa: E402
import measure         # noqa: E402
import sweep_plans     # noqa: E402

WALKS = ('stops',) + measure.LISTS      # a walk is one list, or the Tab walk, of one page
NOT_RECORDED = 'not recorded'
NOT_KNOWN_YET = 'not known yet: measured in step 2 of A11-1299'
MADE_UP_FIGURE = os.path.join(HERE, 'rule_pages', 'figure.json')      # A11-1298's, for the made-up pages alone
SHARE_OF_A_CLASS = re.compile(r'class|^\s+over \d|^\s+\d+\s+\d+\.\d%  ')      # the lines of dev_loop.py's and round2_records.py's texts that give a class of misses its share
MACOS = 'devtools-macos'      # the reading of an exam's macOS side (production_exam.sh `MACOS`)
MISSING = (*lost_pages.LOST, lost_pages.NO_FLEET_READING, measure.SERVED_DIFFERENTLY)
SUMS = ('units', 'compared', 'matched', 'disputed', 'unitsNotRead', 'unknownPages', 'pages', 'pagesNoMiss', 'pagesNoMissWhole', 'walks', 'walksNoMiss', 'walksNoMissWhole',
        'wordsMissing', 'phrasesMissing', 'wordsNotExpected', 'phrasesNotExpected', 'wordsUnasked')


# ---- words

def words_of(text): return collections.Counter(word for word in (part.strip(',') for part in (text or '').split()) if word)


def one_sided(said, other):
    """How many words of `said` the phrase `other` does not have, each as often as it is said."""
    return sum((words_of(said) - words_of(other)).values())


def standing_phrases(rows):
    """[(row, the phrase of Foresay's that stands against its unit, or None)] of one list's compared rows. A miss's stand-in that an `order` stop of the same walk is paired with is that stop's, and stands against nothing else."""
    taken = collections.Counter(r['predicted'] for r in rows if 'order' in r)
    found = []
    for row in rows:
        phrase = row['predicted']
        if not row['ok'] and 'order' not in row and taken[phrase]: taken[phrase] -= 1; phrase = None
        found.append((row, phrase))
    return found


def missed_words(rows):
    """{wordsMissing, phrasesMissing, wordsNotExpected, phrasesNotExpected} of the missed units among `rows`: the words only one side has, and how many phrases have any."""
    lists = collections.defaultdict(list)
    for row in rows: lists[row['address'], row['channel']].append(row)
    out = collections.Counter(wordsMissing=0, phrasesMissing=0, wordsNotExpected=0, phrasesNotExpected=0)
    for of_list in lists.values():
        for row, phrase in standing_phrases(of_list):
            if row['ok']: continue
            for name, count in (('Missing', one_sided(row['expected'], phrase)), ('NotExpected', one_sided(phrase, row['expected']))):
                out['words' + name] += count; out['phrases' + name] += bool(count)
    return dict(out)


# ---- one reading

def not_read(status, key):
    """The sum of `key` (`unitsNotRead`, `walksNotRead`) over the pages that have no row, or None where a page does not say (scored before A11-1299)."""
    unscored = [s for s in status.values() if s['status'] in ('no passive reading', 'not comparable', measure.SERVED_DIFFERENTLY)]
    return sum(s[key] for s in unscored) if all(key in s for s in unscored) else None


def with_extra(words, status):
    """`words` with the phrases of Foresay's that stand against no unit added to what was not expected, and how many of those words the capture pressed no key for; not recorded where a compared page does not list them."""
    compared = [s for s in status.values() if s['status'] in (lost_pages.COMPARED, measure.banner_state.OTHER_PAGE_STATE)]
    if any('extra' not in s for s in compared): return {**words, 'wordsNotExpected': None, 'phrasesNotExpected': None, 'wordsUnasked': None}
    extra = [of_list for s in compared for of_list in s['extra'].values()]
    return {**words, 'wordsNotExpected': words['wordsNotExpected'] + sum(e['words'] for e in extra), 'phrasesNotExpected': words['phrasesNotExpected'] + sum(e['phrases'] for e in extra),
            'wordsUnasked': sum(e['wordsUnasked'] for e in extra)}


def without_miss(rows, key):
    """(how many of `rows` grouped by `key` have a unit compared and none missed, how many of those have every unit compared)."""
    groups = collections.defaultdict(list)
    for row in rows: groups[key(row)].append(row)
    clean = [of for of in groups.values() if any(r['kind'] == sweep_plans.IN_FIGURE for r in of) and all(r['ok'] for r in of if r['kind'] == sweep_plans.IN_FIGURE)]
    return len(clean), sum(all(r['kind'] == sweep_plans.IN_FIGURE for r in of) for of in clean)


def count_reading(agreement):
    """The counts of one reading's agreement.json, and the pages of it that are missing ({address: why}) or cut short."""
    status = agreement['status']
    rows = [r for r in agreement['rows'] if r['kind'] in sweep_plans.UNIT_KINDS]
    compared = [r for r in rows if r['kind'] == sweep_plans.IN_FIGURE]
    units_left, walks_left = not_read(status, 'unitsNotRead'), not_read(status, 'walksNotRead')
    walked = [r for r in rows if r['channel'] in WALKS]
    pages_clean, pages_whole = without_miss(rows, lambda r: r['address'])
    walks_clean, walks_whole = without_miss(walked, lambda r: (r['address'], r['channel']))
    return {'units': None if units_left is None else len(rows) + units_left, 'compared': len(compared), 'matched': sum(bool(r['ok']) for r in compared),
            'disputed': sum(r['kind'] == 'fleet-differs' for r in rows), 'unitsNotRead': units_left, 'unknownPages': sum(s['status'] == lost_pages.NO_FLEET_READING for s in status.values()),
            'pages': len(status), 'pagesSeen': len(status), 'pagesNoMiss': pages_clean, 'pagesNoMissWhole': pages_whole,
            'walks': None if walks_left is None else len({(r['address'], r['channel']) for r in walked}) + walks_left, 'walksNoMiss': walks_clean, 'walksNoMissWhole': walks_whole,
            **with_extra(missed_words(compared + [r for r in rows if r['kind'] == 'fleet-differs']), status),
            'missing': {address: s['status'] for address, s in status.items() if s['status'] in MISSING},
            'cutShort': sorted(address for address, s in status.items() if s.get('finished') is False)}


def merge(parts):
    """The counts of several rounds as one. A count one part does not record, or a part that is None (a round with no counts), is not recorded for the sum."""
    out = {name: None if any(part is None or part[name] is None for part in parts) else sum(part[name] for part in parts) for name in SUMS}
    return {**out, 'pagesSeen': sum(part['pagesSeen'] for part in parts if part), 'missing': {a: why for part in parts if part for a, why in part['missing'].items()}, 'cutShort': sorted(a for part in parts if part for a in part['cutShort'])}


# ---- blocks: one for each build, reading and set

def blocks_of(rounds):
    """[{build, reading, set, rounds, counts}] of [(round name, set label, {build: {reading: counts}} or None)]. A round with no counts makes its set's blocks not recorded, for the builds and readings the others have."""
    keys = sorted({(build, reading) for _, _, counted in rounds if counted for build, readings in counted.items() for reading in readings})
    blocks = []
    for build, reading in keys:
        sets = collections.OrderedDict()
        for name, label, counted in rounds:
            if counted is None: sets.setdefault(label, []).append((name, None))
            elif reading in counted.get(build, {}): sets.setdefault(label, []).append((name, counted[build][reading]))
        blocks += [{'build': build, 'reading': reading, 'set': label, 'rounds': [name for name, _ in of], 'counts': merge([counts for _, counts in of])} for label, of in sets.items()]
    return blocks


def incomplete_lines(blocks):
    """The first lines of a report on a pass with pages missing or cut short, and none for a whole one."""
    missing = {a for b in blocks for a in b['counts']['missing']}
    short = {a for b in blocks for a in b['counts']['cutShort']}
    if not missing and not short: return []
    pages = {}
    for b in blocks: pages[b['build'], b['set']] = b['counts']['pagesSeen']      # `pages` is not recorded for a set with a round that has no counts
    total = sum(max(n for (build, label), n in pages.items() if label == of) for of in {label for _, label in pages})
    lines = [f"INCOMPLETE: {len(missing)} {'page' if len(missing) == 1 else 'pages'} missing, {len(short)} cut short of {total}"]
    for b in blocks:
        of = [f"{lost_pages.port_of(a)} ({why})" for a, why in sorted(b['counts']['missing'].items())] + [f'{lost_pages.port_of(a)} (cut short)' for a in b['counts']['cutShort']]
        if of: lines.append(f"  {b['build']} {b['reading']}, {b['set']}: {', '.join(of)}")
    return lines


def mark(text):
    """`text` with no plain percentage of agreement or coverage left: each line that had one begins with INCOMPLETE and keeps its counts. The share a class of misses has is neither, and stays."""
    lines = []
    for line in text.split('\n'):
        marked = line if SHARE_OF_A_CLASS.search(line) else re.sub(r'\d+\.\d%', 'INCOMPLETE', line)
        lines.append(line if marked == line else 'INCOMPLETE ' + marked)
    return '\n'.join(lines)


def of_total(part, whole, incomplete, at_most=False):
    """"part of whole = x%", without the percentage where the pass is incomplete."""
    if part is None or whole is None: return NOT_RECORDED
    bound = 'at most ' if at_most else ''
    if incomplete: return f'{bound}{part} of {whole}'
    return f'{bound}{part} of {whole} = ' + (f'{100 * part / whole:.1f}%' if whole else 'n/a')


def words_text(words, phrases): return NOT_RECORDED if words is None else f'{words} ({phrases} phrases)'


def not_expected_text(counts):
    """The words not expected, and of them those the capture pressed no key for, which say nothing of what NVDA would have said."""
    text = words_text(counts['wordsNotExpected'], counts['phrasesNotExpected'])
    return text if counts['wordsNotExpected'] is None else f"{text}, {counts['wordsUnasked']} of the words where NVDA was not asked"


def figure_lines(counts, incomplete):
    c = counts
    at_most = bool(c['unknownPages'])      # a page with no fleet reading has units nobody knows
    not_compared = None if c['units'] is None else c['units'] - c['compared']
    strict = of_total(c['matched'], c['units'], incomplete, at_most)
    if c['units'] is not None: strict += f" ({c['compared'] - c['matched']} missed, {not_compared} not compared, {c['disputed']} of them disputed)"
    def without(clean, of_all): return NOT_RECORDED if c[clean] is None else f"{c[clean]} of {c[of_all]} ({c[clean + 'Whole']} with everything compared)"
    lines = [f"exact agreement: {of_total(c['matched'], c['compared'], incomplete)}",
             f"coverage: {of_total(c['compared'], c['units'], incomplete, at_most)}",
             f'strict agreement: {strict}',
             f"pages with no miss: {without('pagesNoMiss', 'pages')}",
             f"walks with no miss: {without('walksNoMiss', 'walks')}",
             f"words missing: {words_text(c['wordsMissing'], c['phrasesMissing'])}",
             f"words not expected: {not_expected_text(c)}",
             f'NVDA against itself: {NOT_KNOWN_YET}',
             f'Foresay against itself: {NOT_KNOWN_YET}']
    return ['    ' + ('INCOMPLETE ' if incomplete else '') + line for line in lines]


def made_up_lines(path=MADE_UP_FIGURE):
    """The section of the made-up pages, from A11-1298's figure.json: every entry of it that counts `cases`, named by the keys it stands under. Its numbers are never added to those of real pages."""
    if not os.path.exists(path): return ['Made-up pages: none read yet']
    with open(path, encoding='utf-8') as f: figure = json.load(f)
    found = []
    def walk(value, names):
        if isinstance(value, dict) and 'cases' in value:
            found.append(f"  {' '.join(names)}: " + ', '.join(f'{k} {v}' for k, v in value.items() if isinstance(v, (int, float))))
        elif isinstance(value, dict):
            for name, inner in value.items(): walk(inner, [*names, name])
    walk(figure, [])
    return ['Made-up pages', *(found or [f'  {NOT_RECORDED}: {os.path.basename(path)} counts no cases'])]


def text_of(blocks, made_up=MADE_UP_FIGURE):
    incomplete = bool(incomplete_lines(blocks))
    lines = ['Real pages']
    for b in blocks: lines += [f"  {b['build']} {b['reading']}, {b['set']}:", *figure_lines(b['counts'], incomplete)]
    if not blocks: lines.append(f'  {NOT_RECORDED}')
    return '\n'.join([*lines, *made_up_lines(made_up)])


def report(text, blocks):
    """A report's `text` with the strict lines under it, and where the pass is incomplete its first lines saying so and no percentage left in it."""
    first = incomplete_lines(blocks)
    whole = f'{text}\n\n{text_of(blocks)}' if text else text_of(blocks)
    return '\n'.join([*first, '', mark(whole)]) if first else whole


# ---- against the pass before

def table_units(out):
    """{(round, build, reading, address, channel, i): (compared, agreed, NVDA's words)} of a pass's table of units, or None where it has none."""
    path = os.path.join(out, 'units', 'units.jsonl')
    if not os.path.exists(path): return None
    with open(path, encoding='utf-8') as f:
        return {(r['round'], r['build'], r['reading'], r['address'], r['channel'], r['i']): (bool(r['in_figure']), r['verdict'] == 'agree', r['fleet_text_1']) for r in map(json.loads, f)}


def moved(before, after):
    """{won, lost, newlyCompared, noLongerCompared, wordsChanged} between two {unit: (compared, agreed, words)}. A unit whose words from NVDA changed is counted as that alone."""
    out = dict.fromkeys(('won', 'lost', 'newlyCompared', 'noLongerCompared', 'wordsChanged'), 0)
    for key in before.keys() | after.keys():
        was, now = before.get(key), after.get(key)
        if was and now and was[2] != now[2]: out['wordsChanged'] += 1; continue
        compared_before, compared_now = bool(was and was[0]), bool(now and now[0])
        if compared_now and not compared_before: out['newlyCompared'] += 1
        elif compared_before and not compared_now: out['noLongerCompared'] += 1
        elif compared_now and was[1] != now[1]: out['won' if now[1] else 'lost'] += 1
    return out


def against_blocks(blocks, before, after):
    """[(block, moved or None)]: for each block, what moved among the rounds both tables have of its build and reading."""
    found = []
    for b in blocks:
        of = lambda units: {key: unit for key, unit in units.items() if key[1] == b['build'] and key[2] == b['reading'] and key[0] in b['rounds']}
        was, now = of(before), of(after)
        both = {key[0] for key in was} & {key[0] for key in now}
        found.append((b, moved(*({key: unit for key, unit in units.items() if key[0] in both} for units in (was, now))) if both else None))
    return found


def against_lines(out, before_out):
    """The lines of what moved since the pass in `before_out`, and the {block name: counts} of them."""
    with open(os.path.join(out, 'strict.json'), encoding='utf-8') as f: blocks = json.load(f)['blocks']
    if not before_out or os.path.realpath(before_out) == os.path.realpath(out): return ['against the pass before: no earlier pass is named, so nothing is compared'], {}
    name = os.path.basename(os.path.normpath(before_out))
    before, after = table_units(before_out), table_units(out)
    if before is None or after is None: return [f"against {name}: {NOT_RECORDED}, {'that pass' if before is None else 'this pass'} has no table of units"], {}
    lines, kept = [], {}
    prefix = 'INCOMPLETE ' if incomplete_lines(blocks) else ''
    for b, m in against_blocks(blocks, before, after):
        where = f"{b['build']} {b['reading']}, {b['set']}"
        if m is None: lines.append(f'{prefix}against {name}, {where}: no round is in both passes'); continue
        kept[where] = m
        lines.append(f"{prefix}against {name}, {where}: won {m['won']}, lost {m['lost']}, newly compared {m['newlyCompared']}, no longer compared {m['noLongerCompared']}, NVDA's words changed {m['wordsChanged']}")
    return lines, kept


def against(out, before_out):
    lines, kept = against_lines(out, before_out)
    with open(os.path.join(out, 'dev-figure.txt'), 'a', encoding='utf-8') as f: f.write('\n' + '\n'.join(lines) + '\n')
    path = os.path.join(out, 'strict.json')
    with open(path, encoding='utf-8') as f: strict = json.load(f)
    write_json(path, {**strict, 'against': {'pass': before_out or None, 'blocks': kept}})
    return lines


# ---- an exam

def write_json(path, value):
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1); f.write('\n')


def exam(score, results, name, sides):
    """strict.txt and strict.json of an exam's scored sides in `results`, and its bars.txt marked where a page is missing or cut short. Each side is a set of its own, by the reading it is of."""
    from dev_loop import LINUX, agreements      # here and not above: dev_loop reads this file
    rounds = []
    for side in sides:
        counted = {}
        for build, reading, agreement in agreements(os.path.join(score, side, 'work', 'held-out')):
            if reading == (MACOS if side == 'macos' else LINUX): counted.setdefault(build, {})[reading] = count_reading(agreement)
        rounds.append((side, f'{name}, {side} pages', counted or None))
    blocks = blocks_of(rounds)
    text = report('', blocks) + "\nagainst the pass before: none, an exam's pages were in no pass before"
    with open(os.path.join(results, 'strict.txt'), 'w', encoding='utf-8') as f: f.write(text + '\n')
    write_json(os.path.join(results, 'strict.json'), {'blocks': blocks})
    bars = os.path.join(results, 'bars.txt')
    first = incomplete_lines(blocks)
    if first and os.path.exists(bars):
        with open(bars, encoding='utf-8') as f: published = f.read()
        with open(bars, 'w', encoding='utf-8') as f: f.write('\n'.join([*first, '', mark(published)]))
    return text


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('against'); p.add_argument('out'); p.add_argument('--before')
    p = sub.add_parser('exam'); p.add_argument('score'); p.add_argument('results'); p.add_argument('name'); p.add_argument('sides', nargs='+')
    a = ap.parse_args(argv)
    if a.command == 'against': print('\n'.join(against(a.out, a.before)))
    else: print(exam(a.score, a.results, a.name, a.sides))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
