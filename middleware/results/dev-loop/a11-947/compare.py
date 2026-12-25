"""A11-947 step 3, the pass rule of proof.md: `compare.py <out>` over the folders `<out>/{alone1,alone2,beside1,beside2,beside3}-{160,159}`, each with an only-pages.json.

A page that differs between the two readings alone, or is not compared in one, is left out, in both builds, and named. Every other page must be equal in each build of each of the 3 pairs: status, agreed units, units and which
units. A page that is not compared on either side is a difference. Exit 0: all pairs equal. 1: a pair differs. 2: a reading is missing."""
import json, os, sys

KEYS = ('after', 'gained', 'lost', 'entered', 'left')
PAIRS = (('alone1', 'beside1'), ('alone2', 'beside2'), ('alone1', 'beside3'))


def pages(out, run):
    """{(build, port): what only_pages.py says of the page} of one reading."""
    found = {}
    for build in ('160', '159'):
        with open(os.path.join(out, f'{run}-{build}', 'only-pages.json'), encoding='utf-8') as f: result = json.load(f)
        for page in result['asked'] + result['guard']:
            for one in page['builds'].values(): found[build, page['port']] = one
    return found


def figure(page): return f'{page["after"].get("agreed")}/{page["after"].get("units")}' if page and 'not' not in page['after'] else 'not compared'


def difference(a, b):
    if a is None or b is None or 'not' in a['after'] or 'not' in b['after']: return 'not compared'
    return 'differs' if any(a.get(k) != b.get(k) for k in KEYS) else ''


def table(first, second, a, b, keys):
    bad = []
    for key in sorted(keys):
        why = difference(a.get(key), b.get(key))
        if why: bad.append(key)
        print(f'| {first} vs {second} | {key[0]} | {key[1]} | {figure(a.get(key))} | {figure(b.get(key))} | {why or "equal"} |')
    return bad


def main(out):
    alone = {run: pages(out, run) for run in ('alone1', 'alone2')}
    every = set(alone['alone1']) | set(alone['alone2'])
    left_out = {port for _, port in table('alone1', 'alone2', alone['alone1'], alone['alone2'], every)}
    print(f'left out, not the same alone: {sorted(left_out) or "none"}')
    kept = {key for key in every if key[1] not in left_out}
    if sys.argv[2:] == ['alone']: return 0
    differing = 0
    for first, second in PAIRS:
        try: beside = pages(out, second)
        except FileNotFoundError:      # not read yet: a pair that differed already ends the proof
            print(f'pairs that differ so far: {differing}')
            return 1 if differing else 2
        differing += bool(table(first, second, alone[first], beside, kept))
    print(f'pairs that differ: {differing} of {len(PAIRS)}; pages compared: {len({port for _, port in kept})}')
    return 1 if differing else 0


if __name__ == '__main__':
    try: sys.exit(main(sys.argv[1]))
    except FileNotFoundError as e: print(f'compare.py: {e}'); sys.exit(2)
