"""A11-963: which saved pages ask, by a root path, for a file the snapshot holds under a mirrored host, and are answered 404.

    python3 held_404s.py <out.json> --units <units.jsonl> [--switched <list.json>] [--jobs N] [--journal <file>]     (under `atomaut budget run`)

Each home's pages are served on loopback by frozen_pages.py itself and loaded once in a plain Chromium (load_pages.mjs). `--switched` takes the list an earlier run wrote, turns the rule on and loads the pages the rule answered something of, to see what is still 404 behind it (the second hop: it can only follow such an answer).
`--journal` is the shared server's log (`journalctl --user -u announcement-emulator-frozen-pages.service -o cat`): it names no port and no Referer, so its counts belong to no one page. The output holds ports, host names and counts."""
import argparse, collections, functools, json, os, re, subprocess, sys, tempfile, threading, urllib.parse
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'agreement')))
import frozen_pages as fp  # noqa: E402

HOMES = ('frozen-pages', 'production-exam-4-a11-765', 'production-exam-5')      # the homes of rounds.txt
HOMES_ROOT = os.path.expanduser('~/.local/share/a11ign')
JOURNAL_404 = re.compile(r'"GET (/\S*) HTTP/1\.[01]" 404 ')


class Page:
    """One saved page: what it holds under its mirrored hosts."""

    def __init__(self, home, port, directory):
        self.home, self.port, self.directory = home, port, directory
        self.index, self.repairs = fp.loaded_snapshot(directory)
        recorded = [(urllib.parse.urlsplit(key.split(' ', 1)[1]), entry) for key, entry in self.index['entries'].items()]
        self.hosts = sorted({url.netloc for url, _ in recorded if f'{url.scheme}://{url.netloc}' not in self.index['origins']})
        self.frame_hosts = {url.netloc for url, entry in recorded if fp.mime_of(entry['contentType']) in fp.HTML_TYPES} & set(self.hosts)

    def status(self, path): return fp.answer_for(self.directory, self.index, self.repairs, lambda body: body, 'GET', path)[0]

    def holding(self, path, hosts):
        """The hosts of `hosts` under which the file asked for at the root path `path` is held, where the root path itself is a 404."""
        if not path.startswith('/') or path.startswith(fp.PREFIX) or self.status(path) != 404: return []
        return [host for host in hosts if self.status(fp.PREFIX + host + path) not in (404, 204)]


def mirrored_host(referer):
    path = urllib.parse.urlsplit(referer or '').path
    return path[len(fp.PREFIX):].split('/', 1)[0] if path.startswith(fp.PREFIX) else None


def referer_kind(referer):
    if not referer: return 'none'
    return 'mirrored' if mirrored_host(referer) else 'root'


def held_rows(page, requests):
    """[{host, referer, count}] of the page's 404s for a held file: by a mirrored Referer under that host, else by the host that holds the file (which the rule does not answer)."""
    found = collections.Counter()
    for path, referer, status in requests:
        if status != 404: continue
        named = mirrored_host(referer)
        for host in page.holding(path, [named] if named else page.hosts): found[host, referer_kind(referer)] += 1
    return [{'host': host, 'referer': kind, 'count': count} for (host, kind), count in sorted(found.items())]


def second_hop(page, requests):
    """The count of 404s for a held file whose Referer is a root path the rule itself answered."""
    answered = {path for path, referer, status in requests if status == 200 and mirrored_host(referer) and not path.startswith(fp.PREFIX) and page.status(path) == 404}
    found = 0
    for path, referer, status in requests:
        parts = urllib.parse.urlsplit(referer or '')
        asked_by = parts.path + (f'?{parts.query}' if parts.query else '')
        if status == 404 and asked_by in answered and page.holding(path, page.hosts): found += 1
    return found


def load_once(pages, jobs):
    """{port of `pages`: [(path, Referer, status)]} of one load of each page, and the ports whose page did not load."""
    asked = collections.defaultdict(list)

    def log_request(handler, code='-', size='-'):
        if hasattr(handler, 'path'): asked[handler.server.server_address[1]].append((handler.path, handler.headers.get('Referer'), int(code)))      # a request line that is none has no path

    servers, ports = [], {}
    with mock.patch.object(fp.SnapshotHandler, 'log_request', log_request), tempfile.TemporaryDirectory() as temporary:
        for page in pages:
            handler = functools.partial(fp.SnapshotHandler, snapshot=page.directory, index=page.index, repairs=page.repairs)
            server = fp.SnapshotServer(('127.0.0.1', 0), handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            servers.append(server)
            ports[f'http://127.0.0.1:{server.server_address[1]}{page.index["path"]}'] = (server.server_address[1], page.port)
        listed = os.path.join(temporary, 'urls.json')
        with open(listed, 'w', encoding='utf-8') as f: json.dump(list(ports), f)
        done = subprocess.run(['node', os.path.join(HERE, 'load_pages.mjs'), listed, str(jobs)], capture_output=True, text=True, check=True)
        for server in servers: server.shutdown(); server.server_close()
    failed = [ports[url][1] for url in json.loads(done.stdout.splitlines()[-1])['failed']]
    return {real: asked[own] for own, real in ports.values()}, failed


def pages_of(home):
    root = os.path.join(HOMES_ROOT, home)
    served = {page['address']: page['port'] for page in fp.load(os.path.join(root, 'serve.json'))['pages']}
    for directory in fp.snapshot_dirs(os.path.join(root, 'snapshots')):
        address = fp.load(os.path.join(directory, 'index.json'))['address']
        yield Page(home, served[address], directory)


def journal_counts(path):
    with open(path, encoding='utf-8', errors='replace') as f: return collections.Counter(found[1] for found in map(JOURNAL_404.search, f) if found)


def units_by_port(path):
    """{port: units} of the pass, one build's, as every build reads the same units."""
    with open(path, encoding='utf-8') as f: rows = [json.loads(line) for line in f]
    build = max(row['build'] for row in rows)
    return collections.Counter(row['port'] for row in rows if row['build'] == build)


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('--units', required=True); p.add_argument('--journal'); p.add_argument('--switched', metavar='LIST')
    p.add_argument('--jobs', type=int, default=int(os.environ.get('ATOMAUT_BUDGET_JOBS', 4)))
    a = p.parse_args(argv)
    units, journal = units_by_port(a.units), journal_counts(a.journal) if a.journal else {}
    result = {'units_of_the_pass': sum(units.values()), 'pages_loaded': 0, 'not_loaded': [], 'pages': []}
    for home in HOMES:
        pages = list(pages_of(home))
        if a.switched:
            answered = {page['port'] for page in fp.load(a.switched)['pages'] if any(row['referer'] == 'mirrored' for row in page['loaded'])}
            pages = [page for page in pages if page.port in answered]
            for page in pages: fp.ONE_STATE_PAGES[page.index['address']] = {**fp.ONE_STATE_PAGES.get(page.index['address'], {}), 'mirrored_root_paths': True}
        asked, failed = load_once(pages, a.jobs)
        result['pages_loaded'] += len(pages) - len(failed)
        result['not_loaded'] += failed
        for page in pages:
            rows = held_rows(page, asked[page.port])
            logged = sum(count for path, count in journal.items() if home == 'frozen-pages' and page.holding(path, page.frame_hosts))
            hop = second_hop(page, asked[page.port]) if a.switched else 0
            if rows or logged or hop: result['pages'].append({'home': home, 'port': page.port, 'units': units.get(page.port, 0), 'loaded': rows, 'journal_404s': logged, 'second_hop': hop})
        print(f'{home}: {len(pages)} pages, {len(failed)} not loaded', file=sys.stderr, flush=True)
    fp.write_json(a.out, result)


if __name__ == '__main__': main(sys.argv[1:])
