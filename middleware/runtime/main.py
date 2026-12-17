"""The runtime process (A11-208): started by the middleware, one for each Playwright worker, it reads the accessibility tree and what the test's browser reports (through the browser's DevTools port: cdp.py, axtree.py) and writes predicted speech as JSON lines.

    python -I main.py --port <collector port> --cdp <the browser's DevTools port> [--no-sweeps] [--verify] [--report-focus]

stdout carries the protocol and nothing else (NVDA's own prints go to stderr):
    {"type": "ready", "bootMs": n}                              once NVDA is up and the collector is listening
    {"type": "record", "rec": {...}}                            each prediction, as it is made: kind is speech, observe, sweep, sweep-skipped or flag
    {"type": "drained", "id": n, "stats": {...}}                the answer to a drain
The sweeps are made by a process of the runtime's own (sweeper.py), unless `--no-sweeps`: a sweep in this one would hold up the reading of every tree.
stdin: {"cmd": "drain", "id": n} (finish what is queued, run the sweeps, derive the flags), {"cmd": "quit"}.

This is GPL code, as the emulator is. The middleware that starts it is a separate program and never imports it (ADR 0047, Decision 3).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import import_trace; import_trace.install()      # first, so that an import that fails is in the trace; only when ANNOUNCEMENT_EMULATOR_IMPORT_TRACE is set: what the run read from the bundle (A11-231)
import argparse, http.server, json, queue, threading, time
QUIET = 0.25      # seconds without anything new before a drain takes the queue as complete
REORDER_WAIT = 0.4      # how long a snapshot is held for the one before it, which was posted first and may arrive second
DRAIN_LIMIT = 10      # seconds a drain waits at most for the browser's side: more than a `Resolution` waits (1.5 s) and a first read is given (6 s)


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
    if not held: predictor.settle_states(now)
    if may_sweep(cdp_busy, predictor.awaiting_tree(now), held): predictor.run_sweep()


def tell_failure(send, where, error, told=None):
    """An `error` record for what went wrong in `where`. With `told` (what `guarded` has told and not seen work since), the same failure in a row is said once (an idle moment comes every 50 ms)."""
    message = f'{type(error).__name__}: {error}'
    if told is not None and told.get(where) == message: return
    if told is not None: told[where] = message
    import traceback; traceback.print_exception(error)
    send({'type': 'record', 'rec': {'kind': 'error', 'where': where, 'message': message}})


def guarded(send, where, work, told):
    """Runs `work` so that what it raises does not end the runtime (A11-619: an exception in a drain or in an idle moment ended the main loop, the middleware's `drain` was never answered and the runtime exited 1)."""
    try: work()
    except Exception as e: tell_failure(send, where, e, told)
    else: told.pop(where, None)      # it works again: the next failure is told


def finished(predictor, send):
    """The totals of a run, from `predictor.finish()`. A finish that fails is told, and what it did not sweep is told as `sweep-skipped` (`Predictor.abandon`): the drain is answered whatever happens, as the middleware
    waits for it and a run that has no answer has none of the records (A11-619)."""
    try: return predictor.finish()
    except Exception as e:
        tell_failure(send, 'finish', e)
        return predictor.abandon(f'{type(e).__name__}: {e}')


def drain_inbox(inbox, take, busy, quiet=QUIET, limit=DRAIN_LIMIT):
    """Takes what is still coming: until nothing new has come for `quiet` seconds and the browser's side has no more to give (`busy`), or `limit` seconds have gone, or `take` says to stop."""
    began = last = time.time()
    while time.time() - began < limit and (time.time() - last < quiet or busy()):
        try: item = inbox.get(timeout=0.05)
        except queue.Empty: continue
        if take(*item) is False: break
        last = time.time()


def take_the_rest(inbox, take, cdp):
    """At the drain's end, what the browser's side has not handed on is taken from it, after all that it had, and marked: what of it cannot be told is lost as `undelivered`."""
    held = cdp.undelivered() if cdp else []
    while not inbox.empty(): take(*inbox.get())
    for event in held: take('page', {**event, 'undelivered': True}, time.time())


def make_handler(inbox):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('content-length') or 0))
            self.send_response(200); self.send_header('content-length', '2'); self.end_headers(); self.wfile.write(b'ok')
            kind = self.path.strip('/')
            if kind in ('alive',): return
            try: inbox.put((kind, json.loads(body), time.time()))
            except ValueError: pass
        def do_GET(self):
            self.send_response(200); self.send_header('content-length', '2'); self.end_headers(); self.wfile.write(b'ok')
        def log_message(self, *a): pass
    return Handler


class Ordered:
    """Snapshots in the order the runtime read them: a page's reads are made without waiting for one another, and `seq` says which came first."""
    def __init__(self): self.expected = None; self.held = {}; self.lost = 0

    def add(self, snap, now):
        if self.expected is None: self.expected = snap['seq']
        if snap['seq'] >= self.expected: self.held[snap['seq']] = (snap, now)

    def reset(self): self.expected = None; self.held = {}

    def ready(self, now, final=False):
        out = []
        while self.held:
            if self.expected in self.held: out.append(self.held.pop(self.expected)[0]); self.expected += 1; continue
            first = min(self.held)
            if final or now - self.held[first][1] > REORDER_WAIT: self.lost += first - self.expected; self.expected = first; continue      # the missing one is not coming
            break
        return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, required=True); ap.add_argument('--cdp', type=int, default=0); ap.add_argument('--no-sweeps', action='store_true'); ap.add_argument('--verify', action='store_true', help='read each page from scratch after every incremental read of its tree and record where the two differ (a `verify` record)'); ap.add_argument('--report-focus', action='store_true', help='also record what NVDA+Tab says for each focus move (the fleet probe\'s phrase), for the agreement measure')
    args = ap.parse_args()
    protocol = os.fdopen(os.dup(1), 'w', buffering=1); sys.stdout = sys.stderr      # nothing NVDA prints may be taken for a record
    def send(message): protocol.write(json.dumps(message, separators=(',', ':')) + '\n'); protocol.flush()
    inbox = queue.Queue()
    server = Collector(('127.0.0.1', args.port), make_handler(inbox)); threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=lambda: [inbox.put(('cmd', json.loads(line), time.time())) for line in sys.stdin if line.strip()] or inbox.put(('cmd', {'cmd': 'quit'}, time.time())), daemon=True).start()
    t0 = time.time()
    sweeper = start_sweeper(not args.no_sweeps, inbox)      # before the boot here, so that the two boot side by side
    import predict      # NVDA's boot: seconds
    predictor = predict.Predictor(lambda rec: send({'type': 'record', 'rec': rec}), sweeps=not args.no_sweeps, report_focus=args.report_focus, sweep_with=sweeper)
    cdp = None
    if args.cdp:
        import cdp as cdp_module
        cdp = cdp_module.Cdp(args.cdp, lambda ev: inbox.put(('page', ev, time.time())), lambda snap: inbox.put(('snap', snap, time.time())),
                             on_attach=lambda target, browser: inbox.put(('attached', {'target': target, 'browser': browser}, time.time())), verify=args.verify, on_verify=lambda body: inbox.put(('verify', {'t': round(time.time() * 1000), **body}, time.time())),
                             on_connect=lambda: inbox.put(('ready', {'t': round(time.time() * 1000)}, time.time())), on_read_failed=lambda body: inbox.put(('failed', body, time.time())),
                             on_facts=(lambda body: inbox.put(('facts', body, time.time()))) if args.report_focus else None)
    def browser_busy(): return cdp is not None and cdp.busy()
    send({'type': 'ready', 'bootMs': round((time.time() - t0) * 1000)})
    ordered = Ordered(); told = {}      # `told`: the last failure that `guarded` said
    dump = open(os.environ['AE_DUMP'], 'a', buffering=1) if os.environ.get('AE_DUMP') else None      # a log of what arrived and when, for finding what a run lost
    record = open(os.environ['AE_RECORD'].replace('%p', str(os.getpid())), 'a', buffering=1) if os.environ.get('AE_RECORD') else None      # everything the runtime was told, whole, for replay.py (%p: this process's number, for a run with more than one runtime)
    def note(kind, body, arrived):
        if record and kind in ('snap', 'page', 'ready'): record.write(json.dumps({'k': kind, 'arrived': arrived, 'body': body}, separators=(',', ':')) + '\n')
        if not dump: return
        row = {'kind': kind, 'arrived': round(arrived * 1000), **{k: body[k] for k in ('seq', 't', 'page', 'why', 'url', 'ms', 'key', 'cmd', 'error') if k in body}}
        if kind == 'snap': f = next((n for n in body['nodes'] if n['ix'] == body['focusIx']), None); row.update(nodes=len(body['nodes']), focus=f and f'{f["role"]} {f.get("name")}')
        dump.write(json.dumps(row) + '\n')

    def handle(kind, body, arrived_at=0):
        try:
            if kind in ('snap', 'failed'): pass      # a failed read is for AE_DUMP alone: a later tree may still answer what waits
            elif kind == 'page': predictor.on_page_event(body)
            elif kind == 'swept': predictor.collect_sweeps()
            elif kind in ('error', 'verify'): send({'type': 'record', 'rec': {'kind': kind, **body}})
            elif kind == 'facts': send({'type': 'record', 'rec': {'kind': 'page-facts', **body}})      # agreement mode's, for the table of units (cdp.py)
            elif kind in ('ready', 'attached'): send({'type': 'record', 'rec': start_record(kind, body, arrived_at)})
        except BaseException as e:
            import traceback; traceback.print_exc()
            send({'type': 'record', 'rec': {'kind': 'error', 'where': kind, 'message': f'{type(e).__name__}: {e}'}})

    def snapshots(final=False):
        for snap in ordered.ready(time.time(), final):
            try: predictor.on_snapshot(snap)
            except BaseException as e:
                import traceback; traceback.print_exc()
                send({'type': 'record', 'rec': {'kind': 'error', 'where': 'snapshot', 'message': f'{type(e).__name__}: {e}'}})

    def take(kind, body, arrived):
        """One thing that came while a drain waits; False for a quit."""
        note(kind, body, arrived)
        if kind == 'snap': ordered.add(body, arrived)
        elif kind == 'page': handle('page', body)
        elif kind == 'cmd' and body['cmd'] == 'quit': return False
        else: handle(kind, body, arrived)

    while True:
        try: kind, body, arrived = inbox.get(timeout=0.05)
        except queue.Empty:
            if cdp: cdp.wait_for_first_reads()      # a page's first tree is read before the speech of the last one goes on: the page may be closed before it is
            snapshots()
            guarded(send, 'idle', lambda: idle(predictor, browser_busy() or not inbox.empty(), ordered.held, time.time()), told)      # in this order: a tree is in the inbox before the browser's side stops being busy
            continue
        if cdp and kind in ('page', 'snap'): cdp.wait_for_first_reads()
        note(kind, body, arrived)
        if kind == 'snap': ordered.add(body, arrived); snapshots()
        elif kind == 'page': handle('page', body)
        elif kind == 'ready':      # the browser was reached again (Playwright replaced the worker's browser): what it told before is done with, and its numbers begin again
            snapshots(final=True); ordered.reset(); guarded(send, 'restart', predictor.restart, told); handle(kind, body, arrived)
        elif kind == 'cmd':
            if body['cmd'] == 'quit': break
            if body['cmd'] == 'drain':
                drain_inbox(inbox, take, browser_busy)      # whatever the browser is still posting, and reading
                take_the_rest(inbox, take, cdp)
                snapshots(final=True)
                stats = finished(predictor, send); stats['lostSnapshots'] = ordered.lost
                if cdp: stats['treeReads'] = cdp.reads
                send({'type': 'drained', 'id': body.get('id'), 'stats': stats})
        else: handle(kind, body, arrived)
    if cdp: cdp.stop()      # the reader processes end meanwhile with the sweeper: they are all given the 3 s before the middleware kills this process
    if sweeper: sweeper.close()
    if cdp: cdp.join()
    server.shutdown()


if __name__ == '__main__': main()
