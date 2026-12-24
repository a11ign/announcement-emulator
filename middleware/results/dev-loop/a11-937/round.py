"""A11-937: the cases file of one round, one group on one box; and what a round's records show. Third parties' words are printed, never committed (ADR 0047).

    python3 round.py cases <out.json> <host> <id>=<port><path> ...
    python3 round.py read <job results dir>      each case: the transcript's last lines, and the first item of each structure list"""
import glob, json, os, sys

BODY = {'steps': 600, 'probeForms': False, 'probeFocus': False, 'frozenPage': {}}


def cases(out, host, pages):
    listed = [{'id': page.partition('=')[0], 'url': f'http://{host}:{page.partition("=")[2]}', 'body': BODY, 'group': 'a937'} for page in pages]
    with open(out, 'w') as f: json.dump({'cases': listed}, f, indent=1)


def read(directory):
    for path in sorted(glob.glob(os.path.join(directory, '*.a*.json'))):
        with open(path) as f: record = json.load(f)
        capture = record['capture']
        print(os.path.basename(path), record['status'], 'transcript', len(capture.get('transcript', [])), capture.get('transcript', [])[-3:], str(capture.get('error', ''))[:200])
        for name, items in capture.get('structure', {}).items():
            if isinstance(items, list) and items: print(f'    {name} {len(items)} | {items[0][:90]}')


if __name__ == '__main__':
    if sys.argv[1] == 'cases': cases(sys.argv[2], sys.argv[3], sys.argv[4:])
    else: read(sys.argv[2])
