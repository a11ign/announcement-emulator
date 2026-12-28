"""A11-1052, step 3: the wide set's misses by rule, over all batches at once, ordered by how many sites each rule touches. A rule's row is a symptom, not an established cause (count_misses.py decides it). Nothing here prints an
address, a port or a page's words (ADR 0047).

    python3 wide_misses.py <out coverage.json> <batch>=<batch home>...      the report's tables on stdout, the coverage's counts to the file

Each home holds its scored pass: units/units.jsonl, score/frozen/work/held-out/<build>/devtools-linux/agreement.json, accepted.json and learn-<batch>.json. There is one page a site, so pages are sites.
"""
import collections, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'results', 'dev-loop', 'a11-1048'))
import count_misses       # noqa: E402
import set_aside       # noqa: E402

NO_RULE = 'no rule found'
# a rule gets its own column by category and by builder where it touches this many sites
SPLIT_SITES = 5


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def kinds_of_pages(home, batch):
    """{port: (category, builder)} of a home's learning pages that were read."""
    learn = {p['url']: p for p in load(os.path.join(home, f'learn-{batch}.json'))['sample']}
    accepted = load(os.path.join(home, 'accepted.json'))['sample']
    # a KeyError would print the address
    if any(p['live'] not in learn for p in accepted): raise SystemExit(f'wide_misses.py: batch {batch} has a page read that its learning list does not hold')
    return {re.search(r':(\d+)/', p['url']).group(1): (p['category'], learn[p['live']]['builder']) for p in accepted}


def largest(ports):
    """The units on the three sites that hold most of them."""
    return sum(n for _, n in collections.Counter(ports).most_common(3))


def units_of(path):
    with open(path, encoding='utf-8') as lines: return [json.loads(line) for line in lines]


def tally(homes):
    """({rule: [port of each missed unit]}, [(verdict, port) of each unit left out of the figure], {port: (category, builder)} of the pages scored, {whose: missed units})."""
    missed, left, pages, whose = collections.defaultdict(list), [], {}, collections.Counter()
    for batch, home in homes.items():
        path, kinds = os.path.join(home, 'units', 'units.jsonl'), kinds_of_pages(home, batch)
        for row in units_of(path):
            port = str(row['port'])
            if port not in kinds: raise SystemExit(f'wide_misses.py: batch {batch} has units of a page that is not among its pages read')
            pages[port] = kinds[port]
            if not row['in_figure']: left.append((row['verdict'], port))
        for row in count_misses.misses(path):
            missed[count_misses.rule_of(row)].append(str(row['port']))
            whose[row['whose']] += 1
    return missed, left, pages, whose


def by_sites(missed):
    """The rules, those on most sites first; `no rule found` is no rule and is not among them."""
    return sorted((r for r in missed if r != NO_RULE), key=lambda r: (-len(set(missed[r])), -len(missed[r]), r))


def table(head, rows):
    return '\n'.join('| ' + ' | '.join(map(str, row)) + ' |' for row in [head, ['---'] * len(head), *rows])


def rules_table(missed):
    total = sum(map(len, missed.values()))
    def row(label, ports): return [label, len(ports), len(set(ports)), largest(ports), f'{100 * len(ports) / total:.1f}%' if total else '-']
    rows = [row(rule + (' (one site)' if len(set(missed[rule])) == 1 else ''), missed[rule]) for rule in by_sites(missed)]
    rows += [row(NO_RULE, missed.get(NO_RULE, [])), row('all misses', [p for ports in missed.values() for p in ports])]
    return table(['rule', 'units', 'sites', 'units on its three largest sites', 'share of all misses'], rows)


def whose_table(whose):
    """The missed units by whose the table of units says each is (agreement/units/README.md)."""
    return table(['whose', 'units'], [[name, n] for name, n in sorted(whose.items(), key=lambda item: (-item[1], item[0]))])


def left_table(left):
    """The units that are not compared, by why."""
    found = collections.defaultdict(list)
    for verdict, port in left: found[verdict].append(port)
    rows = [[why, len(ports), len(set(ports))] for why, ports in sorted(found.items(), key=lambda item: (-len(item[1]), item[0]))]
    return table(['not compared, because', 'units', 'sites'], rows + [['all not compared', len(left), len({port for _, port in left})]])


def split_table(missed, pages, which, name):
    """Sites with a miss on each widely seen rule, by the pages' category (`which` 0) or builder (1), beside the pages read of each."""
    rules = [r for r in by_sites(missed) if len(set(missed[r])) >= SPLIT_SITES]
    of = collections.Counter(kind[which] for kind in pages.values())
    hit = {r: collections.Counter(pages[port][which] for port in set(missed[r])) for r in rules}
    rows = [[value, n, *(hit[r][value] for r in rules)] for value, n in sorted(of.items(), key=lambda item: (-item[1], item[0]))]
    return table([name, 'pages', *rules], rows)


def coverage(homes):
    """set_aside.py's counts over every home's scored units, without its groups: those name pages."""
    rows = collections.defaultdict(list)
    for batch, home in homes.items():
        found = sorted(glob.glob(os.path.join(home, 'score', 'frozen', 'work', 'held-out', '*', 'devtools-linux', 'agreement.json')))
        # left out quietly, the coverage would be of fewer batches than the tables beside it
        if not found: raise SystemExit(f'wide_misses.py: batch {batch} holds no scored reading: nothing was written')
        for path in found:
            rows[os.path.basename(os.path.dirname(os.path.dirname(path)))] += load(path)['rows']
    return {'readings': set_aside.coverage(rows)['readings']}


def report(homes):
    """(the tables as markdown, coverage.json's content)."""
    missed, left, pages, whose = tally(homes)
    covered = coverage(homes)
    with_miss = len({port for ports in missed.values() for port in ports})
    lines = [f'{len(pages)} pages scored, one a site; {with_miss} of them hold a miss.', '']
    for build, c in covered['readings'].items():
        lines += [f"Chromium {build}: {c['agreed']} of {c['inFigure']} units in the figure agreed ({100 * c['agreed'] / c['inFigure']:.2f}%); {c['inFigure']} of {c['all']} units are in the figure ({100 * c['inFigure'] / c['all']:.2f}% coverage).", '']
    lines += ['## Misses by rule', '', rules_table(missed), '', '## Whose the missed units are', '', whose_table(whose), '', '## Not compared', '', left_table(left), '',
              '## By category (sites with a miss on the rule)', '', split_table(missed, pages, 0, 'category'), '', '## By page builder (sites with a miss on the rule)', '', split_table(missed, pages, 1, 'builder')]
    return '\n'.join(lines) + '\n', covered


def main(argv):
    if len(argv) < 2 or not all('=' in a for a in argv[1:]):
        print(__doc__, file=sys.stderr)
        return 2
    text, covered = report(dict(a.split('=', 1) for a in argv[1:]))
    with open(argv[0], 'w', encoding='utf-8') as f: json.dump(covered, f, indent=1); f.write('\n')
    print(text, end='')
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
