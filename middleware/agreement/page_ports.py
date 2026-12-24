"""A11-873: the page server of one extra snapshot home (dev_loop.sh's `serve_extra_homes`), when another run may hold its ports.

    python3 page_ports.py serve <home> <pages file> <bind> <borrowed file> <server log>   prints `own` (a server of this pass was started: stop it), `borrowed` or `unneeded`
    python3 page_ports.py check <bind> <borrowed file>                                  exits 1 where a borrowed server is no longer the process it was

A server that holds the home's recorded ports is borrowed only where it answers every recorded request of every page the pass reads as this working tree would (frozen_pages.py decides at serve time what a page gets,
so equal files are not enough). Anything else is waited for, DEV_LOOP_PORT_WAIT seconds in all for a home, and named. The bind address is printed as `capture-host` (ADR 0047)."""
import concurrent.futures, contextlib, errno, functools, http.client, json, os, re, socket, string, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop                # noqa: E402
import frozen_pages as fp      # noqa: E402

SERVER_NAME = fp.fc.SERVER_NAME
SCRIPT = os.path.join(HERE, 'frozen_pages.sh')
ROUNDS = os.path.join(HERE, '..', 'results', 'dev-loop', 'rounds.txt')
WAIT_SECONDS = 600
LOOK_SECONDS = 5
ANSWER_SECONDS = 10
THREADS = 4
EVERY_ADDRESS = ('0.0.0.0', '*', '[::]')
COMPARED_HEADERS = ('Content-Type', 'Content-Security-Policy')


class Refused(Exception):
    """The pass cannot go on with this home."""


def say(bind, text): print(f'dev_loop.sh: {text.replace(bind, SERVER_NAME)}', file=sys.stderr, flush=True)


# ---- the home, and the pages of it that the pass reads

def recorded_block(home):
    """The ports the home's serve.json names, in order."""
    path = os.path.join(home, 'serve.json')
    if not os.path.isfile(path): raise Refused(f'no {path}: the pages of {os.path.basename(home)} cannot be served')
    return sorted(page['port'] for page in fp.load(path)['pages'])


def is_of_round_served_by(home, page):
    """Whether rounds.txt says that the page's round is served from this home."""
    return 'round' in page and dev_loop.snapshot_home(ROUNDS, os.path.join('results', page['round'])) == os.path.basename(home)


def needed_pages(home, pages_file, block):
    """{port: snapshot folder} of the pages of `pages_file` that this home serves: those on a port of the block, and, whatever their port, those of a round rounds.txt serves from this home that it has a snapshot of. Raises Refused where a
    page's port is not the one a server of these snapshots from the block's first port gives it: serving on would read the wrong page."""
    directories = fp.snapshot_dirs(os.path.join(home, 'snapshots'))
    addresses = [fp.load(os.path.join(directory, 'index.json'))['address'] for directory in directories]
    needed = {}
    for page in fp.load(pages_file)['sample']:
        url = urllib.parse.urlsplit(page['address'])
        if url.hostname != SERVER_NAME or (url.port not in block and not (page['live'] in addresses and is_of_round_served_by(home, page))): continue
        at = url.port - block[0]
        if url.port not in block or not 0 <= at < len(addresses) or addresses[at] != page['live']:
            raise Refused(f'{home}/serve.json names ports {block[0]}-{block[-1]}, which do not serve {page["live"]} on port {url.port}, where the pages file has it: its recorded ports were changed')
        needed[url.port] = directories[at]
    return needed


# ---- who holds a port

def is_held(bind, port):
    """Whether a server could not bind the port on this address, with the server's own socket options."""
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: probe.bind((bind, port))
        except OSError as e:
            if e.errno == errno.EADDRINUSE: return True
            raise Refused(f'port {port} cannot be bound on {bind}: {e}') from None
    return False


def listener_pid(bind, port):
    """The PID of the process that listens on the port on this address or on every one, or None where `ss` is missing or names none."""
    try: address = socket.gethostbyname(bind)      # `ss` lists addresses, and FROZEN_BIND may be a name
    except OSError: return None
    try: listed = subprocess.run(['ss', '-ltnpH', f'sport = :{port}'], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError): return None
    for line in listed.splitlines():
        fields = line.split()
        found = re.search(r'pid=(\d+)', line)
        if found and len(fields) > 3 and fields[3].rsplit(':', 1)[0] in (address, *EVERY_ADDRESS): return int(found[1])
    return None


def read_proc(pid, name):
    with open(f'/proc/{pid}/{name}', 'rb') as f: return f.read().decode('utf-8', 'replace')


def identity_of(bind, port):
    """[PID, start time] of the listener, which no later process shares, or None where it cannot be read."""
    pid = listener_pid(bind, port)
    if pid is None: return None
    try: return [pid, read_proc(pid, 'stat').rpartition(')')[2].split()[19]]
    except OSError: return None


def holder_of(bind, port):
    """The holder of a port, in words: PID, command line, and the systemd unit or scope (a server of `atomaut process` has its ticket's key in it)."""
    pid = listener_pid(bind, port)
    unread = f'port {port} is held, and its process could not be read'
    if pid is None: return unread
    try: command, group = read_proc(pid, 'cmdline'), read_proc(pid, 'cgroup')
    except OSError: return unread
    units = [part for part in group.strip().split('/') if part.endswith(('.service', '.scope'))]
    return f'port {port} is held by PID {pid} ({" ".join(command.replace(chr(0), " ").split())})' + (f' of {units[-1]}' if units else '')


# ---- does the holder serve what this working tree would

class Silent(fp.SnapshotHandler):
    def log_message(self, *args): pass


@contextlib.contextmanager
def reference(directories):
    """The ports of servers of this working tree over these snapshot folders alone, on 127.0.0.1, in the order given (which is the folders' sorted order)."""
    with tempfile.TemporaryDirectory() as root:
        for directory in directories: os.symlink(os.path.abspath(directory), os.path.join(root, os.path.basename(directory)))
        servers = fp.servers_for(root, '127.0.0.1', 0)
        for server, _ in servers:
            server.RequestHandlerClass = functools.partial(Silent, **server.RequestHandlerClass.keywords)
            threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        try: yield [page['port'] for _, page in servers]
        finally:
            for server, _ in servers: server.shutdown(); server.server_close()


def request_path(index, url):
    """The path the browser asks the snapshot's server for a recorded address."""
    path = fp.path_of(url)
    if fp.origin_of(url) not in index['origins']: path = fp.PREFIX + urllib.parse.urlsplit(url).netloc + path
    return urllib.parse.quote(path, safe=string.punctuation)


def recorded_requests(directory):
    """(method, path) of every request the snapshot recorded, and of every one its repairs answer. A page served as another origin's document is asked for that origin's files both root-relative and under /__o."""
    index = fp.load(os.path.join(directory, 'index.json'))
    asked, readings = [key.split(' ', 1) for key in index['entries']], (index, fp.with_document_origin(index))
    recorded = dict.fromkeys((method, request_path(reading, url)) for reading in readings for method, url in asked)      # each once, in order
    return [*recorded, *(('GET', path) for path in fp.ONE_STATE_PAGES.get(index['address'], {}).get('answers', {}))]


def answer_of(host, port, method, path, seconds):
    """What a browser gets for one request, on a connection of its own (a kept one stalls, as the server writes headers and body apart)."""
    connection = http.client.HTTPConnection(host, port, timeout=seconds)
    try:
        connection.request(method, path, headers={'Connection': 'close'})
        response = connection.getresponse()
        return (response.status, *(response.getheader(name) for name in COMPARED_HEADERS), response.read())
    finally: connection.close()


def first_difference(bind, needed, seconds):
    """(answered, why) of the first request the holder of the needed ports does not answer as this working tree does, or None where there is none. `answered` is False where it gave no answer."""
    ports = sorted(needed, key=needed.get)
    with reference([needed[port] for port in ports]) as own_ports:
        def compare(request):
            port, own_port, method, path = request
            try: theirs = answer_of(bind, port, method, path, seconds)
            except (OSError, http.client.HTTPException) as e: return False, f'no answer yet on port {port} to {method} {path} ({type(e).__name__})'
            if theirs != answer_of('127.0.0.1', own_port, method, path, seconds): return True, f'port {port} answers {method} {path} differently from this working tree'
            return None

        requests = [(port, own_port, *request) for port, own_port in zip(ports, own_ports) for request in recorded_requests(needed[port])]
        with concurrent.futures.ThreadPoolExecutor(THREADS) as pool:
            for found in pool.map(compare, requests):
                if found:
                    pool.shutdown(cancel_futures=True)
                    return found
    return None


class Holder:
    """What holds a home's ports, looked at again and again. A process found to differ is not compared again."""
    def __init__(self, bind, needed, seconds):
        self.bind, self.needed, self.seconds = bind, needed, seconds
        self.differed = (None, None)

    def identities(self): return {str(port): identity_of(self.bind, port) for port in sorted(self.needed)}

    def look(self):
        """({port: identity}, None) where the holder can be borrowed, else (None, why not)."""
        free = [port for port in sorted(self.needed) if not is_held(self.bind, port)]
        if free: return None, f'only part of the block is held: port {free[0]}, which the pass reads, is free'
        before = self.identities()
        if None in before.values(): return None, 'its process could not be read, so a change of it during the pass would go unseen'
        if before == self.differed[0]: return None, self.differed[1]
        found = first_difference(self.bind, self.needed, self.seconds)
        if found:
            answered, why = found
            if answered: self.differed = (before, why)
            return None, why
        if self.identities() != before: return None, 'the server changed while it was compared'
        return before, None


# ---- the decision

def start_own(home, bind, port, log):
    with open(log, 'w', encoding='utf-8') as out:
        return subprocess.run(['sh', SCRIPT, 'serve-start', '--own', bind, str(port)], stdout=out, env={**os.environ, 'FROZEN_HOME': home}).returncode == 0


def serve_home(home, pages_file, bind, log, wait=WAIT_SECONDS, look=LOOK_SECONDS, seconds=ANSWER_SECONDS):
    """('own' | 'borrowed' | 'unneeded', {port: identity} of a borrowed server). Raises Refused where the wait runs out, or the pass's own server fails with no port of the block held."""
    name, block = os.path.basename(home), recorded_block(home)
    needed = needed_pages(home, pages_file, block)
    holder = Holder(bind, needed, seconds)
    deadline, said = time.monotonic() + wait, None
    while True:
        held = [port for port in block if is_held(bind, port)]
        if not held:
            if start_own(home, bind, block[0], log): return 'own', {}
            held = [port for port in block if is_held(bind, port)]
            if not held: raise Refused(f'the snapshot server of {name} did not start')
        if not needed: return 'unneeded', {}
        identities, why = holder.look()
        if identities:
            say(bind, f'{name} is borrowed, and left running: it answers as this working tree does, and {holder_of(bind, min(needed))}')
            return 'borrowed', identities
        found = f'{name}: {holder_of(bind, held[0])}: {why}'
        left = deadline - time.monotonic()
        if left <= 0: raise Refused(f'the wait of {wait:g} s ran out: {found}')
        if found != said: say(bind, f'waiting up to {left:.0f} s for {found}')
        said = found
        time.sleep(min(look, left))


def changed_holders(bind, borrowed_file):
    """Why each borrowed server is no longer the one that was accepted."""
    with open(borrowed_file, encoding='utf-8') as f: accepted = [json.loads(line) for line in f]
    found = []
    for server in accepted:
        for port, identity in server['ports'].items():
            if identity_of(bind, int(port)) == identity: continue
            now = holder_of(bind, int(port)) if is_held(bind, int(port)) else f'port {port} is free'
            found.append(f'the server of {server["home"]} borrowed from PID {identity[0]} is gone or replaced: {now}')
            break
    return found


def main(argv):
    command, *args = argv
    if command == 'check':
        bind, borrowed_file = args
        found = changed_holders(bind, borrowed_file)
        for why in found: say(bind, why)
        return 1 if found else 0
    home, pages_file, bind, borrowed_file, log = args
    try:
        state, identities = serve_home(home, pages_file, bind, log, wait=float(os.environ.get('DEV_LOOP_PORT_WAIT') or WAIT_SECONDS))
    except Refused as e:
        say(bind, str(e))
        return 1
    if state == 'borrowed':
        with open(borrowed_file, 'a', encoding='utf-8') as f: f.write(json.dumps({'home': os.path.basename(home), 'ports': identities}) + '\n')
    print(state)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
