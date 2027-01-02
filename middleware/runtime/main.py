"""The runtime process (A11-208): started by the middleware, one for each Playwright worker, it reads the accessibility tree and what the test's browser reports (through the browser's DevTools port: cdp.py, axtree.py) and writes predicted speech as JSON lines.

    python -I main.py (--browser-mark <mark> (--profiles <folder> | --profile <dir>) | --cdp <the browser's DevTools port> | --address <ws address> --target <id>) [--port <collector port>] [--no-sweeps] [--verify] [--report-focus] [--follow-nvda-focus] [--scroll-as-nvda] [--tell-pages] [--mask-typed]

stdout carries the protocol and nothing else (NVDA's own prints go to stderr):
    {"type": "ready", "protocol": 1, "bootMs": n}               once NVDA is up (and the collector is listening, where there is one)
    {"type": "page", "target": id, "page": n}                   with --tell-pages: the listener is in the page the browser calls `target`, which records name `page`
    {"type": "page", "page": n, "closed": true}                 with --tell-pages: that page has closed
    {"type": "record", "rec": {...}}                            each prediction, as it is made: kind is speech, observe, sweep, sweep-skipped or flag
    {"type": "drained", "id": n, "stats": {...}}                the answer to a drain
    {"type": "scope", "state": s, ...}                          with --address: what became of the one page (scoped.py): watching, navigated, window-opened, reconnected, page-closed, browser-gone, left-behind
The sweeps are made by a process of the runtime's own (sweeper.py), unless `--no-sweeps`: a sweep in this one would hold up the reading of every tree.
stdin: {"cmd": "drain", "id": n} (finish what is queued, run the sweeps, derive the flags; it can be asked for again, and tells nothing twice), {"cmd": "quit"}. A command that comes while a drain waits is done after
its answer. A line that holds no command the engine knows gets an `error` record (`where: command`).
The end of stdin is a quit, and the process is ended END_WAIT seconds after it whatever it is doing, a drain too: a test process that was killed leaves no runtime behind (A11-871). A quit alone sets no clock.
With `--mask-typed` what is typed into a page is masked before the predictor, the sweeper and the recording have it, and in all that is sent (typed_mask.py); the files of `AE_DUMP` and its like are then not written,
and what the browser's side tells waits until what was typed has been heard (typed_order.py).
With `--address` and `--target` one page of a browser that was open already is read and nothing else of it (scoped.py), and it is left as it was when the runtime is told to end.
The middleware gives a mark, and the browser is found by it (own_browser.py). `--cdp` and `--port` are for the tests and the fixtures' recordings: nothing in a run posts to the collector (the page's listener speaks through a DevTools binding), so the middleware starts none (A11-945).
AE_RECORD=<file> keeps everything the runtime was told, and everything the predictor was driven by between two events, for replay.py (`Recording`, A11-646); a file that ends in `.gz` is packed as it is written (A11-970).
A recording is one runtime's: a name that exists is left as it is, and a numbered one is taken (`claim`, A11-1099). So a run with more than one worker leaves one recording for each runtime, and the one with the test's pages may not be the first.

This is GPL code, as the emulator is. The middleware that starts it is a separate program and never imports it (ADR 0047, Decision 3).
"""
import contextlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import import_trace; import_trace.install()      # first, so that an import that fails is in the trace; only when ANNOUNCEMENT_EMULATOR_IMPORT_TRACE is set: what the run read from the bundle (A11-231)
import argparse, http.server, itertools, json, queue, re, threading, time
import packed_file
from sweeper import read_input
from predictor.clock import is_time
QUIET = 0.25      # seconds without anything new before a drain takes the queue as complete
REORDER_WAIT = 0.4      # how long a snapshot is held for the one before it, which was posted first and may arrive second
END_WAIT = 2      # seconds the runtime is given to end after its input has: with the CHILD_END_WAIT of its own processes (sweeper.py), under the 5 s within which a killed run leaves nothing (A11-871)
PROTOCOL = 1      # the version of what stdin takes and stdout gives, told in `ready`
COMMANDS = ('drain', 'quit')
DRAIN_LIMIT = 25      # seconds a drain waits at most for the browser's side: more than a `Resolution` waits at most (`Resolution.LIMIT`, 20 s) and than a first read is given (6 s)


def read_command(line, now):
    """What a line of stdin puts in the inbox, as (kind, body): the command, or for a line that holds none the engine knows, the `error` record that says so."""
    try: command = json.loads(line)
    except ValueError: command = None
    if isinstance(command, dict) and command.get('cmd') in COMMANDS: return 'cmd', command
    return 'error', {'t': round(now * 1000), 'where': 'command', 'message': f'not a command the engine knows ({", ".join(COMMANDS)}): {line.strip()[:200]}'}


def start_record(kind, body, arrived_at):
    """The record that tells the middleware when a part of the browser's side came up (`kind: start`), or None for what is not one. `ready` is the browser reached through the DevTools port, the first time
    and again after a launch; `attached` carries the build of the browser that was reached (cdp.py reads it from `/json/version`): the middleware names it in each report, and it is not the one Playwright's
    browsers.json names where the team chose its own browser."""
    if kind == 'ready': return {'kind': 'start', 'what': 'tree-source', 't': body['t']}
    if kind == 'attached': return {'kind': 'start', 'what': 'devtools', 't': round(arrived_at * 1000), 'browser': body.get('browser')}
    return None


class Collector(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_collector(port, inbox):
    """The collector listening on `port`, or None where no port is given."""
    if port is None: return None
    server = Collector(('127.0.0.1', port), make_handler(inbox)); threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# An address the runtime will read on its own say-so: a literal loopback one, of a browser, whoever started the runtime
LOOPBACK_BROWSER = re.compile(r'ws://(127\.\d{1,3}\.\d{1,3}\.\d{1,3}|\[::1\]):\d{1,5}/devtools/browser/[A-Za-z0-9-]+')


def scope_refusal(args):
    """Why `--address` and `--target` are not taken, or None."""
    if not (args.address or args.target): return None
    if not (args.address and args.target): return '--address and --target are given together'
    acting = [name for name, given in (('--cdp', args.cdp), ('--browser-mark', args.browser_mark), ('--follow-nvda-focus', args.follow_nvda_focus), ('--scroll-as-nvda', args.scroll_as_nvda)) if given]
    if acting: return f'--address is not given with {", ".join(acting)}'
    if not LOOPBACK_BROWSER.fullmatch(args.address): return '--address is a ws://127.0.0.1:<port>/devtools/browser/<id> or ws://[::1]:<port>/devtools/browser/<id> address'
    return None


def browser_finder(args):
    """Where the runtime's browser is found, or None for a run with none."""
    if args.browser_mark:
        import own_browser
        return own_browser.OwnBrowser(args.browser_mark, args.profiles, getattr(args, 'profile', None))
    if not args.cdp: return None
    import devtools
    return devtools.AtPort(args.cdp)


def may_sweep(cdp_busy, awaiting_tree, held):
    """A tree sent to the sweeper is written out under Python's lock, and a page that is closed before its tree has been read has no prediction: none is sent while a tree is wanted, or one is held for the one before it."""
    return not (cdp_busy or awaiting_tree or held)


def start_sweeper(sweeps, inbox):
    """The process that makes the run's sweeps (sweeper.py), whose results come to the inbox like everything else; None for a run without sweeps."""
    if not sweeps: return None
    import sweeper
    return sweeper.Sweeper(lambda result: inbox.put(('swept', result, time.time())))


def idle(predictor, cdp_busy, held, now):
    """What the runtime does when nothing has come: it answers what has waited long enough, and runs or sends one sweep, between two events. Nothing is answered while the browser's side still has something to give:
    the tree being read may hold the element that the one before it does not."""
    if not (held or cdp_busy): predictor.settle_events(now)
    if not held: predictor.settle_states(now, reading=cdp_busy)      # a tree being read may show that the page had not stopped (A11-875: the full page's read began 1.6 s before it arrived)
    if may_sweep(cdp_busy, predictor.awaiting_tree(now), held): predictor.run_sweep()


def tell_failure(send, where, error, told=None, t=None):
    """An `error` record for what went wrong in `where`. With `told` (what `guarded` has told and not seen work since), the same failure in a row is said once (an idle moment comes every 50 ms).
    With `t` (a function that gives the time in ms: read only when there is a failure to tell, as a recording keeps each read of the clock in order) the record has a time, so that the middleware can give it to the test that was running (A11-656); a caller that gives none gets the record as before."""
    message = f'{type(error).__name__}: {error}'
    if told is not None and told.get(where) == message: return
    if told is not None: told[where] = message
    import traceback; traceback.print_exception(error)
    send({'type': 'record', 'rec': {'kind': 'error', **({} if t is None else {'t': t()}), 'where': where, 'message': message}})


def guarded(send, where, work, told, t=None):
    """Runs `work` so that what it raises does not end the runtime (A11-619: an exception in a drain or in an idle moment ended the main loop, the middleware's `drain` was never answered and the runtime exited 1)."""
    try: work()
    except Exception as e: tell_failure(send, where, e, told, t)
    else: told.pop(where, None)      # it works again: the next failure is told


def finished(predictor, send, t=None):
    """The totals of a run, from `predictor.finish()`. A finish that fails is told, and what it did not sweep is told as `sweep-skipped` (`Predictor.abandon`): the drain is answered whatever happens, as the middleware
    waits for it and a run that has no answer has none of the records (A11-619)."""
    try: return predictor.finish()
    except Exception as e:
        tell_failure(send, 'finish', e, t=t)
        return predictor.abandon(f'{type(e).__name__}: {e}')


def next_item(later, inbox, wait=0.05):
    """The next thing to do: first what waited for a drain's answer (`later`), which came before all that is in the inbox. Raises `queue.Empty` when nothing comes."""
    return later.pop(0) if later else inbox.get(timeout=wait)


def defer(later, kind, body, arrived):
    """Keeps a command that came while a drain waited, to be done after its answer. False for a quit, which ends the wait."""
    later.append((kind, body, arrived))
    return body['cmd'] != 'quit'


def drain_inbox(inbox, take, busy, quiet=QUIET, limit=DRAIN_LIMIT):
    """Takes what is still coming: until nothing new has come for `quiet` seconds and the browser's side has no more to give (`busy`), or `limit` seconds have gone, or `take` says to stop."""
    began = last = time.monotonic()
    while time.monotonic() - began < limit and (time.monotonic() - last < quiet or busy()):
        try: item = inbox.get(timeout=0.05)
        except queue.Empty: continue
        if take(*item) is False: break
        last = time.monotonic()


def take_the_rest(inbox, take, cdp):
    """At the drain's end, what the browser's side has not handed on is taken from it, after all that it had, and marked: what of it cannot be told is lost as `undelivered`."""
    held = cdp.undelivered() if cdp else []
    while not inbox.empty(): take(*inbox.get())
    for event in held: take('page', {**event, 'undelivered': True}, time.time())


def make_handler(inbox):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('content-length') or 0))
            kind = self.path.strip('/')
            if kind != 'alive':
                try: inbox.put((kind, json.loads(body), time.time()))      # before the answer: each post has a thread of its own, and one that had answered first could be overtaken by the sender's next post (A11-870)
                except ValueError: pass
            self.send_response(200); self.send_header('content-length', '2'); self.end_headers(); self.wfile.write(b'ok')
        def do_GET(self):
            self.send_response(200); self.send_header('content-length', '2'); self.end_headers(); self.wfile.write(b'ok')
        def log_message(self, *a): pass
    return Handler


class Ordered:
    """Snapshots in the order the runtime read them: a page's reads are made without waiting for one another, and `seq` says which came first."""
    def __init__(self): self.expected = None; self.held = {}; self.lost = 0; self.arrived = {}      # `arrived`: by `seq`, when each snapshot that `ready` has just given came

    def add(self, snap, now):
        if self.expected is None: self.expected = snap['seq']
        if snap['seq'] >= self.expected: self.held[snap['seq']] = (snap, now)

    def reset(self): self.expected = None; self.held = {}

    def ready(self, now, final=False):
        out = []; self.arrived = {}
        while self.held:
            if self.expected in self.held:
                snap, self.arrived[self.expected] = self.held.pop(self.expected); out.append(snap); self.expected += 1; continue
            first = min(self.held)
            if final or now - self.held[first][1] > REORDER_WAIT: self.lost += first - self.expected; self.expected = first; continue      # the missing one is not coming
            break
        return out


class Feed:
    """What the runtime does with each thing it is told, and the one place that does it: the loop below calls it, and so does replay.py over a recording (A11-646), so that a replay is the same calls the run made and not a copy of them.
    `clock` is the time the runtime reads for the order of snapshots and for the idle moments."""
    def __init__(self, predictor, send, clock=time.time):
        self.predictor, self.send, self.clock = predictor, send, clock
        self.ordered = Ordered(); self.told = {}; self.taken = 0      # `told`: the last failure that `guarded` said; `taken`: the results the last `collect_sweeps` took

    def now_ms(self): return round(self.clock() * 1000)

    def error_record(self, where, error, body):
        """The `error` record for what the predictor raised on `body` (a page event or a tree), dated and, when the body names its page, with the page, so that the middleware gives it to the test that was running (A11-656).
        The time is the body's own when that is a number, and otherwise the Feed's clock (a replay gives it the recorded one, so a replay dates the record as the run did)."""
        body = body if isinstance(body, dict) else {}
        t, page, url = body.get('t'), body.get('page'), body.get('url')
        return {'kind': 'error', 't': t if is_time(t) else self.now_ms(), **({'page': page} if type(page) is int else {}), **({'url': url} if isinstance(url, str) else {}), 'where': where, 'message': f'{type(error).__name__}: {error}'}

    def handle(self, kind, body, arrived_at=0):
        try:
            if kind in ('snap', 'failed'): pass      # a failed read is for AE_DUMP alone: a later tree may still answer what waits
            elif kind == 'page': self.predictor.on_page_event(body, self.dated(body, arrived_at))
            elif kind == 'swept': self.collect_sweeps()
            elif kind == 'followed': self.predictor.emit(body)      # the focus was moved (tab_hold.py); not recorded, as a replay tells it from the predictor
            elif kind in ('error', 'verify'): self.send({'type': 'record', 'rec': {'kind': kind, **body}})
            elif kind == 'scope': self.send({'type': 'scope', **body})      # no record: what became of an attached page (scoped.py)
            elif kind == 'listening': self.send({'type': 'page', **body})      # no record: a session's map of the browser's pages to the numbers records carry (--tell-pages)
            elif kind == 'facts': self.send({'type': 'record', 'rec': {'kind': 'page-facts', **body}})      # agreement mode's, for the table of units (cdp.py)
            elif kind in ('ready', 'attached'): self.send({'type': 'record', 'rec': start_record(kind, body, arrived_at)})
        except BaseException as e:
            import traceback; traceback.print_exc()
            self.send({'type': 'record', 'rec': self.error_record(kind, e, body)})

    def dated(self, event, arrived):
        """When `event` came, by which the predictor tells what had gone quiet before it, or None where that says nothing: while a snapshot that came before it is still held, and for one taken from the browser's side as the run ends."""
        return None if self.ordered.held or event.get('undelivered') else arrived

    def collect_sweeps(self):
        """What the sweeper has sent back; how many results that took is what a recording keeps of it (`Recording.swept`). A walk of the live page sends one for each scroll it asks for, which ends no walk (A11-1127)."""
        def questions(): return getattr(self.predictor, 'walk_questions', 0)      # a stand-in predictor of a test walks no live page
        waiting, asked = len(self.predictor.sweeping), questions()
        try: self.predictor.collect_sweeps()
        finally: self.taken = waiting - len(self.predictor.sweeping) + questions() - asked

    def snapshots(self, final=False):
        for snap in self.ordered.ready(self.clock(), final):
            try: self.predictor.on_snapshot(snap, self.ordered.arrived.get(snap.get('seq')))
            except BaseException as e:
                import traceback; traceback.print_exc()
                self.send({'type': 'record', 'rec': self.error_record('snapshot', e, snap)})

    def arrive(self, kind, body, arrived):
        """One thing that came while the runtime was not draining."""
        if kind == 'snap': self.ordered.add(body, arrived); self.snapshots()
        elif kind == 'page': self.handle('page', body, arrived)
        elif kind == 'ready':      # the browser was reached again (Playwright replaced the worker's browser): what it told before is done with, and its numbers begin again
            self.snapshots(final=True); self.ordered.reset(); guarded(self.send, 'restart', self.predictor.restart, self.told, self.now_ms); self.handle(kind, body, arrived)
        else: self.handle(kind, body, arrived)

    def take(self, kind, body, arrived):
        """One thing that came while a drain waits."""
        if kind == 'snap': self.ordered.add(body, arrived)
        elif kind == 'page': self.handle('page', body, arrived)
        else: self.handle(kind, body, arrived)

    def tick(self, busy):
        """Nothing came for a moment. `busy` is asked after the snapshots are read, in this order: a tree is in the inbox before the browser's side stops being busy."""
        self.snapshots()
        guarded(self.send, 'idle', lambda: idle(self.predictor, busy(), self.ordered.held, self.clock()), self.told, self.now_ms)

    def drained(self):
        """The drain's end: what is held is read, the sweeps are made and the flags derived. The totals of the run."""
        self.snapshots(final=True)
        stats = finished(self.predictor, self.send, self.now_ms); stats['lostSnapshots'] = self.ordered.lost
        return stats


def claim(path):
    """Makes the file a recording is written to and returns its name: `path`, or with a number before its extension the first name that is free (`walk-2.jsonl.gz`). Two runtimes that write to one file mix their rows
    (A11-1099), and they start in the same moment: only creating the file (`x`) keeps them apart. A device or a pipe (`/dev/null`) is written as it is."""
    if os.path.dirname(path) == '/dev' or os.path.exists(path) and not os.path.isfile(path): return path      # `/dev/stderr` that goes to a file looks like a plain one
    extension = next((e for e in ('.jsonl.gz', '.jsonl', '.gz') if path.endswith(e)), os.path.splitext(path)[1])
    stem = path.removesuffix(extension)
    for n in itertools.count(1):
        name = path if n == 1 else f'{stem}-{n}{extension}'
        try: open(name, 'x').close()
        except FileExistsError: continue
        if n > 1: print(f'recording {path} exists, so this one is {name}: %p in AE_RECORD gives each runtime a name of its own', file=sys.stderr, flush=True)
        return name


class Recording:
    """AE_RECORD: one row for each thing the runtime did, for replay.py. A row is written when the next begins, with what the runtime read from the clock while it did it, for the loop (`clock`) and for the predictor
    (`predict`: the predictor's own `time.time()`, predictor/clock.py), and with the answers of the browser's side that it asked (`busy`) and the sweeps' results that it took (`taken`). A replay gives each call the same time and the same answers,
    so what the predictor does is what it did, whatever the machine is doing meanwhile (A11-646). A row of what the browser's side told is the old recording's (`k`, `arrived`, `body`), and `drain` marks one taken in a drain.
    The body is written as it came, before the predictor indexes it.
    A path that ends in `.gz` is packed as it is written (`packed_file.py`, A11-970), and is flushed at a page's end (the row of its `closed` event) and at the drain, so that the file of a run that was killed can be
    replayed up to there.
    The file is made for this recording (`claim`): `path` is the name it was given, which is not the name asked for where that one was taken."""
    VERSION = 2
    on_lost = None      # with --mask-typed: told once that the file takes no more, and the run goes on without it. Without it a failed write raises, as it always has

    def __init__(self, path, **meta):
        self.path = claim(path); self.packed = self.path.endswith('.gz'); self.row = None
        self.file = packed_file.PackedFile(self.path) if self.packed else open(self.path, 'a', buffering=1)
        self.file.write(json.dumps({'k': 'meta', 'v': self.VERSION, **meta}, separators=(',', ':')) + '\n')

    def step(self, kind, **fields):
        self.flush()
        ends = kind == 'drained' or (kind == 'page' and fields['body'].get('e') == 'closed')
        self.row = {'head': json.dumps({'k': kind, **fields}, separators=(',', ':')), 'ends': ends, 'clock': [], 'predict': [], 'extra': {}}

    def flush(self):
        row, self.row = self.row, None
        if row is None: return
        extra = {k: v for k, v in {'clock': row['clock'], 'predict': row['predict'], **row['extra']}.items() if v or v == 0}
        self.kept(lambda file: file.write(row['head'][:-1] + ''.join(f',"{k}":{json.dumps(v, separators=(",", ":"))}' for k, v in extra.items()) + '}\n'))
        if row['ends'] and self.packed and self.file: self.file.mark()

    def kept(self, work):
        """Does `work` on the file, unless it was given up."""
        if self.file is None: return
        try: work(self.file)
        except OSError as e:
            if not self.on_lost: raise
            self.file = None
            self.on_lost(e)

    def clock(self): return self.read(time.time(), 'clock')

    def predict_clock(self): return self.read(time.time(), 'predict')

    def read(self, now, which):
        if self.row is not None: self.row[which].append(now)
        return now

    def answered(self, **fields):
        if self.row is not None: self.row['extra'].update(fields)

    def close(self): self.flush(); self.kept(lambda file: file.close())

    def join(self, timeout):
        """Waits, after `close`, for a packed file's end to be written."""
        if self.packed: self.file.join(timeout)


class RecordedTime:
    """What the predictor reads `time` as (predictor/clock.py) while a run is recorded: the real clock, read through the recording."""
    perf_counter = staticmethod(time.perf_counter)
    def __init__(self, recording): self.time = recording.predict_clock


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int); ap.add_argument('--cdp', type=int, default=0); ap.add_argument('--address', help='the WebSocket address of a browser that is open, one page of which is read: with --target'); ap.add_argument('--target', help='the DevTools target of that page'); ap.add_argument('--browser-mark'); ap.add_argument('--profiles', help='the folder Playwright makes its browser profiles in'); ap.add_argument('--profile', help='the one profile folder of the browser, where its launcher made it'); ap.add_argument('--tell-pages', action='store_true', help='say, in a `page` message, which number each page of the browser has once its listener is in'); ap.add_argument('--no-sweeps', action='store_true'); ap.add_argument('--mask-typed', action='store_true', help='mask what is typed into the page, in all that is predicted, sent and recorded (typed_mask.py)'); ap.add_argument('--verify', action='store_true', help='read each page from scratch after every incremental read of its tree and record where the two differ (a `verify` record)'); ap.add_argument('--report-focus', action='store_true', help='also record what NVDA+Tab says for each focus move (the fleet probe\'s phrase), for the agreement measure'); ap.add_argument('--scroll-as-nvda', action='store_true', help='answer a test that calls `readListsAsNvda` by reading the lists from its live page, scrolled as NVDA scrolls it (the option `scrollAsNvda`)'); ap.add_argument('--follow-nvda-focus', action='store_true', help='where NVDA\'s Tab goes to another element than the browser\'s would, move the test\'s focus there (the option `followNvdaFocus`)')
    args = ap.parse_args()
    refusal = scope_refusal(args)
    if refusal: ap.error(refusal)
    protocol = os.fdopen(os.dup(1), 'w', buffering=1); sys.stdout = sys.stderr      # nothing NVDA prints may be taken for a record
    mask = None
    if args.mask_typed:      # before any process is started and before cdp.py reads its settings: none of them is to have these
        import typed_mask
        for name in typed_mask.UNMASKED_FILES: os.environ.pop(name, None)
        import typed_order      # after the files above are out of the environment, which what it imports may read
        typed_mask.quiet_stderr()
        mask = typed_mask.TypedMask()
    writing = threading.Lock()      # the thread that leaves an attached page writes too
    def send(message):
        if mask: message = mask.hidden(message)
        with writing: protocol.write(json.dumps(message, separators=(',', ':')) + '\n'); protocol.flush()
    leaving = threading.Event()      # the runtime is to end: an attached page is left from then on (scoped.py)
    inbox = queue.Queue()
    server = start_collector(args.port, inbox)
    def command(line):
        if not line.strip(): return
        now = time.time()
        kind, body = read_command(line, now)
        if kind == 'cmd' and body['cmd'] == 'quit': leaving.set()
        inbox.put((kind, body, now))
    def input_ended():
        leaving.set()
        inbox.put(('cmd', {'cmd': 'quit'}, time.time()))
    read_input(command, input_ended, END_WAIT)
    t0 = time.time()
    held_clock = []      # the answers that a walk with the page's clock in its hand waits for (page_clock.py)
    def clock_moved(answer):
        with contextlib.suppress(RuntimeError, TimeoutError, OSError, AttributeError): cdp.call_many([('Browser.getVersion', {})], timeout=5)      # what the browser said before this answer has been read once it is here
        if cdp: cdp.stand(True, is_held=page_time.now is not None)
        inbox.put(('clock', answer, time.time()))
    if os.environ.get('AE_PAGE_CLOCK') == '1' and args.browser_mark:      # as the walk reads it (page-clock.ts)
        import page_clock
        page_time = page_clock.PageClock(page_clock.path_of(args.browser_mark), clock_moved); time.time = page_time.time
    sweeper = start_sweeper(not args.no_sweeps, inbox)      # before the boot here, so that the two boot side by side
    from predictor import clock
    from predictor.predictor import Predictor
    record = open_recording(args)      # %p: this process's number, so that each runtime's recording is told by its name
    if record: clock.time = RecordedTime(record)
    if record and mask: record.on_lost = lambda error: tell_failure(send, 'input', error)
    predictor = Predictor(lambda rec: send({'type': 'record', 'rec': rec}), sweeps=not args.no_sweeps, report_focus=args.report_focus, sweep_with=sweeper, scroll_as_nvda=args.scroll_as_nvda)
    cdp = None
    finder = browser_finder(args)
    if finder or args.address:
        import cdp as cdp_module
        connect, browser, scope = cdp_module.Cdp, (finder,), {}
        if args.address:
            import scoped
            def left_behind():
                with contextlib.suppress(OSError, ValueError): send({'type': 'scope', 'state': 'left-behind'})      # at once: the main loop may be past reading
            connect, browser = scoped.ScopedCdp, (args.address, args.target)
            scope = {'leaving': leaving, 'on_scope': lambda body: inbox.put(('scope', body, time.time())), 'on_left_behind': left_behind}
        if mask:
            connect = typed_order.ordered(connect)
            scope['on_heard'] = lambda ev: inbox.put(('heard', ev, time.time()))
        cdp = connect(*browser, lambda ev: inbox.put(('page', ev, time.time())), lambda snap: inbox.put(('snap', snap, time.time())),
                             on_attach=lambda target, browser: inbox.put(('attached', {'target': target, 'browser': browser}, time.time())), verify=args.verify, on_verify=lambda body: inbox.put(('verify', {'t': round(time.time() * 1000), **body}, time.time())),
                             on_connect=lambda: inbox.put(('ready', {'t': round(time.time() * 1000)}, time.time())), on_read_failed=lambda body: inbox.put(('failed', body, time.time())),
                             on_facts=(lambda body: inbox.put(('facts', body, time.time()))) if args.report_focus else None,
                             follow=args.follow_nvda_focus, on_followed=lambda record: inbox.put(('followed', record, time.time())), on_hold_failed=lambda message: inbox.put(('error', {'t': round(time.time() * 1000), 'where': 'follow-nvda-focus', 'message': message}, time.time())),
                             on_listening=(lambda target, number: inbox.put(('listening', {'target': target, 'page': number}, time.time()))) if args.tell_pages else None,
                             on_page_closed=(lambda number: inbox.put(('listening', {'page': number, 'closed': True}, time.time()))) if args.tell_pages else None, **({'mask_typed': True} if mask else {}), **scope)
        predictor.release_tab = cdp.decide
        predictor.ask_page, predictor.tell_at_work = cdp.ask_page, cdp.tell_at_work
    def browser_busy(): return cdp is not None and cdp.busy()
    send({'type': 'ready', 'protocol': PROTOCOL, 'bootMs': round((time.time() - t0) * 1000)})
    feed = Feed(predictor, send, record.clock if record else time.time)
    dump = open(os.environ['AE_DUMP'], 'a', buffering=1) if os.environ.get('AE_DUMP') else None      # a log of what arrived and when, for finding what a run lost
    def note(kind, body, arrived, draining=False):
        if record and kind in ('snap', 'page', 'ready', 'attached', 'error', 'verify', 'facts'): record.step(kind, arrived=arrived, body=body, **({'drain': 1} if draining else {}))      # `attached` and the rest: records the runtime sends as they came
        elif record and kind == 'swept': record.step(kind, arrived=arrived, **({'drain': 1} if draining else {}))      # what a sweep found is not kept: replay.py asks the sweeper again
        if not dump: return
        row = {'kind': kind, 'arrived': round(arrived * 1000), **{k: body[k] for k in ('seq', 't', 'page', 'why', 'url', 'ms', 'key', 'cmd', 'error') if k in body}}
        if kind == 'snap': f = next((n for n in body['nodes'] if n['ix'] == body['focusIx']), None); row.update(nodes=len(body['nodes']), focus=f and f'{f["role"]} {f.get("name")}')
        dump.write(json.dumps(row) + '\n')

    later = []      # the commands that came while a drain waited: each is done after it is answered
    def as_masked(kind, body, arrived):
        """What is to be done for one thing that came: itself, or with --mask-typed what the mask gives for it (none while it waits)."""
        if not mask: return [(kind, body, arrived)]
        try: return mask.incoming(kind, body, arrived)
        except Exception as e:      # what cannot be masked is not done at all, and its message can quote it
            tell_failure(send, 'mask', RuntimeError(type(e).__name__))
            return []

    def take(kind, body, arrived):
        """One thing that came while a drain waits; False for a quit."""
        if kind == 'clock': body(); return
        for item in as_masked(kind, body, arrived):
            if take_masked(*item) is False: return False

    def take_masked(kind, body, arrived):
        note(kind, body, arrived, draining=True)
        if kind == 'cmd': return defer(later, kind, body, arrived)
        feed.take(kind, body, arrived)
        if record and kind == 'swept': record.answered(taken=feed.taken)

    def busy():
        answer = browser_busy() or not inbox.empty()
        if record: record.answered(busy=answer)
        return answer

    quitting = False
    while True:
        try: kind, body, arrived = next_item(later, inbox, wait=0.005 if held_clock else 0.05)
        except queue.Empty:
            if cdp: cdp.wait_for_first_reads()      # a page's first tree is read before the speech of the last one goes on: the page may be closed before it is
            if record: record.step('tick', arrived=time.time())
            feed.tick(busy)
            if held_clock:
                if page_clock.may_go_on(predictor, cdp, inbox, busy() or bool(feed.ordered.held)):
                    if cdp: cdp.stand(page_time.now is None, is_held=page_time.now is not None)
                    for answer in held_clock: answer()
                    held_clock.clear()
            continue
        if kind == 'clock': held_clock.append(body); continue
        if cdp and kind in ('page', 'snap'): cdp.wait_for_first_reads()
        items = as_masked(kind, body, arrived)
        for kind, body, arrived in items:
            note(kind, body, arrived)
            if kind == 'cmd':
                if body['cmd'] == 'quit': quitting = True
                elif body['cmd'] == 'drain':
                    drain_inbox(inbox, take, browser_busy)      # whatever the browser is still posting, and reading
                    take_the_rest(inbox, take, cdp)
                    if record: record.step('drained', id=body.get('id'))
                    stats = feed.drained()
                    if cdp: stats['treeReads'] = cdp.reads
                    if record: record.flush()
                    send({'type': 'drained', 'id': body.get('id'), 'stats': stats})
            else:
                feed.arrive(kind, body, arrived)
                if record and kind == 'swept': record.answered(taken=feed.taken)
        if quitting: break
    if record: record.close()
    if cdp: cdp.stop()      # the reader processes end meanwhile with the sweeper: they are all given the 3 s before the middleware kills this process
    if sweeper: sweeper.close()
    if cdp: cdp.join()
    if record: record.join(END_WAIT)      # last: the other processes of this run are not kept waiting for the recording's end
    if server: server.shutdown()


def open_recording(args):
    """The recording AE_RECORD asks for, or None. Its first row says how the runtime was started, and AE_RECORD_META (a JSON object: what the run's maker knows, the commit and the capture side's fingerprint) is in it."""
    path = os.environ.get('AE_RECORD')
    if not path: return None
    try: made_by = json.loads(os.environ.get('AE_RECORD_META') or '{}')
    except ValueError: made_by = {}      # a header that cannot be read is no reason to lose the recording
    return Recording(path.replace('%p', str(os.getpid())), **{**made_by, 'sweeps': not args.no_sweeps, 'reportFocus': args.report_focus, **({'scrollAsNvda': True} if getattr(args, 'scroll_as_nvda', False) else {})})


if __name__ == '__main__': main()
