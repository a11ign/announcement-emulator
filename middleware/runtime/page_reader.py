"""Each page's tree is read and converted in a reader process of its own, with its own DevTools connection (A11-613). Receiving and converting the tree of a very large page holds Python's lock for seconds: in the
runtime's own process that is time in which no other page is read, so that a test that closed its page meanwhile had no prediction.

    python -I page_reader.py --cdp <port> [--verify]
stdin:  {"page": <targetId>}                                  once: the page this process reads
        {"read": n, "visits": [...], "loaded": bool}          one read a line: what the runtime's connection heard since the last
stdout: {"attached": true}                                    the page is this process's
        {"read": n, "tree": ..., "cost": ..., "mismatches": ..., "axFound": ...} or {"read": n, "error": "..."}
        {"urgent": n, "since": t}                             read n is the first of a document (`incremental.Reader.urgent_since`); "since": null when it has been made
        {"want": "nodesUpdated"}                              the browser told this connection of a change, which the runtime's connection does not hear: read again
        {"gone": "..."}                                       the page, or the browser, is no more: the last line there is

It connects to the browser at once, so that it can be kept as a spare, and ends when its page goes, when its stdin does or when the browser does. `PageReaders` is the runtime's side of it.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__':
    sys.path.insert(0, HERE)
    import import_trace; import_trace.install()      # first, as main.py does: what this process reads from the bundle is traced too
import argparse, collections, json, queue, signal, subprocess, threading

import sweeper
from devtools import BROWSER_GONE, PAGE_CLOSED, Devtools, connect

ATTACH_LIMIT = 2.0      # seconds a process has to take its page: to start, to connect and to attach
READ_LIMIT = 60.0       # seconds a read is waited for: the round trips of a read each have their own timeout, this is for a process that says nothing at all
SLICE = 0.1
CAP = 8                 # processes reading pages at once; a page beyond it is read in the runtime's process

Answer = collections.namedtuple('Answer', 'tree cost mismatches ax_found')


def tell(reader, hints, visits, loaded):
    """What the browser said of a page since its last read, given to the page's `incremental.Reader`."""
    for nodes in hints: reader.updated(nodes)
    reader.visited(visits)
    if loaded: reader.loaded()


def line_of(message): return json.dumps(message, separators=(',', ':')) + '\n'


# ------------------------------------------------------------------------------------------------ the runtime's side

def command(port, verify):
    return [sys.executable, '-I', os.path.join(HERE, 'page_reader.py'), '--cdp', str(port), *(['--verify'] if verify else [])]


class Died(Exception):
    """The process reads nothing and did not say that its page had gone: it did not take the page in time, or it ended. The page is read in the runtime's process from then on."""


class PageProcess:
    """One reader process. `read` is called by one thread at a time, the one that reads the process's page."""
    def __init__(self, argv):
        self.child = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8')
        self.urgent_since = None      # as `incremental.Reader.urgent_since`, for `Cdp.wait_for_first_reads`
        self.attached = False; self.gone = None; self.asked = 0; self.on_want = lambda why: None
        self.lines = queue.Queue(); self.idle = threading.Event(); self.idle.set()
        threading.Thread(target=self._receive, daemon=True, name='page-reader').start()

    def alive(self): return self.child.poll() is None

    def attach(self, target, on_want):
        """Gives the process its page; `on_want(why)` is called when it says the page is to be read again."""
        self.on_want = on_want
        self._say({'page': target})

    def read(self, visits, loaded):
        """One read of the page (`Answer`). Raises RuntimeError where the read failed or the page is gone, and `Died` where the process is of no more use."""
        self.idle.clear()
        try:
            self.asked += 1
            self._say({'read': self.asked, 'visits': sorted(visits), 'loaded': loaded})
            if not self.attached: self._next(ATTACH_LIMIT); self.attached = True
            answer = self._next(READ_LIMIT)
        finally: self.urgent_since = None; self.idle.set()
        if 'error' in answer: raise RuntimeError(answer['error'])
        return Answer(answer['tree'], answer['cost'], answer['mismatches'], answer['axFound'])

    def _next(self, limit):
        """The next answer of the process, waited for `limit` seconds in slices: a runtime that could not run for a while (its own work holds Python's lock) counts that time as one slice, and does not take a process that has answered for dead."""
        for _ in range(round(limit / SLICE)):
            try: answer = self.lines.get(timeout=SLICE); break
            except queue.Empty: pass
        else: raise Died(f'no answer in {limit} s')
        if answer is None:
            self.lines.put(None)      # for the reads after this one
            if self.gone: raise RuntimeError(self.gone)
            raise Died('the process ended')
        if 'gone' in answer: self.gone = answer['gone']; raise RuntimeError(self.gone)
        return answer

    def _say(self, message):
        try: self.child.stdin.write(line_of(message)); self.child.stdin.flush()
        except (OSError, ValueError): pass      # the process has ended, or its input is closed: whoever waits for its answer finds that out

    def _receive(self):
        try:
            for line in self.child.stdout:
                message = json.loads(line)
                if 'urgent' in message: self.urgent_since = message['since']
                elif 'want' in message: self.on_want(message['want'])
                else: self.lines.put(message)
        finally: self.child.stdout.close(); self.lines.put(None)

    def end(self):
        """Ends the process without holding up the caller. A read in flight is let finish first: a tree that was read while its page was alive is handed on after the page closes."""
        def when_idle():
            self.idle.wait(READ_LIMIT)
            sweeper.end_children([self.child])
        threading.Thread(target=when_idle, daemon=True, name='page-reader-end').start()


class PageReaders:
    """The reader processes of one runtime: one for each page that has been read, and a spare that is started ahead, because a test that is quick has closed its page before a process started for it would be up."""
    def __init__(self, argv, cap=CAP):
        self.argv, self.cap = argv, cap
        self.lock = threading.Lock(); self.pages = {}; self.started = []; self.closed = False; self.refill = None
        self.spare = self._start()

    def of(self, page, target, on_want):
        """The process that reads `page` (a key that names it; `target` is its DevTools target), the same one for as long as the page lasts; None for a page that is read in the runtime's own process."""
        with self.lock:
            if page not in self.pages: self.pages[page] = self._take(target, on_want)
            return self.pages[page]

    def _start(self):
        try: process = PageProcess(self.argv)
        except OSError:
            import traceback; traceback.print_exc()
            return None
        self.started = [*(p for p in self.started if p.alive()), process]
        return process

    def _take(self, target, on_want):
        if self.closed or sum(1 for p in self.pages.values() if p and p.alive()) >= self.cap: return None
        process, self.spare = self.spare, None
        if process is None or not process.alive(): process = self._start()
        if process is None: return None
        process.attach(target, on_want)
        self.refill = threading.Thread(target=self._refill, daemon=True, name='page-reader-spare'); self.refill.start()      # off the path of the read
        return process

    def _refill(self):
        with self.lock:
            if self.spare is None and not self.closed: self.spare = self._start()

    def give_up(self, page):
        """The page's process is of no more use: the page is read in the runtime's process from now on."""
        with self.lock: process, self.pages[page] = self.pages.get(page), None
        if process: process.end()

    def drop(self, page):
        """The page has been closed."""
        with self.lock: process = self.pages.pop(page, None)
        if process: process.end()

    def restart(self):
        """The browser was launched again: every process's connection was to the one before."""
        with self.lock:
            if self.closed: return
            old = [*self.pages.values(), self.spare]; self.pages = {}; self.spare = self._start()
        for process in old:
            if process: process.end()

    def close(self):
        """Ends every process, a read in flight or not."""
        with self.lock: self.closed = True; self.pages = {}; self.spare = None
        if self.refill: self.refill.join()
        sweeper.end_children([process.child for process in self.started])


# ------------------------------------------------------------------------------------------------ the process's side

class PageConnection(Devtools):
    """The reader process's connection to the browser, and the one page it reads. That the page or the browser is gone is put in `inbox`, where the runtime's requests come too: a read asked for before then is answered first."""
    def __init__(self, ws, say, inbox):
        self.ws, self.say, self.inbox = ws, say, inbox
        self.lock = threading.Lock(); self.wake = threading.Condition(); self.next_id = 0; self.replies = {}; self.contexts = {}; self.hints = []; self.session = None
        threading.Thread(target=self._receive, daemon=True, name='cdp').start()

    def attach(self, target):
        [found] = self.call_many([('Target.attachToTarget', {'targetId': target, 'flatten': True})], timeout=ATTACH_LIMIT)
        self.session = found['sessionId']

    def enable(self):
        """What a read needs of the session. The browser says which script contexts there are before it answers."""
        self.call_many([('Runtime.enable', {}), ('Accessibility.enable', {})], self.session)

    def _receive(self):
        try:
            while True: self._handle(json.loads(self.ws.recv()))
        except (ConnectionError, OSError): pass
        finally: self._abandon_replies(); self.inbox.put({'gone': BROWSER_GONE})

    def _handle(self, message):
        if 'id' in message: return self._answered(message)
        method = message.get('method')
        if method == 'Target.detachedFromTarget' and message['params'].get('sessionId') == self.session:
            self._fail_session(self.session); self.inbox.put({'gone': PAGE_CLOSED})
        elif method == 'Accessibility.nodesUpdated' and message.get('sessionId') == self.session:
            with self.wake: self.hints.append(message['params'].get('nodes') or [])
            self.say({'want': 'nodesUpdated'})
        else: self._track_context(message)

    def read(self, reader, asked):
        """The answer to one read request."""
        with self.wake: hints, self.hints = self.hints, []
        tell(reader, hints, asked['visits'], asked['loaded'])
        contexts = self._contexts_of(self.session)
        try: tree = reader.read(lambda commands: self.call_many(commands, self.session), contexts.get)
        except Exception as e:      # as in the runtime's own process (`Cdp._serve`): a tree that cannot be read is one tree lost
            if not isinstance(e, (RuntimeError, TimeoutError, ConnectionError, OSError, ValueError)):
                import traceback; traceback.print_exc()
            return {'read': asked['read'], 'error': f'{type(e).__name__}: {e}'}
        return {'read': asked['read'], 'tree': tree, 'cost': reader.cost, 'mismatches': reader.mismatches, 'axFound': reader.ax_found}


def telling_reader(verify, say):
    """An `incremental.Reader` that says when it begins and ends the first read of a document, which the runtime waits for."""
    import incremental

    class Telling(incremental.Reader):
        reads = 0

        def read(self, call_many, contexts=lambda frame: None):
            self.reads += 1
            return super().read(call_many, contexts)

        def read_whole(self, *args):
            if self.urgent_since is None: return super().read_whole(*args)
            say({'urgent': self.reads, 'since': self.urgent_since})
            try: return super().read_whole(*args)
            finally: say({'urgent': self.reads, 'since': None})
    return Telling(verify=verify)


def serve(inbox, say, port, verify, closed):
    """Takes the page it is given and reads it when asked, until the page, the browser or the input (`None` in `inbox`, and `closed` set) is gone."""
    ws, _ = connect(port, closed.is_set)
    if ws is None: return
    page = PageConnection(ws, say, inbox)
    asked = inbox.get()
    if asked is None: return
    if 'gone' in asked: return say(asked)
    try: page.attach(asked['page'])
    except RuntimeError as e: return print(f'the page was not taken: {e}', file=sys.stderr)      # one that a quick test has closed already
    say({'attached': True}); page.enable()
    reader = telling_reader(verify, say)
    while True:
        asked = inbox.get()
        if asked is None: return
        if 'gone' in asked: return say(asked)
        say(page.read(reader, asked))


def main():
    signal.signal(signal.SIGTERM, sweeper.leave)
    ap = argparse.ArgumentParser(); ap.add_argument('--cdp', type=int, required=True); ap.add_argument('--verify', action='store_true')
    args = ap.parse_args()
    protocol = os.fdopen(os.dup(1), 'w', buffering=1, encoding='utf-8'); os.dup2(2, 1); sys.stdout = sys.stderr      # nothing else may be taken for an answer
    writing = threading.Lock()
    def say(message):
        line = line_of(message)
        try:
            with writing: protocol.write(line); protocol.flush()
        except OSError: sweeper.leave()      # the runtime has gone: there is no one to tell
    inbox = queue.Queue(); closed = threading.Event()
    def listen():
        for line in sys.stdin: inbox.put(json.loads(line))
        closed.set(); inbox.put(None)
    threading.Thread(target=listen, daemon=True, name='stdin').start()
    try: serve(inbox, say, args.cdp, args.verify, closed)
    except Exception:
        import traceback; traceback.print_exc()
    sweeper.leave()      # not by returning: the thread that reads stdin may hold its lock, which the interpreter's own end would wait for and abort on


if __name__ == '__main__': main()
