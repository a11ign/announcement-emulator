"""A11-908: the sites seen before an exam, and the check that no candidate is on one of them. Exam 6 applied the rule and left no list of what it excluded.

    python3 seen_sites.py write <exam results dir> <out excluded-hosts.json> [--home <dir of saved homes>]
    python3 seen_sites.py check <candidates.json> <excluded-hosts.json>

`write` gives {host: the first place found} from every JSON file under middleware/results/ (except the exam's own folder) and q3/results/, the other sources `select_round_pages.excluded_hosts` reads, and the pages files under
`--home` (default ~/.local/share/a11ign; the exam's own saved home is left out). `check` fails when a candidate is on the site (registrable domain) of an excluded host, or when two candidates are on one site. Where the
registrable domain is in doubt the shorter one is taken, which excludes more. IP addresses and this network's own names are no site."""
import argparse, collections, fnmatch, glob, ipaddress, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import banner_state       # noqa: E402
import select_round_pages as rounds       # noqa: E402

ROOT = rounds.ROOT
ADDRESS = re.compile(rounds.ADDRESS.pattern, re.I)
EXCLUDED = 'excluded-hosts.json'
PAGES_FILES = ('*pages*.json', '*candidates*.json', '*selection*.json')
SKIPPED_FOLDERS = ('node_modules', 'projects')
# the second-level labels under a two-letter country domain that make the site three labels long (bbc.co.uk)
SECOND_LEVEL = frozenset('ac co com edu gob gouv gov govt k12 mil ne net or org sch'.split())
OWN_SUFFIXES = ('.local', '.lan', '.internal', '.ts.net', '.localhost')


def is_address(host):
    try: ipaddress.ip_address(host)
    except ValueError: return False
    return True


def no_site(host):
    """A host that names no public site: an IP address, or a name of this network's own (a single label among them)."""
    return '.' not in host or is_address(host) or host.endswith(OWN_SUFFIXES)


def site_of(host):
    """The registrable domain of a host, the shorter one where in doubt."""
    labels = host.lower().rstrip('.').removeprefix('www.').split('.')
    keep = 3 if len(labels) > 2 and len(labels[-1]) == 2 and labels[-2] in SECOND_LEVEL else 2
    return '.'.join(labels[-keep:])


def strings_in(node):
    """Every string of a decoded JSON value, keys among them."""
    if isinstance(node, str): yield node
    elif isinstance(node, list):
        for item in node: yield from strings_in(item)
    elif isinstance(node, dict):
        for key, value in node.items(): yield key; yield from strings_in(value)


def hosts_in(text):
    """Every host of every address written in a file, keys and `final` addresses among them: an exclusion may take too much, never too little. A JSON file is read both as written and decoded (`\\/`, `\\u00fc`)."""
    try: decoded = list(strings_in(json.loads(text)))
    except ValueError: decoded = []
    found = []
    for address in (a for written in (text, *decoded) for a in ADDRESS.findall(written)):
        try: host = rounds.host_of(address).rstrip('.,;:]}')
        except ValueError:
            host = address.split('//', 1)[1].split('/', 1)[0].rstrip('.,;:]}')      # a bracket or the like after the host: the host is still one
        found.append(host.removeprefix('www.'))
    return found


def earlier_exclusions(text):
    """The hosts an earlier exam's `excluded-hosts.json` lists: they are bare, and some were in saved homes that are since tidied."""
    return list(json.loads(text))


def pages_files(home, own):
    """The pages files of the saved homes, the exam's own left out."""
    found = []
    for folder, folders, names in os.walk(home):
        folders[:] = sorted(f for f in folders if f not in SKIPPED_FOLDERS and f != own)
        found += [os.path.join(folder, n) for n in sorted(names) if any(fnmatch.fnmatch(n, p) for p in PAGES_FILES)]
    return found


def sources(root, exam_dir, home):
    """[(the name a source is listed under, its path)], the repository's first."""
    exam = os.path.relpath(os.path.abspath(exam_dir), root)
    committed = set(rounds.sources(root, exam)) | set(glob.glob(os.path.join(root, 'q3/results/**/*.json'), recursive=True))
    committed.add(os.path.join(root, 'middleware/agreement/banner_state.py'))
    listed = [(os.path.relpath(p, root), p) for p in sorted(committed)]
    listed += [(os.path.join('~/.local/share/a11ign', os.path.relpath(p, home)), p) for p in pages_files(home, os.path.basename(exam))]
    return listed


def excluded(root, exam_dir, home):
    found = {}
    for name, path in sources(root, exam_dir, home):
        try:
            with open(path, encoding='utf-8', errors='replace') as f: text = f.read()
        except FileNotFoundError:
            if not name.startswith('~'): raise      # a saved home is tidied while others run; a committed source is not
            continue
        listed = earlier_exclusions(text) if os.path.basename(path) == EXCLUDED else hosts_in(text)
        for host in listed: found.setdefault(host, name)
    for address in banner_state.BANNER_PAGES: found.setdefault(rounds.host_of(address), 'middleware/agreement/banner_state.py')
    return {host: found[host] for host in sorted(found) if not no_site(host)}


def problems(candidates, hosts):
    """Why the candidates are not all of unseen, distinct sites, one line each."""
    seen = {}
    for host, where in hosts.items(): seen.setdefault(site_of(host), f'{host}, {where}')
    listed = [(c['url'], site_of(rounds.host_of(c['url']))) for c in candidates]
    found = [f'{url}: no host can be read from it' for url, site in listed if not site]
    found += [f'{url}: its site is excluded ({seen[site]})' for url, site in listed if site in seen]
    sites = collections.Counter(site for _, site in listed if site)
    return found + [f'{site}: {n} candidates are on this site' for site, n in sorted(sites.items()) if n > 1]


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    write = sub.add_parser('write'); write.add_argument('exam'); write.add_argument('out'); write.add_argument('--home', default=os.path.expanduser('~/.local/share/a11ign'))
    check = sub.add_parser('check'); check.add_argument('candidates'); check.add_argument('excluded')
    a = ap.parse_args(argv)
    if a.command == 'write':
        if not os.path.isdir(a.home): ap.error(f'no folder of saved homes at {a.home}')
        found = excluded(ROOT, a.exam, a.home)
        with open(a.out, 'w', encoding='utf-8') as f: json.dump(found, f, indent=0, ensure_ascii=False); f.write('\n')
        print(f'{len(found)} hosts excluded, on {len({site_of(h) for h in found})} sites')
        return 0
    candidates = load(a.candidates)['candidates']
    found = problems(candidates, load(a.excluded))
    print('\n'.join(found) if found else f'ok: {len(candidates)} candidates, each on its own site and none on an excluded one')
    return 1 if found else 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
