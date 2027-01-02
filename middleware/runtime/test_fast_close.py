"""A11-613: a test that closes its page soon after a very large page was opened keeps its events. The runtime process holds Python's lock for seconds with a large tree (prediction, the sweep's serialisation), and
the small page's tree must be read all the same, while its page is alive.

Nothing here needs NVDA or a browser: the browser is a fake one, in a process of its own so that it answers whatever the runtime's lock does, and it answers a read from a recorded page (test_incremental.py
`Browser`). `test_page_reader.py` uses it too.

    python test_fast_close.py --fake-browser [--fast-close]
stdout: {"port": n}, then nothing.
stdin:  {"tick": page} | {"changed": page} | {"loaded": page} | {"answer": page} | {"close": page} | {"close_once_read": page} | {"relaunch": true}; the browser ends when this does.
"""
import base64, hashlib, json, os, queue, socket, struct, subprocess, sys, threading, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp
import incremental
import page_raw
import page_reader
import page_script
import devtools
import main
from test_incremental import Browser, load
from wsclient import GUID, WebSocket

PAGES = ('A', 'B')
HOG = 3.0      # seconds the runtime holds Python's lock with the large page's tree: the time a process of its own has to read the small one, which closes as the hold ends


def page_of(name):
    """A recorded page under the name it goes by here, which is its title and so what its trees are known by."""
    raw = load()
    raw['page'] = {**raw['page'], 'title': name, 'url': f'http://x/{name}'}
    return raw


# ------------------------------------------------------------------------------------------------ the fake browser

def frame(text):
    payload = text.encode(); n = len(payload)
    size = bytes([n]) if n < 126 else bytes([126]) + struct.pack('>H', n) if n < 65536 else bytes([127]) + struct.pack('>Q', n)
    return b'\x81' + size + payload


class Connection:
    def __init__(self, sock, rest):
        self.sock = sock; self.writing = threading.Lock(); self.sessions = {}; self.installs = False      # sessions: session id -> page; installs: the runtime's connection, which puts the listener in
        self.ws = WebSocket.__new__(WebSocket); self.ws.sock, self.ws._buffer = sock, rest

    def send(self, message):
        try:
            with self.writing: self.sock.sendall(frame(json.dumps(message)))
        except OSError: pass


class Page:
    """One page of the fake browser. Its answers to reads are sent in order by a thread of its own, once `gate` is set."""
    def __init__(self, name):
        self.name = name; self.browser = Browser(page_of(name)); self.open = True
        self.gate = threading.Event(); self.gate.set(); self.answers = queue.Queue()
        self.once_read = None      # called once the last answer of a whole read has been sent
        threading.Thread(target=self._answer, daemon=True).start()

    def _answer(self):
        while True:
            connection, message, last = self.answers.get()
            self.gate.wait()
            connection.send(message)
            if last and self.once_read: self.once_read()


class FakeBrowser:
    def __init__(self, fast_close):
        self.fast_close = fast_close; self.pages = {name: Page(name) for name in PAGES}; self.connections = []; self.lock = threading.Lock(); self.made = 0
        if fast_close:
            for page in self.pages.values(): page.gate.clear()
        self.listener = socket.create_server(('127.0.0.1', 0)); self.port = self.listener.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True: threading.Thread(target=self._serve, args=(self.listener.accept()[0],), daemon=True).start()

    def _serve(self, sock):
        head = b''
        while b'\r\n\r\n' not in head: head += sock.recv(4096)
        head, rest = head.split(b'\r\n\r\n', 1)
        lines = head.decode().split('\r\n')
        headers = dict(line.split(': ', 1) for line in lines[1:])
        if 'Upgrade' not in headers:
            body = json.dumps({'Browser': 'Chrome/1.2.3.4', 'webSocketDebuggerUrl': f'ws://127.0.0.1:{self.port}/devtools'}).encode()
            sock.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n' % len(body) + body); sock.close(); return
        accept = base64.b64encode(hashlib.sha1((headers['Sec-WebSocket-Key'] + GUID).encode()).digest()).decode()
        sock.sendall(f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n'.encode())
        connection = Connection(sock, rest)
        with self.lock: self.connections.append(connection)
        try:
            while True: self._command(connection, json.loads(connection.ws.recv()))
        except (ConnectionError, OSError): pass

    def _attach(self, connection, page):
        with self.lock: self.made += 1; session = f'session-{self.made}'
        connection.sessions[session] = page
        return session

    def _command(self, connection, message):
        method, params, session = message['method'], message.get('params', {}), message.get('sessionId')
        def reply(result): connection.send({'id': message['id'], 'result': result, **({'sessionId': session} if session else {})})
        def refuse(): connection.send({'id': message['id'], 'error': {'message': 'Session with given id not found.'}})
        if method == 'Target.setAutoAttach':
            connection.installs = True; reply({})
            for name, page in self.pages.items():
                if page.open: connection.send({'method': 'Target.attachedToTarget', 'params': {'sessionId': self._attach(connection, page), 'targetInfo': {'type': 'page', 'targetId': name, 'url': f'http://x/{name}'}, 'waitingForDebugger': True}})
            return
        if method == 'Target.getTargetInfo':
            name = params['targetId']
            return reply({'targetInfo': {'targetId': name, 'type': 'page'}}) if self.pages[name].open else refuse()
        if method == 'Target.attachToTarget':
            page = self.pages[params['targetId']]
            return reply({'sessionId': self._attach(connection, page)}) if page.open else refuse()
        page = connection.sessions.get(session)
        if page is None: return reply({})
        if not page.open: return refuse()
        if method == 'Runtime.runIfWaitingForDebugger': reply({}); return self._tick(connection, session)
        if method.endswith(('.enable', '.addBinding', '.addScriptToEvaluateOnNewDocument')) or params.get('expression') == page_script.LISTENER: return reply({})
        last = params.get('expression') == page_raw.LISTENERS_JS      # the last question of a whole read (page_raw.py `fetch`)
        page.answers.put((connection, {'id': message['id'], 'sessionId': session, 'result': page.browser.answer(method, params)}, last))
        # Whoever reads the small page's tree has asked its first question, the probe: now the large one is answered. An earlier question of the runtime's would not do, or the hold could begin before the reader has been asked for that tree.
        if self.fast_close and page.name == 'B' and params.get('expression', '').startswith(incremental.PROBE.split('%s')[0]): self.pages['A'].gate.set()

    def _tick(self, connection, session):
        connection.send({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'payload': json.dumps({'e': 'tick', 'why': 'installed'})}})

    def _sessions_of(self, name):
        with self.lock: return [(connection, session) for connection in self.connections for session, page in list(connection.sessions.items()) if page.name == name]

    def tick(self, name):
        """The page's listener says it changed, to the connection that installed it."""
        for connection, session in self._sessions_of(name):
            if connection.installs: self._tick(connection, session)

    def changed(self, name):
        """The browser says a node changed, to every connection that has the page but the one that installed the listener."""
        for connection, session in self._sessions_of(name):
            if not connection.installs: connection.send({'method': 'Accessibility.nodesUpdated', 'sessionId': session, 'params': {'nodes': []}})

    def answer(self, name):
        """The page's reads are answered from now on."""
        self.pages[name].gate.set()

    def close_once_read(self, name):
        """The page closes by itself as soon as a whole read of it has been answered."""
        self.pages[name].once_read = lambda: self.close(name)

    def close(self, name):
        self.pages[name].open = False
        for connection, session in self._sessions_of(name): connection.send({'method': 'Target.detachedFromTarget', 'params': {'sessionId': session}})

    def loaded(self, name):
        """The browser says a document has loaded, to every connection that has the page but the one that installed the listener."""
        for connection, session in self._sessions_of(name):
            if not connection.installs: connection.send({'method': 'Accessibility.loadComplete', 'sessionId': session, 'params': {}})

    def relaunch(self, _):
        with self.lock: gone, self.connections = self.connections, []
        for connection in gone: connection.sock.shutdown(socket.SHUT_RDWR)


def fake_browser(fast_close):
    browser = FakeBrowser(fast_close)
    print(json.dumps({'port': browser.port}), flush=True)
    for line in sys.stdin:
        [(what, of)] = json.loads(line).items()
        getattr(browser, what)(of)
    os._exit(0)


class RunningBrowser:
    """The fake browser in its own process: what the tests hold."""
    def __init__(self, fast_close=False):
        self.child = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--fake-browser', *(['--fast-close'] if fast_close else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.port = json.loads(self.child.stdout.readline())['port']

    def say(self, what, of=True):
        self.child.stdin.write(json.dumps({what: of}) + '\n'); self.child.stdin.flush()

    def close(self):
        self.child.stdin.close(); self.child.wait(10); self.child.stdout.close()


# ------------------------------------------------------------------------------------------------ the test

def hog_of(seconds):
    """A call that holds Python's lock for about `seconds`: one loop in C, which lets no other thread in until it ends."""
    sample = 10_000_000
    began = time.perf_counter(); sum(range(sample)); count = int(sample * seconds / (time.perf_counter() - began))
    return lambda: sum(range(count))


class AFastTestAfterALargePage(unittest.TestCase):
    """Page A stands for the very large page, page B for the small one of the test that closes soon after. No clock closes B: each test says by what B's life ends."""
    def read_both(self, while_a_is_handed_on):
        # A busy host can take longer than the product allows to start a reader process, and the runtime would then read the page itself, which these tests are there to catch.
        patch = mock.patch.object(page_reader, 'ATTACH_LIMIT', main.DRAIN_LIMIT); patch.start(); self.addCleanup(patch.stop)
        browser = RunningBrowser(fast_close=True); self.addCleanup(browser.close)
        handed_on, closed = threading.Event(), threading.Event()
        def on_tree(snap):
            if snap['title'] == 'A': while_a_is_handed_on(browser)
            if snap['title'] == 'B': handed_on.set()
        def on_event(event):
            if event['e'] == 'closed': closed.set()      # B's: no test closes A
        connected = cdp.Cdp(devtools.AtPort(browser.port), on_event, on_tree); self.addCleanup(connected.stop)
        self.assertTrue(handed_on.wait(main.DRAIN_LIMIT), f'no tree of the page that closed was handed on: {connected.reads}')
        self.assertEqual(connected.reads.get('inProcess', 0), 0, 'a tree was read in the runtime process')
        self.assertTrue(closed.wait(main.DRAIN_LIMIT), 'the small page was never closed, so nothing was read of a page that closes')

    def test_it_has_a_tree_though_the_runtime_holds_pythons_lock_with_the_large_page(self):
        hog = hog_of(HOG)      # measured before there is a browser to keep waiting
        def hold(browser):
            browser.say('answer', 'B'); hog(); browser.say('close', 'B')
        self.read_both(hold)

    def test_it_has_a_tree_when_nothing_holds_the_lock(self):
        def close_in_flight(browser):
            browser.say('close_once_read', 'B'); browser.say('answer', 'B')
        self.read_both(close_in_flight)


if __name__ == '__main__':
    if '--fake-browser' in sys.argv: fake_browser('--fast-close' in sys.argv)
    else: unittest.main()
