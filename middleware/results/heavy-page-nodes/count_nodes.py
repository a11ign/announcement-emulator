"""A11-662: for each page of an AE_RECORD recording, how many focus moves (`focusin`) reached the predictor with a DOM node (`backendNodeId`) and how many without, by how the browser's answer ended (`resolution`); and, for the moves that
timed out, how many had the page's tree being read as they were asked (`readInFlight`), which stages had answered, and the median and 90th percentile of each stage's `resolveMs`.

    python3 count_nodes.py recording.jsonl [more.jsonl ...]      prints the table, and the JSON with --json"""
import collections, json, sys

STAGES = ('element', 'root', 'node', 'ax', 'subtree', 'relatives', 'described')


def percentile(values, share):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))] if ordered else None


def focus_moves(lines):
    """The `focusin` events a recording holds, as the runtime told them."""
    for line in lines:
        if '"focusin"' not in line: continue
        try: row = json.loads(line)
        except ValueError: continue
        body = row.get('body') if isinstance(row, dict) else None
        if isinstance(body, dict) and body.get('e') == 'focusin': yield body


def count(moves):
    pages = {}
    for move in moves:
        page = pages.setdefault(move.get('pageUrl') or '(unknown)', {'moves': 0, 'withNode': 0, 'byResolution': collections.Counter(), 'timeout': {'moves': 0, 'readInFlight': 0, 'answered': collections.Counter(), 'times': collections.defaultdict(list)}})
        page['moves'] += 1; page['withNode'] += move.get('backendNodeId') is not None
        how = move.get('resolution') or 'none'
        page['byResolution'][how] += 1
        if how != 'timeout': continue
        lost = page['timeout']; lost['moves'] += 1; lost['readInFlight'] += bool(move.get('readInFlight'))
        for stage, ms in (move.get('resolveMs') or {}).items(): lost['answered'][stage] += 1; lost['times'][stage].append(ms)
    return {url: summary(page) for url, page in pages.items()}


def summary(page):
    lost = page['timeout']
    return {'moves': page['moves'], 'withNode': page['withNode'], 'byResolution': dict(page['byResolution']),
            'timeout': {'moves': lost['moves'], 'readInFlight': lost['readInFlight'], 'answered': {s: lost['answered'][s] for s in STAGES if lost['answered'][s]},
                        'medianMs': {s: percentile(lost['times'][s], 0.5) for s in STAGES if lost['times'][s]}, 'p90Ms': {s: percentile(lost['times'][s], 0.9) for s in STAGES if lost['times'][s]}}}


def main(argv):
    paths = [a for a in argv if not a.startswith('--')]
    if not paths: sys.exit(__doc__)
    def lines():
        for path in paths:
            with open(path, encoding='utf-8') as handle: yield from handle
    counted = count(focus_moves(lines()))
    if '--json' in argv: print(json.dumps(counted, indent=1, sort_keys=True)); return
    for url, page in sorted(counted.items()):
        print(f'{page["withNode"]} of {page["moves"]} with a node  {page["byResolution"]}  {url}')
        if page['timeout']['moves']: print(f'    timeout: {page["timeout"]}')


if __name__ == '__main__': main(sys.argv[1:])
