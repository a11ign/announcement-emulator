"""Which pages a round of the agreement runs on (round 2: A11-584, round 3: A11-612), by a rule that is a function of the candidates and of their DOM, and of nothing the emulator or the fleet said about them.

    python3 select_round_pages.py <chrome executable> <held-out-pages.json> [--round <round dir>] [--candidates <candidates.json>] [--quota <n>] [--most <n>]

`--round` is the round's folder (default round 2's, middleware/results/agreement-round-2), read from the repository root or from where this is run; its `candidates.json` is the default candidates, its `rule.md` is the rule
the sample names, and it is the one folder of middleware/results/ whose addresses exclude nothing. `--quota` (default 5) and `--most` (default 30) are the rule's two numbers: round 3 takes 6 and at most 35.

The rule, fixed and committed before any candidate is opened (results/agreement-round-<n>/rule.md):
  1. the candidates are `candidates.json`: `{url, category, why}`, in five categories, no two on one host;
  2. one is dropped when its host (lower-cased, without a leading `www.`) is the host of any address the emulator was fitted or fixed on (`excluded_hosts`);
  3. within a category the candidates are put in the order of the SHA-256 of their address, read as a number (select_pages.py's order), and each is opened: it is kept when its DOM has at least ten tab
     stops and a text field (dom_check.mjs, round 1's test). What it holds is read by opening it once more (dom_features.mjs);
  4. the first `quota` (five) kept in each category are taken;
  5. while a feature is on fewer than three of the pages taken, the next kept candidate with that feature is taken, the categories tried in turn and each category's order kept, up to `most` (thirty) pages. A feature
     still short then is recorded as short.
Every candidate that is not taken is listed with the reason. Fewer than twenty pages is for the caller to mend, by adding candidates and running this again."""
import argparse, collections, concurrent.futures, glob, hashlib, json, os, re, subprocess, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import banner_state       # noqa: E402
import select_pages       # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ROUND = 'middleware/results/agreement-round-2'
CATEGORIES = ('gov', 'education', 'commerce', 'news', 'app-like')
FEATURES = ('tables', 'forms', 'long lists', 'dialogs', 'live regions')
QUOTA, COVERAGE, MOST, FEWEST = 5, 3, 30, 20
# where an address the emulator was fitted or fixed on is written down (beside banner_state.BANNER_PAGES, and every JSON file of an earlier result)
FITTED_ON = ('q3/results/corpus.json', 'q3/results/gate/corpus-run.json', 'middleware/agreement/not-held-out.json', 'middleware/sample-suite/tests/banner/pages.ts', 'middleware/sample-suite/tests/banner/dismiss.json')
ADDRESS = re.compile(r'https?://[^\s"\'\\<>)`]+')


def rule_of(round_dir):
    """The rule file of a round folder, as the sample names it: relative to `middleware/`."""
    return os.path.relpath(os.path.join(ROOT, round_dir, 'rule.md'), os.path.join(ROOT, 'middleware'))


def round_dir_of(path):
    """The round folder a `--round` names, as a path from the repository root: given from the root, from `middleware/` or as an absolute path."""
    for base in (os.getcwd(), os.path.join(ROOT, 'middleware'), ROOT):
        found = os.path.relpath(os.path.abspath(os.path.join(base, path)), ROOT)
        if os.path.isdir(os.path.join(ROOT, found)): return found
    raise ValueError(f'no round folder {path}')


def host_of(address): return (urllib.parse.urlsplit(address).hostname or '').removeprefix('www.')


def order(address): return int(hashlib.sha256(address.encode()).hexdigest(), 16)


def sources(root=ROOT, round_dir=ROUND):
    """The files whose addresses exclude a host. This round's own folder is not one: it holds the pages themselves. Every other round's is, so a later round excludes the pages and hosts of each earlier one."""
    results = glob.glob(os.path.join(root, 'middleware/results/**/*.json'), recursive=True)
    suites = glob.glob(os.path.join(root, 'middleware/sample-suite/tests/**/pages.json'), recursive=True)
    own = os.path.join(root, round_dir) + os.sep
    return sorted({*(os.path.join(root, path) for path in FITTED_ON), *(path for path in results if not path.startswith(own)), *suites})


def excluded_hosts(root=ROOT, round_dir=ROUND):
    """{host: where an address of it is written down (the first place found)}."""
    found = {}
    for path in sources(root, round_dir):
        with open(path, encoding='utf-8') as f: text = f.read()
        for address in ADDRESS.findall(text): found.setdefault(host_of(address), os.path.relpath(path, root))
    for address in banner_state.BANNER_PAGES: found.setdefault(host_of(address), 'middleware/agreement/banner_state.py')
    found.pop('', None)
    return found


def in_order(candidates, excluded):
    """({category: [candidate, ...] in the rule's order}, [the rejected, for their host])."""
    strangers = sorted({c['category'] for c in candidates} - set(CATEGORIES))
    if strangers: raise ValueError(f'not a category of the rule: {strangers}')
    doubled = [h for h, n in collections.Counter(host_of(c['url']) for c in candidates).items() if n > 1]
    if doubled: raise ValueError(f'two candidates on one host: {sorted(doubled)}')
    rejected = [{'url': c['url'], 'category': c['category'], 'why': f'its host is one the emulator was fitted or fixed on ({excluded[host_of(c["url"])]})'} for c in candidates if host_of(c['url']) in excluded]
    open_to = {category: sorted((c for c in candidates if c['category'] == category and host_of(c['url']) not in excluded), key=lambda c: order(c['url'])) for category in CATEGORIES}
    return open_to, rejected


def refusal(check):
    """Why a checked page is not kept, or None."""
    if 'error' in check: return f'not opened: {check["error"]}'
    if not select_pages.passes(check): return 'fewer than %d tab stops or no text field' % select_pages.MIN_TAB_STOPS
    return None


def sample_entry(candidate, check, place, reason):
    return {'url': candidate['url'], 'address': candidate['url'], 'category': candidate['category'], 'order': place, 'reason': reason,
            **{k: check[k] for k in ('features', 'consent', 'tabStops', 'textFields', 'title')}}


def cover(kept, taken, checks, most=MOST):
    """The kept candidates added for feature coverage, as [(candidate, feature)] in the order taken, up to `most` pages in all. `kept` is {category: [candidate, ...]}, `taken` the addresses the quota took."""
    taken, added, turn = list(taken), [], 0

    def short(feature): return sum(feature in checks[u]['features'] for u in taken) < COVERAGE

    def next_with(feature):
        for step in range(len(CATEGORIES)):
            at = (turn + step) % len(CATEGORIES)
            for c in kept[CATEGORIES[at]]:
                if c['url'] not in taken and feature in checks[c['url']]['features']: return c, at
        return None

    moved = True
    while moved:
        moved = False
        for feature in FEATURES:
            if len(taken) >= most or not short(feature): continue
            found = next_with(feature)
            if not found: continue
            candidate, at = found
            taken.append(candidate['url']); added.append((candidate, feature)); turn, moved = at + 1, True
    return added


def select(candidates, excluded, checks, quota=QUOTA, most=MOST):
    """(sample, rejected, the features still short). `checks` is {address: what dom_check.mjs and dom_features.mjs read, or {'error': ...}} for every candidate on a host that is not excluded."""
    open_to, rejected = in_order(candidates, excluded)
    kept, places = {category: [] for category in CATEGORIES}, {}
    for category, listed in open_to.items():
        for place, c in enumerate(listed, 1):
            places[c['url']] = place
            why = refusal(checks[c['url']])
            if why: rejected.append({'url': c['url'], 'category': category, 'why': why, **{k: checks[c['url']][k] for k in ('tabStops', 'textFields') if k in checks[c['url']]}})
            else: kept[category].append(c)
    quota_taken = [c for category in CATEGORIES for c in kept[category][:quota]]
    added = cover(kept, [c['url'] for c in quota_taken], checks, most)
    reasons = {**{c['url']: 'quota' for c in quota_taken}, **{c['url']: f'coverage: {feature}' for c, feature in added}}
    sample = [sample_entry(c, checks[c['url']], places[c['url']], reasons[c['url']]) for c in [*quota_taken, *(c for c, _ in added)]]
    rejected += [{'url': c['url'], 'category': category, 'why': 'kept by the DOM test and not taken: the quota of its category was full, and no feature that was short asked for it'}
                 for category in CATEGORIES for c in kept[category] if c['url'] not in reasons]
    short = [feature for feature in FEATURES if sum(feature in page['features'] for page in sample) < COVERAGE]
    return sample, rejected, short


def failure(stderr):
    """The line of a failed node run that says what failed: its error, not the version Node prints last."""
    lines = [line.strip() for line in re.sub(r'\x1b\[[0-9;]*m', '', stderr).splitlines() if line.strip()]
    return next((line for line in lines if re.match(r'(\w+\.)*\w*Error\b|\w+\.\w+: ', line)), lines[-1] if lines else '')


def read_dom(script, address, chrome):
    done = subprocess.run(['node', os.path.join(HERE, script), address, chrome], capture_output=True, text=True, timeout=120, cwd=os.path.join(ROOT, 'middleware'))
    if done.returncode: raise RuntimeError(failure(done.stderr) or f'{script} failed')
    return json.loads(done.stdout)


def check(address, chrome, read=read_dom):
    """What the rule reads of one candidate: round 1's test, and only for a page that passes it, its features."""
    try:
        counts = read('dom_check.mjs', address, chrome)
        if not select_pages.passes(counts): return counts
        return {**counts, **read('dom_features.mjs', address, chrome)}
    except (RuntimeError, subprocess.TimeoutExpired) as e: return {'error': (str(e).strip().splitlines() or ['failed'])[0][:160]}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('chrome'); ap.add_argument('out'); ap.add_argument('--round', default=ROUND, help="the round's folder"); ap.add_argument('--candidates', help="default: the round's candidates.json")
    ap.add_argument('--quota', type=int, default=QUOTA); ap.add_argument('--most', type=int, default=MOST); ap.add_argument('--at-once', type=int, default=4)
    a = ap.parse_args(argv)
    round_dir = round_dir_of(a.round)
    with open(a.candidates or os.path.join(ROOT, round_dir, 'candidates.json'), encoding='utf-8') as f: candidates = json.load(f)['candidates']
    excluded = excluded_hosts(ROOT, round_dir)
    open_to, _ = in_order(candidates, excluded)
    addresses = [c['url'] for listed in open_to.values() for c in listed]
    with concurrent.futures.ThreadPoolExecutor(a.at_once) as pool: checks = dict(zip(addresses, pool.map(lambda address: check(address, a.chrome), addresses)))
    sample, rejected, short = select(candidates, excluded, checks, a.quota, a.most)
    used = {host: excluded[host] for host in sorted({host_of(c['url']) for c in candidates} & set(excluded))}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump({'rule': rule_of(round_dir), 'candidates': len(candidates), 'excludedHosts': {'all': sorted(excluded), 'candidatesDropped': used}, 'short': short, 'sample': sample, 'rejected': rejected}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print(f'{len(sample)} pages taken, {len(rejected)} candidates not, of {len(candidates)}; features still short: {", ".join(short) or "none"}')
    if len(sample) < FEWEST: print(f'fewer than {FEWEST} pages: add candidates to the short categories and run this again'); return 1
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
