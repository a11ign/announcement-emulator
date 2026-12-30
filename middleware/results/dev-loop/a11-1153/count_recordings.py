"""A11-1153, run once: the two signs as the recordings of a reading hold them, for readings made before a report named its lost keys and before the walk noted a page going away.

    python3 -I count_recordings.py <folder of one build's reading> ...      each holds batches/<name>/recording-*.jsonl.gz and records-*.json (or is such a batch)

Prints, for each folder: the pages whose tab got another document before its last Tab press, and the key presses the runtime lost, by key name (each `lost` record matched to the recording's keydown by time).
Ports, counts and key names only: no page text (ADR 0047). A key that types a character is counted as `character`."""
import collections, glob, gzip, json, os, sys, urllib.parse


def key_name(body):
    key = body.get('key') or ''
    if len(key) == 1: return 'character'
    return 'Shift+Tab' if key == 'Tab' and body.get('shift') else key


def port(url): return str(urllib.parse.urlsplit(url or '').port)


def events(recording):
    with gzip.open(recording, 'rt', encoding='utf-8') as f:
        for line in f:
            if line.startswith('{"k": "page"') or line.startswith('{"k":"page"'): yield json.loads(line)['body']


def count(batch, lost_names, moved):
    """Adds a batch's lost presses to `lost_names` {port: Counter} and its changes of document to `moved` [(port, seconds, before the first Tab)]."""
    pressed = {}
    for recording in glob.glob(os.path.join(batch, 'recording-*.jsonl.gz')):
        docs, tabs, changes, first_seen, address = {}, {}, collections.defaultdict(list), {}, {}
        for body in events(recording):
            page = body.get('page')
            if body['e'] == 'keydown':
                pressed[body['t']] = key_name(body)
                if body.get('key') == 'Tab': tabs.setdefault(page, []).append(body['t'])
            if not body.get('doc'): continue      # a frame's own events carry none
            first_seen.setdefault(page, body['t']); address.setdefault(page, body.get('pageUrl'))
            if page in docs and docs[page] != body['doc']: changes[page].append(body['t'])
            docs[page] = body['doc']
        for page, times in changes.items():
            for t in times:
                if page in tabs and t < tabs[page][-1]: moved.append((port(address[page]), round((t - first_seen[page]) / 1000, 1), t <= tabs[page][0]))
    for path in glob.glob(os.path.join(batch, 'records-*.json')):
        with open(path, encoding='utf-8') as f: records = json.load(f)
        for record in records:
            if record.get('kind') == 'lost' and record.get('event') == 'keydown': lost_names[port(record.get('url'))][pressed.get(record['t'], 'not in the recording')] += 1


def main(folders):
    for folder in folders:
        lost_names, moved = collections.defaultdict(collections.Counter), []
        batches = sorted(glob.glob(os.path.join(folder, 'batches', '*'))) or [folder]
        for batch in batches: count(batch, lost_names, moved)
        print(f'{folder}: {len(batches)} batches')
        print(f'  another document before the last Tab: {sorted(set(moved)) or "none"}')
        print(f'  lost key presses: { {p: dict(c) for p, c in sorted(lost_names.items())} or "none"}')


if __name__ == '__main__': main(sys.argv[1:])
