"""A11-1052: the wide set (results/wide-set-1/rule.md): what exam 8's tools do not do. Split a batch's passing pages into learning and sealed ones, name each page's builder, check that each capture started
new, and deal the learning pages into fleet jobs. Nothing here prints an address: a sealed page is named nowhere but in its own folder.

    python3 wide_set.py split  <batch> <batch home> <results dir> <sealed dir>                    learn-<batch>.json to the home and its counts and SHA-256 to split-<batch>.json; the sealed pages' list, snapshots and HARs to <sealed dir>; the home's frozen-pages-real.json keeps the learning pages
    python3 wide_set.py parts  <frozen-pages-real.json> <sealed dir> <out dir> --size <n> [--first <n>]   part-<i>.json for `fleet capture submit --pages`, categories in turn
    python3 wide_set.py starts <records dir>...                                                    how many captures started with a new NVDA and browser; exits 1 unless all did
"""
import argparse, collections, glob, hashlib, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import production_exam as exam       # noqa: E402

SEED = 'wide-set-1:'
SEALED_EVERY = 5
# the pages of all batches together, learning and sealed (400 and 100)
MOST_IN_ALL = 500
SEALED_LIST = 'list.json'
NONE, OTHER = 'none recognised', 'other generator'
# a generator tag or an asset address -> the builder's name. A closed list: nothing a page says is committed.
BUILDERS = (
    ('WordPress', r'wordpress', r'/wp-(content|includes)/'),
    ('Drupal', r'drupal', r'/sites/(default|all)/(files|themes|modules)/|/core/misc/drupal'),
    ('TYPO3', r'typo3', r'/typo3(conf|temp)/|/_assets/[0-9a-f]{32}/'),
    ('Joomla', r'joomla', r'/media/(jui|system)/js/'),
    ('Shopify', r'shopify', r'cdn\.shopify\.com|/cdn/shop/'),
    ('Wix', r'wix\.com', r'static\.(wixstatic|parastorage)\.com'),
    ('Squarespace', r'squarespace', r'static1\.squarespace\.com|assets\.squarespace\.com'),
    ('Webflow', r'webflow', r'website-files\.com|webflow\.(com|io)/'),
    ('HubSpot', r'hubspot', r'/hubfs/|hs-scripts\.com|hubspotusercontent'),
    ('Adobe Experience Manager', r'adobe experience', r'/etc\.clientlibs/|/etc/designs/'),
    ('Sitecore', r'sitecore', r'/-/media/|sitecorecloud'),
    ('Umbraco', r'umbraco', r'/umbraco/'),
    ('Sitefinity', r'sitefinity', r'[?&]sfvrsn='),
    ('Magento', r'magento', r'/static/version\d+/'),
    ('Salesforce Commerce', r'demandware', r'demandware\.(static|store)'),
    ('BigCommerce', r'bigcommerce', r'cdn\d+\.bigcommerce\.com'),
    ('CivicPlus', r'civicplus', r'civicplus\.com|/ImageRepository/Document'),
    ('Finalsite', r'finalsite', r'resources\.finalsite\.net'),
    ('Ghost', r'^ghost', r'/ghost/api/'),
    ('Weebly', r'weebly', r'editmysite\.com'),
    ('Duda', r'duda', r'multiscreensite\.com'),
    ('Next.js', r'next\.js', r'/_next/static/'),
    ('Nuxt', r'nuxt', r'/_nuxt/'),
    ('Gatsby', r'gatsby', r'/page-data/app-data\.json'),
    ('Hugo', r'^hugo', None),
    ('Astro', r'^astro', r'/_astro/'),
    ('Docusaurus', r'docusaurus', None),
)
META = re.compile(r'<meta\b[^>]*>', re.I)
ATTRIBUTE = re.compile(r'([\w-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))')


def generators(document):
    """The `content` of each generator tag of a page."""
    found = []
    for tag in META.findall(document):
        attributes = {name.lower(): a or b or c for name, a, b, c in ATTRIBUTE.findall(tag)}
        if attributes.get('name', '').lower() == 'generator' and attributes.get('content'): found.append(attributes['content'])
    return found


def builder_of(document, addresses):
    """The page builder of a saved page: by its generator tags, else by the assets it asked for."""
    said = generators(document)
    for name, generator, _ in BUILDERS:
        if any(re.search(generator, s, re.I) for s in said): return name
    for name, _, asset in BUILDERS:
        if asset and any(re.search(asset, a, re.I) for a in addresses): return name
    return OTHER if said else NONE


def snapshots_by_address(home):
    """{recorded address: snapshot folder name}."""
    return {exam.load(path)['address']: os.path.basename(os.path.dirname(path)) for path in glob.glob(os.path.join(home, 'snapshots', '*', 'index.json'))}


def saved_builder(folder):
    """The builder of one snapshot folder."""
    index = exam.load(os.path.join(folder, 'index.json'))
    asked = [key.split(' ', 1)[1] for key in index['entries']]
    html = [e for e in index['entries'].values() if e.get('status') == 200 and 'html' in (e.get('contentType') or '') and e.get('file')]
    document = index['entries'].get(f"GET {index['address']}") or {}
    if document.get('status') != 200: document = html[0] if html else {}
    text = ''
    if document.get('file'):
        with open(os.path.join(folder, document['file']), encoding='utf-8', errors='replace') as f: text = f.read()
    return builder_of(text, asked)


# ---- what passed, and why the rest did not

def check_refusal(check):
    """The kind of a page check's first reason, or None."""
    for reason in (check or {}).get('reasons', []):
        for start, kind in (('a bot check', 'bot check'), ('a consent wall', 'consent wall'), ('the document answers', 'page check: not 200')):
            if reason.startswith(start): return kind
        return 'page check: did not load'
    return None


def earlier_refusal(why):
    """The kind of a reason of `candidates` or of the DOM test, without what it quotes."""
    for start, kind in (('redirects to ', 'redirected away'), ('its host is one', 'site already seen'), ('not resolved', 'not resolved'), ('differs between', 'answered differently twice'),
                        ('needs a login', 'login wall'), ('not opened', 'DOM test: not opened'), ('fewer than', 'DOM test: too few tab stops or no text field'), ('kept by the DOM test', 'category full')):
        if why.startswith(start): return kind
    return 'other'


def page_refusal(page, gate_kept, logins, live_checks, copy_checks):
    """Why a gated page is not one of the set, or None. `page` holds its live address and its copy's."""
    if page['live'] not in gate_kept: return 'frozen gate'
    if logins.get(page['address']): return 'login wall'
    found = check_refusal(live_checks.get(page['live'])) or check_refusal(copy_checks.get(page['address']))
    if found: return found
    return 'password field not checked' if logins.get(page['address']) is None else None      # as `production_exam.refused_for` (A11-1237)


def passing(home):
    """(the pages that passed every check, {kind of refusal: count}) of a batch's home. A page the check files do not hold is an error: a missing check is no pass."""
    def load(name): return exam.load(os.path.join(home, name))
    selection, gated = load('selection-raw.json'), load('frozen-pages-real.json')['sample']
    gate_kept, logins, live_checks, copy_checks = set(load('check.json')['kept']), load('logins.json'), load('check-live.json'), load('check-copy.json')
    missing = sum(p['address'] not in logins or p['live'] not in live_checks or p['address'] not in copy_checks for p in gated if p['live'] in gate_kept)
    if missing: raise ValueError(f'{missing} pages the gate kept were not checked')
    refused = collections.Counter(earlier_refusal(r['why']) for r in [*load('dropped.json'), *selection['rejected']])
    if len(selection['sample']) != len(gated): refused['frozen gate'] += len(selection['sample']) - len(gated)
    kept = []
    for page in gated:
        why = page_refusal(page, gate_kept, logins, live_checks, copy_checks)
        if why: refused[why] += 1
        else: kept.append(page)
    return kept, dict(sorted(refused.items()))


# ---- the split

def rarest_first(pages, builders, earlier, room):
    """At most `room` of `pages`: those of the rarest builders first (counted with the `earlier` batches' pages), then in listed order; what is kept stays in listed order."""
    count = collections.Counter(earlier) + collections.Counter(builders[p['live']] for p in pages)
    taken = {p['live'] for p in sorted(pages, key=lambda p: count[builders[p['live']]])[:max(room, 0)]}
    return [p for p in pages if p['live'] in taken]


def split(pages):
    """(learning, sealed): in the order of the SHA-256 of the seed and the live address, every fifth page is sealed. Nothing but the address is read."""
    ordered = sorted(pages, key=lambda p: hashlib.sha256((SEED + p['live']).encode()).hexdigest())
    return ([p for i, p in enumerate(ordered) if i % SEALED_EVERY != SEALED_EVERY - 1], ordered[SEALED_EVERY - 1::SEALED_EVERY])


def counts(pages, builders):
    return {'pages': len(pages), 'category': dict(sorted(collections.Counter(p['category'] for p in pages).items())),
            'builder': dict(sorted(collections.Counter(builders[p['live']] for p in pages).items()))}


def earlier_batches(results, batch):
    """(the pages earlier batches kept, sealed included; their learning pages' builders). This batch's own file is not earlier."""
    others = [exam.load(p) for p in glob.glob(os.path.join(results, 'split-*.json')) if os.path.basename(p) != f'split-{batch}.json']
    kept = sum(s['learning']['pages'] + s['sealed']['pages'] for s in others)
    return kept, [builder for s in others for builder in collections.Counter(s['learning']['builder']).elements()]


def sha256_of(path):
    with open(path, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


def seal(home, folder, sealed, names):
    """The sealed pages' list, snapshots and HARs, in a folder only its owner opens. Returns the list's SHA-256. The folder is there only once it holds everything, and a failure names no page."""
    partial = folder + '.partial'
    shutil.rmtree(partial, ignore_errors=True)
    try:
        os.makedirs(partial, mode=0o700)
        os.chmod(partial, 0o700)
        os.makedirs(os.path.join(partial, 'hars'))
        for page in sealed:
            name = names[page['live']]
            shutil.copytree(os.path.join(home, 'snapshots', name), os.path.join(partial, 'snapshots', name))
            shutil.copy2(os.path.join(home, 'hars', f'{name}.har'), os.path.join(partial, 'hars', f'{name}.har'))
        exam.write_json(os.path.join(partial, SEALED_LIST), {'sample': sealed})
        digest = sha256_of(os.path.join(partial, SEALED_LIST))
        os.rename(partial, folder)
    except (OSError, KeyError, shutil.Error) as e:
        shutil.rmtree(partial, ignore_errors=True)
        raise SystemExit(f'wide_set.py: sealing failed ({type(e).__name__}): nothing was written') from None
    return digest


def split_command(a):
    if os.path.exists(a.sealed): raise SystemExit('wide_set.py: this batch is already split (its sealed folder is there): nothing was written')
    pages, refused = passing(a.home)
    names = snapshots_by_address(a.home)
    builders = {p['live']: saved_builder(os.path.join(a.home, 'snapshots', names[p['live']])) for p in pages}
    kept_before, builders_before = earlier_batches(a.results, a.batch)
    taken = rarest_first(pages, builders, builders_before, MOST_IN_ALL - kept_before)
    if len(taken) < len(pages): refused['passed, after the most the set takes'] = len(pages) - len(taken)
    learning, sealed = split(taken)
    digest = seal(a.home, a.sealed, sealed, names)
    listed = [{'url': p['live'], 'category': p['category'], 'builder': builders[p['live']]} for p in learning]
    # the learning addresses stay on the host: beside the public candidates, they would show which pages are sealed
    learn = os.path.join(a.home, f'learn-{a.batch}.json')
    exam.write_json(learn, {'sample': listed})
    exam.write_json(os.path.join(a.results, f'split-{a.batch}.json'),
                    {'learning': counts(learning, builders), 'sealed': counts(sealed, builders), 'refused': refused, 'learningListSha256': sha256_of(learn), 'sealedListSha256': digest})
    path = os.path.join(a.home, 'frozen-pages-real.json')
    exam.write_json(path, {**exam.load(path), 'sample': learning})
    print(f'{len(learning)} learning pages, {len(sealed)} sealed')


# ---- the parts

def parts(pages, size, first=None):
    """`pages` one category after another in turn, cut into parts of `size` pages; `first` sizes the first part."""
    turns = exam.in_turn(pages)
    head = [turns[:first]] if first else []
    rest = turns[first or 0:]
    return head + exam.batches_of(rest, size)


def parts_command(a):
    pages = exam.load(a.pages)
    sealed = {p['live'] for p in exam.load(os.path.join(a.sealed, SEALED_LIST))['sample']}
    if any(p['live'] in sealed for p in pages['sample']): raise SystemExit('wide_set.py: the pages file holds a sealed page: no part was written')
    found = parts(pages['sample'], a.size, a.first)
    for i, sample in enumerate(found, 1): exam.write_json(os.path.join(a.out, f'part-{i}.json'), {**pages, 'sample': sample})
    print(f'{len(found)} parts of ' + ', '.join(str(len(p)) for p in found) + ' pages')


# ---- how a capture started

NEW, NOT_NEW, NOT_RECORDED = 'new', 'not new', 'not recorded'


def started(record):
    """Whether a capture's NVDA and browser were new, from the record's own marks."""
    marks = (record.get('capture') or {}).get('diagnostics') or []
    nvda = next((m for m in marks if m.get('event') == 'nvdaStart'), {})
    if nvda.get('adopted') or nvda.get('reused'): return NOT_NEW
    events = {m.get('event') for m in marks}
    if nvda.get('reused') is False and {'browserStateCleared', 'browserLaunched'} <= events: return NEW
    return NOT_RECORDED


def starts_command(a):
    paths = [p for folder in a.records for p in sorted(glob.glob(os.path.join(folder, '*.json')))]
    found = collections.Counter(started(exam.load(p)) for p in paths)
    print(f'{len(paths)} captures: ' + ', '.join(f'{found[k]} {k}' for k in (NEW, NOT_NEW, NOT_RECORDED)))
    return 0 if paths and found[NEW] == len(paths) else 1


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    s = sub.add_parser('split')
    for name in ('batch', 'home', 'results', 'sealed'): s.add_argument(name)
    p = sub.add_parser('parts')
    for name in ('pages', 'sealed', 'out'): p.add_argument(name)
    p.add_argument('--size', type=int, required=True); p.add_argument('--first', type=int)
    sub.add_parser('starts').add_argument('records', nargs='+')
    a = ap.parse_args(argv)
    return {'split': split_command, 'parts': parts_command, 'starts': starts_command}[a.command](a) or 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
