"""A11-873: the page server of one extra snapshot home (dev_loop.sh's `serve_extra_homes`), when another run may hold its ports.

    python3 page_ports.py serve <home> <pages file> <bind> <borrowed file> <server log>   prints `own` (a server was started: it ends itself), `borrowed` or `unneeded`; exits 3 where a server that a reading started
                                                                                        answers differently
    python3 page_ports.py keep <home> <bind> <port>                                       (in a scope of its own) starts the home's server and leaves a keeper that stops it once no reading holds <home>/readers.lock
    python3 page_ports.py check <bind> <borrowed file>                                  exits 1 where a borrowed server is no longer the process it was
    python3 page_ports.py hold <pid> <home> ...                                         holds the shared `readers.lock` of each home (A11-1238: however many), prints `held`, and lives while the process does

A server that holds the home's recorded ports is borrowed where it answers every recorded request of every page the pass reads as this working tree would (frozen_pages.py decides at serve time what a page gets,
so equal files are not enough), and, being the standing server (A11-1059), where it does not: the first difference is then named. Anything else is waited for, DEV_LOOP_PORT_WAIT seconds in all for a home, and named. The bind address is printed as `capture-host` (ADR 0047)."""
import concurrent.futures, contextlib, errno, fcntl, functools, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop                # noqa: E402
import frozen_pages as fp      # noqa: E402
import snapshot_homes          # noqa: E402

SERVER_NAME = fp.fc.SERVER_NAME
SCRIPT = os.path.join(HERE, 'frozen_pages.sh')
ROUNDS = os.path.join(HERE, '..', 'results', 'dev-loop', 'rounds.txt')
WAIT_SECONDS = 600
LOOK_SECONDS = 5
ANSWER_SECONDS = 10
THREADS = 4
READERS = 'readers.lock'
STARTING = snapshot_homes.STARTING
KEPT = 'kept.pid'      # the PID of the server that a reading started, beside frozen_pages.sh's serve.pid
DIFFERS = 3
EVERY_ADDRESS = ('0.0.0.0', '*', '[::]')
COMPARED_HEADERS = ('Content-Type', 'Content-Security-Policy')


class Refused(Exception):
    """The pass cannot go on with this home."""


class Differs(Exception):
    """A server that a reading started answers differently from this working tree. It ends once no reading uses it, and waiting for that here would hold the lease, and this pass's own hold on it."""


def say(bind, text): print(f'dev_loop.sh: {text.replace(bind, SERVER_NAME)}', file=sys.stderr, flush=True)


# ---- the home, and the pages of it that the pass reads

def recorded_block(home):
    """The ports the home's serve.json names, in order."""
    path = os.path.join(home, 'serve.json')
    if not os.path.isfile(path): raise Refused(f'no {path}: the pages of {os.path.basename(home)} cannot be served')
    return sorted(page['port'] for page in fp.load(path)['pages'])


def is_of_round_served_by(home, page):
    """Whether rounds.txt says that the page's round is served from this home."""
    folder = dev_loop.snapshot_home(ROUNDS, os.path.join('results', page['round'])) if 'round' in page else None
    return bool(folder) and os.path.normpath(home).endswith(os.sep + folder)


def snapshots_of(home):
    """{address: snapshot folder} of the home."""
    return {fp.load(os.path.join(directory, 'index.json'))['address']: directory for directory in fp.snapshot_dirs(os.path.join(home, 'snapshots'))}


def served_ports(home):
    """The recorded ports of the home that have a snapshot: those a server of it holds (A11-1238: a removed page's port stays unused)."""
    snapshots = snapshots_of(home)
    return sorted(port for port, address in fp.recorded_pages(home) if address in snapshots)


def needed_pages(home, pages_file, block):
    """{port: snapshot folder} of the pages of `pages_file` that this home serves: those on a port of the block, and, whatever their port, those of a round rounds.txt serves from this home that it records. Raises Refused where
    serve.json does not record the page's address on the page's port (serving on would read the wrong page), or where its snapshot is gone."""
    recorded = dict(fp.recorded_pages(home))
    snapshots = snapshots_of(home)
    needed = {}
    for page in fp.load(pages_file)['sample']:
        url = urllib.parse.urlsplit(page['address'])
        if url.hostname != SERVER_NAME or (url.port not in block and not (page['live'] in recorded.values() and is_of_round_served_by(home, page))): continue
        if recorded.get(url.port) != page['live']:
            raise Refused(f'{home}/serve.json names ports {block[0]}-{block[-1]}, which do not serve {page["live"]} on port {url.port}, where the pages file has it: its recorded ports were changed')
        if page['live'] not in snapshots: raise Refused(f'{home} has no snapshot of {page["live"]}, which the pages file has on port {url.port}')
        needed[url.port] = snapshots[page['live']]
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


def requests_of(directory):
    """(method, path, Referer or None) of everything the two servers are compared on: the recorded requests, and those only the Referer of a mirrored frame can get an answer to (A11-963), asked whatever this tree's switch says: the other server's may differ."""
    index, repairs = fp.loaded_snapshot(directory)
    return [*((method, path, None) for method, path in fp.recorded_requests(directory)),
            *((method, path, f'{fp.PREFIX}{host}/') for method, path, host in fp.mirrored_requests(directory, index, repairs))]


def answer_of(host, port, method, path, referer, seconds):
    """What a browser gets for one request, on a connection of its own (a kept one stalls, as the server writes headers and body apart)."""
    connection = http.client.HTTPConnection(host, port, timeout=seconds)
    try:
        connection.request(method, path, headers={'Connection': 'close', **({'Referer': f'http://{host}:{port}{referer}'} if referer else {})})
        response = connection.getresponse()
        return (response.status, *(response.getheader(name) for name in COMPARED_HEADERS), response.read())
    finally: connection.close()


def first_difference(bind, needed, seconds):
    """(answered, why) of the first request the holder of the needed ports does not answer as this working tree does, or None where there is none. `answered` is False where it gave no answer."""
    ports = sorted(needed, key=needed.get)
    with reference([needed[port] for port in ports]) as own_ports:
        def compare(request):
            port, own_port, method, path, referer = request
            try: theirs = answer_of(bind, port, method, path, referer, seconds)
            except (OSError, http.client.HTTPException) as e: return False, f'no answer yet on port {port} to {method} {path} ({type(e).__name__})'
            if theirs != answer_of('127.0.0.1', own_port, method, path, referer, seconds): return True, f'port {port} answers {method} {path} differently from this working tree'
            return None

        requests = [(port, own_port, *request) for port, own_port in zip(ports, own_ports) for request in requests_of(needed[port])]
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

    def answered_differently(self, why):
        """Whether `why`, from `look`, is that the server answered and not as this working tree would, and not that it could not be asked."""
        return why == self.differed[1]

    def identities(self): return {str(port): identity_of(self.bind, port) for port in sorted(self.needed)}

    def standing(self, home):
        """The identities of the holder found to differ, where it is the standing server of `home` and still the process that was compared; else None."""
        compared, pid = self.differed[0], snapshot_homes.standing_pid(home)
        if compared != self.identities() or any(identity[0] != pid for identity in compared.values()): return None
        return compared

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
    """A server that outlives this pass where another reads it: in a scope of its own, which no pass's end kills."""
    with open(log, 'w', encoding='utf-8') as out:
        return subprocess.run(['systemd-run', '--user', '--scope', '--quiet', '--collect', sys.executable, os.path.abspath(__file__), 'keep', home, bind, str(port)], stdout=out).returncode == 0


def run_frozen_pages(home, *words):
    return subprocess.run(['sh', SCRIPT, *words], env={**os.environ, 'FROZEN_HOME': home}).returncode


def keep(home, bind, port):
    status = run_frozen_pages(home, 'serve-start', '--own', '--recorded', bind, port)
    if status == 0:
        shutil.copyfile(os.path.join(home, 'serve.pid'), os.path.join(home, KEPT))
        subprocess.Popen([sys.executable, os.path.abspath(__file__), 'keeper', home], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return status


def is_a_readings(home):
    """Whether the server the home's serve.pid names is one a reading started."""
    try:
        with open(os.path.join(home, KEPT), encoding='utf-8') as kept, open(os.path.join(home, 'serve.pid'), encoding='utf-8') as running: same = kept.read() == running.read()
    except OSError: return False
    return same and server_pid_alive(home)


def server_pid_alive(home):
    try:
        with open(os.path.join(home, 'serve.pid'), encoding='utf-8') as f: pid = int(f.read())
        os.kill(pid, 0)
    except (OSError, ValueError): return False
    return True


def keeper(home, look=1):
    """Stops the home's server once no reading holds its readers lock: the kernel lets that go however a reading ends. It is held while the server stops, so that a reading that comes then finds the ports free."""
    with open(os.path.join(home, READERS), 'a', encoding='utf-8') as readers:
        while server_pid_alive(home):
            try: fcntl.flock(readers, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: time.sleep(look)
            else: return run_frozen_pages(home, 'serve-stop', '--own')
    return 0


def serve_home(home, pages_file, bind, log, wait=WAIT_SECONDS, look=LOOK_SECONDS, seconds=ANSWER_SECONDS):
    """('own' | 'borrowed' | 'unneeded', {port: identity} of a borrowed server). Raises Refused where the wait runs out, or the pass's own server fails with no port of the block held, and Differs where a server that a reading started answers differently."""
    name, block = os.path.basename(home), recorded_block(home)
    needed = needed_pages(home, pages_file, block)
    holder = Holder(bind, needed, seconds)
    ports = served_ports(home)
    if not ports: raise Refused(f'{name} has no snapshot of a page its serve.json records')
    deadline, said = time.monotonic() + wait, None
    while True:
        with snapshot_homes.starting(home):
            held = [port for port in ports if is_held(bind, port)]
            if not held:
                if start_own(home, bind, ports[0], log): return 'own', {}
                held = [port for port in ports if is_held(bind, port)]
                if not held: raise Refused(f'the snapshot server of {name} did not start')
        if not needed: return 'unneeded', {}
        identities, why = holder.look()
        if identities:
            say(bind, f'{name} is borrowed, and left running: it answers as this working tree does, and {holder_of(bind, min(needed))}')
            return 'borrowed', identities
        found = f'{name}: {holder_of(bind, held[0])}: {why}'
        # A11-1059: the standing server is read as it is, as the first home's always was (A11-722): no wait would free its ports
        standing = holder.standing(home)
        if standing:
            say(bind, f'{name} is borrowed, and left running: it is the standing server, though {why}, and {holder_of(bind, min(needed))}')
            return 'borrowed', standing
        if holder.answered_differently(why) and is_a_readings(home): raise Differs(found)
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


def hold(parent, *homes, look=1):
    """The shared readers lock of every home, so that the server another run started stays while this pass reads it. Said once all are held; let go when the process `parent` has ended."""
    locks = []
    for home in homes:
        if not os.path.isdir(home): continue
        locks.append(open(os.path.join(home, READERS), 'a', encoding='utf-8'))
        fcntl.flock(locks[-1], fcntl.LOCK_SH)
    print('held', flush=True)
    sys.stdout.close()
    while os.getppid() == int(parent): time.sleep(look)
    return 0


def main(argv):
    command, *args = argv
    if command == 'hold': return hold(*args)
    if command == 'keep': return keep(*args)
    if command == 'keeper': return keeper(*args)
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
    except Differs as e:
        say(bind, str(e))
        return DIFFERS
    if state == 'borrowed':
        with open(borrowed_file, 'a', encoding='utf-8') as f: f.write(json.dumps({'home': os.path.basename(home), 'ports': identities}) + '\n')
    print(state)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
