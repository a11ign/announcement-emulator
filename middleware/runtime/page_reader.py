"""Each page's tree is read and converted in a reader process of its own, with its own DevTools connection (A11-613). Receiving and converting the tree of a very large page holds Python's lock for seconds: in the
runtime's own process that is time in which no other page is read, so that a test that closed its page meanwhile had no prediction.

    python -I page_reader.py [--verify]
stdin:  {"page": <targetId>, "browser": <WebSocket address>}   once: the page this process reads, and the browser it is in
        {"read": n, "visits": [...], "loaded": bool}          one read a line: what the runtime's connection heard since the last
stdout: {"attached": true}                                    the page is this process's
        {"read": n, "nodes": [[ix, node], ...]}               some of the nodes of read n's tree, as many lines as it takes: the ones that differ from the tree the last read gave (all, for the first)
        {"read": n, "count": c, "tree": ..., "cost": ..., "mismatches": ..., "axFound": ...}      the end of the answer: how many nodes the tree has, and the rest of it. Or {"read": n, "error": "..."}
        {"urgent": n, "since": t}                             read n is the first of a document (`incremental.Reader.urgent_since`); "since": null when it has been made
        {"want": "nodesUpdated"}                              the browser told this connection of a change, which the runtime's connection does not hear: read again
        {"want": "loadComplete"}                              a document has loaded: the runtime's connection hears it too, but not always
        {"gone": "..."}                                       the page, or the browser, is no more: the last line there is

It loads its modules at once, so that it can be kept as a spare; it connects when it is given its page, to the address the runtime's own connection proved (own_browser.py), which no other browser serves. It ends when its page goes, when its stdin does (after `sweeper.CHILD_END_WAIT` seconds, even in the middle of a read) or when the browser does. `PageReaders` is the runtime's side of it.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__':
    sys.path.insert(0, HERE)
    import import_trace; import_trace.install()      # first, as main.py does: what this process reads from the bundle is traced too
import argparse, collections, json, queue, signal, subprocess, threading, traceback

import sweeper
from devtools import BROWSER_GONE, PAGE_CLOSED, Devtools
from wsclient import WebSocket

ATTACH_LIMIT = 2.0      # seconds a process has to take its page: to start, to connect and to attach
READ_LIMIT = 60.0       # seconds a read is waited for: the round trips of a read each have their own timeout, this is for a process that says nothing at all
SLICE = 0.1
CHUNK = 1000            # nodes in a line of an answer: parsing one holds Python's lock for about 10 ms, and a tree of 48,000 nodes in one line held it for half a second
CAP = 8                 # processes reading pages at once; a page beyond it is read in the runtime's process

Answer = collections.namedtuple('Answer', 'tree cost mismatches ax_found')


def tell(reader, hints, visits, loaded):
    """What the browser said of a page since its last read, given to the page's `incremental.Reader`."""
    for nodes in hints: reader.updated(nodes)
    reader.visited(visits)
    if loaded: reader.loaded()


def line_of(message): return json.dumps(message, separators=(',', ':')) + '\n'


# ------------------------------------------------------------------------------------------------ the runtime's side

def command(verify):
    return [sys.executable, '-I', os.path.join(HERE, 'page_reader.py'), *(['--verify'] if verify else [])]


class Died(Exception):
    """The process reads nothing and did not say that its page had gone: it did not take the page in time, or it ended. The page is read in the runtime's process from then on."""


class PageProcess:
    """One reader process. `read` is called by one thread at a time, the one that reads the process's page."""
    def __init__(self, argv):
        self.child = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8')
        self.urgent_since = None      # as `incremental.Reader.urgent_since`, for `Cdp.wait_for_first_reads`
        self.attached = False; self.gone = None; self.asked = 0; self.on_want = lambda why: None
        self.nodes = []      # the nodes of the tree the last read gave: what the next answer is a difference from, so that a node that did not change is the one the predictor already holds
        self.lines = queue.Queue(); self.idle = threading.Event(); self.idle.set()
        threading.Thread(target=self._receive, daemon=True, name='page-reader').start()

    def alive(self): return self.child.poll() is None

    def attach(self, browser, target, on_want):
        """Gives the process its page of the browser at `browser`; `on_want(why)` is called when it says the page is to be read again."""
        self.on_want = on_want
        self._say({'page': target, 'browser': browser})

    def read(self, visits, loaded):
        """One read of the page (`Answer`). Raises RuntimeError where the read failed or the page is gone, and `Died` where the process is of no more use."""
        self.idle.clear()
        try:
            self.asked += 1
            self._say({'read': self.asked, 'visits': sorted(visits), 'loaded': loaded})
            if not self.attached: self._next(ATTACH_LIMIT); self.attached = True
            changed = {}
            while 'nodes' in (answer := self._next(READ_LIMIT)): changed.update(answer['nodes'])
        finally: self.urgent_since = None; self.idle.set()
        if 'error' in answer: raise RuntimeError(answer['error'])
        return Answer({**answer['tree'], 'nodes': self._tree_of(answer['count'], changed)}, answer['cost'], answer['mismatches'], answer['axFound'])

    def _tree_of(self, count, changed):
        """The `count` nodes of the tree the answer carries: the ones of the tree before, but for those that `changed` (by their place)."""
        nodes = self.nodes[:count]; nodes += [None] * (count - len(nodes))
        for ix, node in changed.items(): nodes[ix] = node
        self.nodes = nodes
        return nodes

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
            self.nodes = []      # `PageReaders.started` still names the process: the page's last tree does not stay with it
        threading.Thread(target=when_idle, daemon=True, name='page-reader-end').start()


class PageReaders:
    """The reader processes of one runtime: one for each page that has been read, and a spare that is started ahead, because a test that is quick has closed its page before a process started for it would be up."""
    def __init__(self, argv, cap=CAP):
        self.argv, self.cap = argv, cap
        self.browser = None      # the WebSocket address of the browser the pages are in (`Cdp._connect`)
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
            traceback.print_exc()
            return None
        self.started = [*(p for p in self.started if p.alive()), process]
        return process

    def _take(self, target, on_want):
        if self.closed or sum(1 for p in self.pages.values() if p and p.alive()) >= self.cap: return None
        process, self.spare = self.spare, None
        if process is None or not process.alive(): process = self._start()
        if process is None: return None
        process.attach(self.browser, target, on_want)
        self.refill = threading.Thread(target=self._refill, daemon=True, name='page-reader-spare'); self.refill.start()      # off the path of the read
        return process

    def _refill(self):
        with self.lock:
            if self.spare is None and not self.closed: self.spare = self._start()

    def give_up(self, page):
        """The page's process is of no more use: the page is read in the runtime's process from now on."""
        with self.lock:
            process = self.pages.get(page)
            if page in self.pages: self.pages[page] = None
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
        """Ends every process, a read in flight or not, beside whatever else the caller ends: the middleware kills the runtime 3 s after it says quit, and what waits for processes one after the other may not be done by then. Returns the
        thread that ends them, for `join`."""
        with self.lock: self.closed = True; self.pages = {}; self.spare = None
        if self.refill: self.refill.join()
        ending = threading.Thread(target=sweeper.end_children, args=([process.child for process in self.started],), name='page-readers-end'); ending.start()
        return ending


# ------------------------------------------------------------------------------------------------ the process's side

class PageConnection(Devtools):
    """The reader process's connection to the browser, and the one page it reads. That the page or the browser is gone is put in `inbox`, where the runtime's requests come too: a read asked for before then is answered first."""
    def __init__(self, ws, say, inbox):
        self.ws, self.say, self.inbox = ws, say, inbox
        self.lock = threading.Lock(); self.wake = threading.Condition(); self.next_id = 0; self.replies = {}; self.contexts = {}; self.hints = []; self.session = None
        self.sent = []      # the nodes of the tree the last answer carried
        threading.Thread(target=self._receive, daemon=True, name='cdp').start()

    def attach(self, target):
        """Attaches to the page `target` once this connection has been told that it is a page: this one can have been made after the runtime's was cut, and nothing is sent to a page that has not been looked at on the connection that speaks to it (A11-1268)."""
        [looked] = self.call_many([('Target.getTargetInfo', {'targetId': target})], timeout=ATTACH_LIMIT)
        info = looked['targetInfo']
        if info['targetId'] != target or info['type'] != 'page': raise RuntimeError(PAGE_CLOSED)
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
        elif method == 'Accessibility.loadComplete' and message.get('sessionId') == self.session: self.say({'want': 'loadComplete'})      # for a page the runtime's own connection did not hear it of
        else: self._track_context(message)

    def read(self, reader, asked):
        """The lines that answer one read request."""
        with self.wake: hints, self.hints = self.hints, []
        tell(reader, hints, asked['visits'], asked['loaded'])
        contexts = self._contexts_of(self.session)
        try: tree = reader.read(lambda commands: self.call_many(commands, self.session), contexts.get)
        except Exception as e:      # as in the runtime's own process (`Cdp._serve`): a tree that cannot be read is one tree lost
            if not isinstance(e, (RuntimeError, TimeoutError, ConnectionError, OSError, ValueError)):
                traceback.print_exc()
            return [{'read': asked['read'], 'error': f'{type(e).__name__}: {e}'}]
        before, self.sent = self.sent, tree['nodes']
        return answer_lines(asked['read'], tree, before, reader)


def answer_lines(number, tree, before, reader):
    """The lines that answer read `number`, which gave `tree` (and `reader`'s cost): the nodes that differ from the ones of `before`, the tree the answer before it carried, in lines of CHUNK, then the rest. A node a patched read did not
    remake is the very object the read before gave (axtree.py makes a new one for each change), so what is the same is not sent, and the runtime keeps the node it has."""
    nodes = tree['nodes']
    changed = [[ix, node] for ix, node in enumerate(nodes) if ix >= len(before) or (node is not before[ix] and node != before[ix])]
    return [*({'read': number, 'nodes': changed[i:i + CHUNK]} for i in range(0, len(changed), CHUNK)),
            {'read': number, 'count': len(nodes), 'tree': {k: v for k, v in tree.items() if k != 'nodes'}, 'cost': reader.cost, 'mismatches': reader.mismatches, 'axFound': reader.ax_found}]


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


def serve(inbox, say, verify):
    """Takes the page it is given and reads it when asked, until the page, the browser or the input (`None` in `inbox`, and `closed` set) is gone."""
    asked = inbox.get()
    if asked is None: return
    page = PageConnection(WebSocket(asked['browser']), say, inbox)      # an address that cannot be reached ends the process, and the page is read in the runtime's (`Died`)
    try: page.attach(asked['page'])
    except RuntimeError: return say({'gone': PAGE_CLOSED})      # the browser has no such page: a quick test has closed it already
    say({'attached': True})
    try: page.enable()
    except RuntimeError: return say({'gone': PAGE_CLOSED})      # closed since
    reader = telling_reader(verify, say)
    while True:
        asked = inbox.get()
        if asked is None: return
        if 'gone' in asked: return say(asked)
        for line in page.read(reader, asked): say(line)


def main():
    signal.signal(signal.SIGTERM, sweeper.leave)
    import axtree, incremental      # now, while the browser is waited for: a page that closes in a few tens of ms is read from what is already loaded
    ap = argparse.ArgumentParser(); ap.add_argument('--verify', action='store_true')
    args = ap.parse_args()
    protocol = os.fdopen(os.dup(1), 'w', buffering=1, encoding='utf-8'); os.dup2(2, 1); sys.stdout = sys.stderr      # nothing else may be taken for an answer
    writing = threading.Lock()
    def say(message):
        line = line_of(message)
        try:
            with writing: protocol.write(line); protocol.flush()
        except OSError: sweeper.leave()      # the runtime has gone: there is no one to tell
    inbox = queue.Queue()
    sweeper.read_input(lambda line: inbox.put(json.loads(line)), lambda: inbox.put(None), sweeper.CHILD_END_WAIT)
    try: serve(inbox, say, args.verify)
    except Exception: traceback.print_exc()
    sweeper.leave()      # not by returning: the thread that reads stdin may hold its lock, which the interpreter's own end would wait for and abort on


if __name__ == '__main__': main()
