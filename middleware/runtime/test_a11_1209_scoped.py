"""A11-1209: the runtime reads one page of a browser that was open before it came (scoped.py), nothing else of that browser, and leaves the page as it was.

The runtime reaches its browser through a relay of the test's own, which keeps every DevTools command the runtime and its reader processes send. In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full
layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing; what needs none of them runs everywhere."""
import argparse, http.server, json, os, pathlib, shutil, socket, sqlite3, struct, subprocess, tempfile, threading, time, unittest

import main, scoped, wsclient
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
NODE = shutil.which('node')


def chromium():
    """The Chromium to run, or None."""
    given = os.environ.get('AE_CHROME')
    if given: return given if os.path.exists(given) else None
    if not NODE: return None
    asked = subprocess.run([NODE, '-e', "process.stdout.write(require('@playwright/test').chromium.executablePath())"], capture_output=True, text=True, cwd=HERE.parent)
    return asked.stdout if asked.returncode == 0 and os.path.exists(asked.stdout) else None


CHROMIUM = chromium()


# ------------------------------------------------------------------------------------------------ without a browser

class TheArguments(unittest.TestCase):
    def refusal(self, **given):
        return main.scope_refusal(argparse.Namespace(**{'address': None, 'target': None, 'cdp': 0, 'browser_mark': None, 'follow_nvda_focus': False, 'scroll_as_nvda': False, **given}))

    def test_a_literal_loopback_address_of_a_browser_with_a_target_is_taken(self):
        for address in ('ws://127.0.0.1:9222/devtools/browser/ab-12', 'ws://127.8.0.1:9222/devtools/browser/ab-12', 'ws://[::1]:9222/devtools/browser/ab-12'):
            self.assertIsNone(self.refusal(address=address, target='T'), address)
        self.assertIsNone(self.refusal())

    def test_any_other_address_is_refused(self):
        for address in ('ws://example.com:9222/devtools/browser/a', 'ws://localhost:9222/devtools/browser/a', 'ws://10.0.0.1:9222/devtools/browser/a', 'ws://127.0.0.1.example.com:1/devtools/browser/a',
                        'ws://user@127.0.0.1:9222/devtools/browser/a', 'ws://127.0.0.1:1@example.com:2/devtools/browser/a', 'wss://127.0.0.1:9222/devtools/browser/a', 'ws://127.0.0.1/devtools/browser/a',
                        'ws://127.0.0.1:9222/devtools/page/a', 'ws://127.0.0.1:9222/devtools/browser/a?next=ws://example.com', 'ws://127.0.0.1:9222/devtools/browser/a\n'):
            self.assertIn('--address is a ws://', self.refusal(address=address, target='T') or '', address)

    def test_the_two_are_given_together_and_with_nothing_that_finds_a_browser_or_acts_on_the_page(self):
        address = 'ws://127.0.0.1:9222/devtools/browser/a'
        self.assertIn('together', self.refusal(address=address))
        self.assertIn('together', self.refusal(target='T'))
        for name, value in (('cdp', 9222), ('browser_mark', 'm'), ('follow_nvda_focus', True), ('scroll_as_nvda', True)):
            self.assertIn('--' + name.replace('_', '-'), self.refusal(address=address, target='T', **{name: value}))

    def test_the_engine_ends_at_once_on_an_address_it_will_not_read(self):
        ran = subprocess.run([os.sys.executable, '-I', str(HERE / 'main.py'), '--address', 'ws://example.com:9222/devtools/browser/a', '--target', 'T'], capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.returncode, 2)
        self.assertIn('--address is a ws://', ran.stderr)


class TheFlags(unittest.TestCase):
    def test_only_foresays_own_are_named_and_the_command_line_is_not_repeated(self):
        line = '"/opt/chrome" "--force-renderer-accessibility" --user-data-dir=/home/someone/private --disable-renderer-backgrounding --disable-blink-features=Other,AccessibilityWhitespaceOnlyAltIsEmpty'
        self.assertEqual(scoped.flags_in(line), ['--force-renderer-accessibility', '--disable-renderer-backgrounding', '--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty'])

    def test_of_a_switch_given_twice_the_last_counts(self):
        self.assertEqual(scoped.flags_in('--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty --disable-blink-features=Other'), [])
        self.assertEqual(scoped.flags_in(''), [])


class AnAddressThatIsNotThere(unittest.TestCase):
    def setUp(self):
        self.limits = scoped.GONE_AFTER, scoped.MUTE_AFTER, scoped.ANSWER_LIMIT
        scoped.GONE_AFTER, scoped.MUTE_AFTER, scoped.ANSWER_LIMIT = 0.3, 1.2, 0.2

    def tearDown(self): scoped.GONE_AFTER, scoped.MUTE_AFTER, scoped.ANSWER_LIMIT = self.limits

    def reach(self, port):
        finder = scoped.Pinned(f'ws://127.0.0.1:{port}/devtools/browser/a'); began = time.monotonic()
        self.assertEqual(finder.connect(lambda: time.monotonic() - began > 10), (None, None, None))
        return finder.gone, time.monotonic() - began

    def listener(self, answer):
        server = socket.create_server(('127.0.0.1', 0)); self.addCleanup(server.close); asked = []
        def serve():
            while True:
                try: client, _ = server.accept()
                except OSError: return
                asked.append(client); client.recv(4096)
                if answer: client.sendall(answer); client.close()
        threading.Thread(target=serve, daemon=True).start()
        return server.getsockname()[1], asked

    def test_nobody_listening_is_given_up_after_the_short_time(self):
        with socket.create_server(('127.0.0.1', 0)) as held: port = held.getsockname()[1]
        gone, took = self.reach(port)
        self.assertTrue(gone); self.assertGreaterEqual(took, 0.3); self.assertLess(took, 1.0)

    def test_a_refused_handshake_is_not_tried_again(self):
        port, asked = self.listener(b'HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n')
        gone, took = self.reach(port)
        self.assertEqual((gone, len(asked)), (True, 1)); self.assertLess(took, 0.3)

    def test_one_that_takes_the_connection_and_does_not_answer_is_tried_for_the_long_time(self):
        port, asked = self.listener(None)
        gone, took = self.reach(port)
        self.assertTrue(gone); self.assertGreaterEqual(took, 1.2); self.assertGreater(len(asked), 1)

    def test_a_run_that_is_ending_stops_the_reach_and_says_nothing_is_gone(self):
        finder = scoped.Pinned('ws://127.0.0.1:1/devtools/browser/a')
        self.assertEqual(finder.connect(lambda: True), (None, None, None))
        self.assertFalse(finder.gone)


def connection(**held):
    """A `ScopedCdp` with no browser: only what `held` gives it, and what it sends and tells kept."""
    it = scoped.ScopedCdp.__new__(scoped.ScopedCdp)
    it.sent, it.told = [], []; it.putting = threading.RLock()
    it._send = lambda method, params=None, session=None: it.sent.append((method, params, session))
    it.on_scope = it.told.append
    for name, value in {'target': 'T', 'page_session': 'page', 'frames': {}, 'url_of': {}, **held}.items(): setattr(it, name, value)
    return it


class WhatIsAttachedUnasked(unittest.TestCase):
    def test_only_the_chosen_page_and_a_frame_of_it_are_wanted(self):
        it = connection()
        self.assertTrue(it._wanted_target({'type': 'page', 'targetId': 'T'}, None))
        self.assertTrue(it._wanted_target({'type': 'iframe', 'targetId': 'F'}, 'page'))
        for info, parent in (({'type': 'page', 'targetId': 'U'}, None), ({'type': 'page', 'targetId': 'T'}, 'page'), ({'type': 'iframe', 'targetId': 'F'}, None), ({'type': 'iframe', 'targetId': 'F'}, 'other'),
                             ({'type': 'worker', 'targetId': 'W'}, 'page'), ({'type': 'service_worker', 'targetId': 'T'}, None)):
            self.assertFalse(it._wanted_target(info, parent), (info, parent))

    def test_any_other_is_let_run_and_detached_and_nothing_is_put_in_it(self):
        it = connection()
        it._handle({'method': 'Target.attachedToTarget', 'sessionId': 'page', 'params': {'sessionId': 'w', 'waitingForDebugger': True, 'targetInfo': {'type': 'worker', 'targetId': 'W'}}})
        it._handle({'method': 'Target.attachedToTarget', 'params': {'sessionId': 'u', 'targetInfo': {'type': 'page', 'targetId': 'U'}}})
        self.assertEqual(it.sent, [('Runtime.runIfWaitingForDebugger', {}, 'w'), ('Target.detachFromTarget', {'sessionId': 'w'}, 'page'), ('Target.detachFromTarget', {'sessionId': 'u'}, None)])


class TheAddressOfThePage(unittest.TestCase):
    def test_only_the_main_frame_moves_it_and_a_move_to_where_it_is_is_none(self):
        it = connection(url_of={'T': 'http://a/'})
        it._moved('Page.frameNavigated', {'frame': {'id': 'F', 'parentId': 'T', 'url': 'http://frame/'}})
        it._moved('Page.navigatedWithinDocument', {'frameId': 'F', 'url': 'http://frame/#x'})
        it._moved('Page.frameNavigated', {'frame': {'id': 'T', 'url': 'http://a/'}})
        self.assertEqual(it.told, [])
        it._moved('Page.frameNavigated', {'frame': {'id': 'T', 'url': 'http://b/', 'urlFragment': '#y'}})
        it._moved('Page.navigatedWithinDocument', {'frameId': 'T', 'url': 'http://b/z'})
        self.assertEqual([t['url'] for t in it.told], ['http://b/#y', 'http://b/z'])


class NothingIsPutInOnceTheDetachHasBegun(unittest.TestCase):
    def leaving(self):
        it = connection(detaching=True, installed=set(), installed_page=threading.Event())
        it._post = lambda *a, **k: it.sent.append(a)
        it.installed_page.set()
        return it

    def test_no_listener_is_run_again_and_no_frame_is_cured_or_listened_on(self):
        it = self.leaving()
        it._run_listener('page'); it._cure('page', 1, 'unlistened'); it._install('page', 'T')
        self.assertEqual(it.sent, [])
        it._install_frame('f', 'page', 'F')
        self.assertEqual(it.sent, [('Runtime.runIfWaitingForDebugger', {}, 'f')])


class WhatIsSaidToBeLeft(unittest.TestCase):
    def left(self, port):
        it = connection(finder=scoped.Pinned(f'ws://127.0.0.1:{port}/devtools/browser/a'))
        said = []; it.on_left_behind = lambda: said.append(True)
        it._left_behind()
        return said

    def test_a_listener_of_a_browser_that_is_there_and_not_of_one_that_has_gone(self):
        with socket.create_server(('127.0.0.1', 0)) as held:
            port = held.getsockname()[1]
            self.assertEqual(self.left(port), [True])
        self.assertEqual(self.left(port), [])


class TheOrderOfTheDetach(unittest.TestCase):
    def test_the_listeners_are_stopped_again_once_nothing_puts_them_in(self):
        it = connection(new_document_scripts={'page': '1'})
        order = []
        it._stop_listeners = lambda sessions, deadline: order.append('stop') or True
        it._post = lambda method, params, session: order.append(method)
        self.assertTrue(it._stop_and_remove('page', time.monotonic() + 5))
        self.assertEqual(order, ['stop', 'Page.removeScriptToEvaluateOnNewDocument', 'Runtime.removeBinding', 'stop', 'Accessibility.disable', 'Page.disable', 'Runtime.disable'])


class WhatIsNotAPageToWatch(unittest.TestCase):
    def test_a_target_of_another_kind_or_another_name_is_not_attached_to(self):
        for info in ({'type': 'iframe', 'targetId': 'T'}, {'type': 'page', 'targetId': 'U'}):
            it = connection(ended=False, generation=1); it._post = lambda *a, **k: it.sent.append(a)
            it._checked({'result': {'targetInfo': {**info, 'url': 'http://x/'}}})
            self.assertEqual((it.told, it.sent), ([{'state': 'page-closed'}], []), info)


class APageThatIsLeft(unittest.TestCase):
    def test_it_is_not_told_as_a_page_that_closed(self):
        delivered = []
        it = connection(detaching=True, on_page_closed=delivered.append)
        it._deliver = delivered.append
        it._tell_closed(0)
        self.assertEqual(delivered, [])
        it.detaching = False
        it._tell_closed(0)
        self.assertEqual(len(delivered), 2)


class AFrameThatStillHasItsListener(unittest.TestCase):
    def test_one_whose_stop_threw_or_whose_browser_went(self):
        failed = scoped.ScopedCdp._stop_failed
        self.assertTrue(failed({'result': {'result': {}, 'exceptionDetails': {'text': 'Uncaught'}}}))
        self.assertTrue(failed({'error': {'message': scoped.BROWSER_GONE}}))
        self.assertFalse(failed({'result': {'result': {'type': 'undefined'}}}))
        self.assertFalse(failed({'error': {'message': 'Cannot find context with specified id'}}))


# ------------------------------------------------------------------------------------------------ in a real browser

PAGE = """<!doctype html><title>Chosen page</title>
<h1>Chosen heading</h1>
<a href="#one">First link</a>
<label>Your name <input id="name"></label>
<button id="open" onclick="window.open('/opened.html')">Open a window</button>
<div id="host"></div>
<iframe title="Other site" src="http://localhost:PORT/frame.html"></iframe>
<iframe title="Same site" src="/same.html"></iframe>
<div style="height: 3000px"></div>
<script>document.getElementById('host').attachShadow({mode: 'open'}).innerHTML = '<button>Shadow button</button>';</script>
"""
PAGES = {'/chosen.html': PAGE, '/frame.html': '<!doctype html><title>Framed</title><button>Framed button</button>',
         '/same.html': '<!doctype html><title>Near</title><button>Near button</button>',
         '/unrelated.html': '<!doctype html><title>Unrelated page</title><h1>Secret heading</h1><input value="secret value">',
         '/opened.html': '<!doctype html><title>Opened window</title><h1>Opened heading</h1>'}


class Site(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(handler):
                body = PAGES.get(handler.path, '').replace('PORT', str(self.server_port)).encode()
                handler.send_response(200 if body else 404); handler.send_header('content-type', 'text/html'); handler.send_header('content-length', str(len(body))); handler.end_headers(); handler.wfile.write(body)
            def log_message(handler, *a): pass
        super().__init__(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def url(self, path): return f'http://127.0.0.1:{self.server_port}{path}'


class Browser:
    """A browser somebody else started, and the test's own DevTools client of it."""
    def __init__(self, *switches, folder=None):
        self.folder = folder or tempfile.mkdtemp(prefix='a11-1209-')
        pathlib.Path(self.folder, 'DevToolsActivePort').unlink(missing_ok=True)      # a profile that was used before names the last port
        self.process = subprocess.Popen([CHROMIUM, '--headless=new', '--no-sandbox', '--no-first-run', '--remote-debugging-port=0', '--site-per-process', f'--user-data-dir={self.folder}', *switches, 'about:blank'],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        file = pathlib.Path(self.folder) / 'DevToolsActivePort'
        deadline = time.time() + 30
        while not (file.exists() and len(file.read_text().split()) == 2):
            if time.time() > deadline: raise RuntimeError('the browser did not start')
            time.sleep(0.05)
        port, self.path = file.read_text().split()
        self.port = int(port); self.address = f'ws://127.0.0.1:{port}{self.path}'
        self.ws = wsclient.WebSocket(self.address); self.ws.sock.settimeout(20); self.number = 0; self.events = []

    def send(self, method, params=None, session=None):
        self.number += 1
        self.ws.send(json.dumps({'id': self.number, 'method': method, 'params': params or {}, **({'sessionId': session} if session else {})}))
        while (message := json.loads(self.ws.recv())).get('id') != self.number: self.events.append(message)
        if 'error' in message: raise RuntimeError(f'{method}: {message["error"]["message"]}')
        return message['result']

    def open(self, url):
        """(target, session) of a new tab at `url`, once it has loaded."""
        target = self.send('Target.createTarget', {'url': url})['targetId']
        session = self.send('Target.attachToTarget', {'targetId': target, 'flatten': True})['sessionId']
        self.wait(lambda: self.value(session, 'location.href !== "about:blank" && document.readyState') == 'complete', f'{url} to load')
        return target, session

    def value(self, session, expression):
        return self.send('Runtime.evaluate', {'expression': expression, 'returnByValue': True}, session)['result'].get('value')

    def wait(self, ready, what, seconds=30):
        deadline = time.time() + seconds
        while not ready():
            if time.time() > deadline: raise AssertionError(f'timed out waiting for {what}')
            time.sleep(0.05)

    def key(self, session, key='Tab', code='Tab', number=9):
        for kind in ('rawKeyDown', 'keyUp'): self.send('Input.dispatchKeyEvent', {'type': kind, 'key': key, 'code': code, 'windowsVirtualKeyCode': number}, session)

    def click_heading(self, session):
        """A press on the heading: the next Tab goes on from the top of the page."""
        x, y = self.value(session, '(r => [r.x + 5, r.y + 5])((scrollTo(0, 0), document.querySelector("h1").getBoundingClientRect()))')
        for kind in ('mousePressed', 'mouseReleased'): self.send('Input.dispatchMouseEvent', {'type': kind, 'x': x, 'y': y, 'button': 'left', 'clickCount': 1}, session)

    def pages(self):
        return sorted((t['targetId'], t['url']) for t in self.send('Target.getTargets')['targetInfos'] if t['type'] == 'page')

    def kill(self):
        self.process.kill(); self.process.wait()

    def quit(self):
        """Closed as its person closes it: what it keeps is written to its profile, which stays."""
        self.send('Browser.close'); self.process.wait(30); self.ws.close()

    def close(self):
        self.ws.close(); self.kill(); shutil.rmtree(self.folder, ignore_errors=True)


class Relay:
    """Between the runtime and its browser: every command that goes through is kept, and the connections can be cut while the browser lives."""
    def __init__(self, port):
        self.to = port; self.commands = []; self.sockets = []; self.connections = 0
        self.numbering = threading.Lock()      # a connection is either cut by `cut` or numbered after what it returns
        self.flowing = threading.Event(); self.flowing.set()
        self.server = socket.create_server(('127.0.0.1', 0)); self.port = self.server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try: client, _ = self.server.accept()
            except OSError: return
            try: browser = socket.create_connection(('127.0.0.1', self.to))
            except OSError: client.close(); continue
            with self.numbering:
                self.connections += 1; number = self.connections; self.sockets += [client, browser]
            threading.Thread(target=self._commands, args=(client, browser, number), daemon=True).start()
            threading.Thread(target=self._pass, args=(browser, client), daemon=True).start()

    def _pass(self, source, sink):
        try:
            while chunk := source.recv(65536): self.flowing.wait(); sink.sendall(chunk)
        except OSError: pass
        finally:
            for end in (source, sink):
                try: end.shutdown(socket.SHUT_RDWR)
                except OSError: pass

    def _commands(self, client, browser, connection):
        """Passes on what the runtime sends, reading each masked frame of it after the handshake."""
        held = b''
        def read(n):
            nonlocal held
            while len(held) < n:
                chunk = client.recv(65536)
                if not chunk: raise OSError('closed')
                self.flowing.wait(); browser.sendall(chunk); held += chunk
            out, held = held[:n], held[n:]
            return out
        try:
            head = b''
            while not head.endswith(b'\r\n\r\n'): head += read(1)
            while True:
                first, second = read(2); length = second & 0x7F
                if length == 126: length = struct.unpack('>H', read(2))[0]
                elif length == 127: length = struct.unpack('>Q', read(8))[0]
                mask = read(4); data = bytes(b ^ mask[i % 4] for i, b in enumerate(read(length)))
                if first & 0x0F == 1: self.commands.append((connection, json.loads(data)))
        except OSError: pass
        finally:
            for end in (client, browser):
                try: end.shutdown(socket.SHUT_RDWR)
                except OSError: pass

    def cut(self):
        """Cuts every connection there is, and returns the number of the last one: what is numbered above it was opened after the cut."""
        with self.numbering: cut, self.sockets, last = self.sockets, [], self.connections
        for end in cut:
            try: end.shutdown(socket.SHUT_RDWR)
            except OSError: pass
        return last

    def opened_after(self, number):
        """{connection: the methods sent on it, in order} of the connections numbered above `number`."""
        found = {}
        for connection, command in list(self.commands):
            if connection > number: found.setdefault(connection, []).append(command['method'])
        return found

    def stall(self):
        """Neither side is read any more (after what is in hand), and no connection ends: a browser that has stopped reading its socket."""
        self.flowing.clear()

    def resume(self): self.flowing.set()

    def close(self): self.server.close(); self.cut(); self.resume()


# `main.py` with its main loop held for a quarter of a minute once it has been told of a window, as a long read or a full pipe holds it
HELD = f'''import sys, time
sys.path.insert(0, {str(HERE)!r})
import main
handle = main.Feed.handle
def held(self, kind, body, arrived_at=0):
    handle(self, kind, body, arrived_at)
    if kind == 'scope' and body['state'] == 'window-opened': time.sleep(15)
main.Feed.handle = held
main.main()'''


class Engine:
    def __init__(self, *arguments, program=(str(HERE / 'main.py'),)):
        self.messages = []
        self.process = subprocess.Popen([str(PYTHON), '-I', *program, '--no-sweeps', '--tell-pages', *arguments], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                        env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.errors = []
        self.threads = [threading.Thread(target=lambda: self.messages.extend(json.loads(line) for line in self.process.stdout), daemon=True),
                        threading.Thread(target=lambda: self.errors.extend(self.process.stderr), daemon=True)]
        for thread in self.threads: thread.start()

    def scopes(self): return [m for m in list(self.messages) if m['type'] == 'scope']

    def states(self): return [m['state'] for m in self.scopes()]

    def speech(self): return [m['rec']['text'] for m in list(self.messages) if m['type'] == 'record' and m['rec']['kind'] == 'speech']

    def wait(self, ready, what, seconds=60):
        deadline = time.time() + seconds
        while not ready():
            if time.time() > deadline or (self.process.poll() is not None and not ready()): raise AssertionError(f'timed out waiting for {what}: {self.messages[-20:]} {"".join(self.errors[-20:])}')
            time.sleep(0.05)

    def watching(self):
        self.wait(lambda: any(m['type'] == 'page' for m in list(self.messages)), 'the listener to be in')

    def say(self, **command): self.process.stdin.write(json.dumps(command) + '\n'); self.process.stdin.flush()

    def end(self):
        """(exit code, seconds it took), once the input has ended."""
        began = time.monotonic()
        if not self.process.stdin.closed: self.process.stdin.close()
        code = self.process.wait(30); took = time.monotonic() - began
        for thread in self.threads: thread.join(10)
        return code, took

    def close(self):
        if self.process.poll() is None: self.process.kill(); self.process.wait()
        for thread in self.threads: thread.join(10)
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            if not stream.closed: stream.close()


def listeners(browser, session):
    """How many listeners of each type the window, the document and the shadow root of the chosen page have."""
    found = []
    for expression in ('window', 'document', 'document.getElementById("host")?.shadowRoot'):
        of = browser.send('Runtime.evaluate', {'expression': expression}, session)['result'].get('objectId')
        found.append(sorted(l['type'] for l in browser.send('DOMDebugger.getEventListeners', {'objectId': of}, session)['listeners']) if of else [])
    return found


FRAME = 'JSON.stringify([Object.getOwnPropertyNames(frames[1]).sort(), frames[1].document.activeElement.tagName])'      # the frame of the page's own site


def other_site(browser):
    """(own names of the window, listener types) of the frame of another site, which has a target of its own."""
    [target] = [t['targetId'] for t in browser.send('Target.getTargets', {'filter': [{'type': 'iframe'}]})['targetInfos']]
    session = browser.send('Target.attachToTarget', {'targetId': target, 'flatten': True})['sessionId']
    of = browser.send('Runtime.evaluate', {'expression': 'window'}, session)['result']['objectId']
    found = browser.value(session, 'Object.getOwnPropertyNames(window).sort()'), sorted(l['type'] for l in browser.send('DOMDebugger.getEventListeners', {'objectId': of}, session)['listeners'])
    browser.send('Target.detachFromTarget', {'sessionId': session})
    return found


def same_site(browser, session):
    found = []
    for expression in ('frames[1]', 'frames[1].document'):
        of = browser.send('Runtime.evaluate', {'expression': expression}, session)['result']['objectId']
        found.append(sorted(l['type'] for l in browser.send('DOMDebugger.getEventListeners', {'objectId': of}, session)['listeners']))
    return browser.value(session, FRAME), found


def assert_page_checked_first(case, relay, cut):
    """On no connection opened after `cut` is anything but the browser's version asked before the page has been looked at."""
    for connection, methods in relay.opened_after(cut).items():
        before = methods[:methods.index('Target.getTargetInfo')] if 'Target.getTargetInfo' in methods else methods
        case.assertEqual([m for m in before if m != 'Browser.getVersion'], [], f'connection {connection}: {methods}')


STATE = 'JSON.stringify([Object.getOwnPropertyNames(window).sort(), location.href, scrollX, scrollY, document.activeElement.id, document.getElementById("name").value, document.cookie, Object.entries(localStorage)])'


@unittest.skipUnless(HAVE and CHROMIUM, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS and a Chromium")
class AttachedToOnePage(unittest.TestCase):
    def setUp(self):
        self.site = Site(); self.addCleanup(self.site.server_close); self.addCleanup(self.site.shutdown)
        self.browser = Browser(); self.addCleanup(self.browser.close)
        self.other = self.browser.open(self.site.url('/unrelated.html'))
        self.target, self.session = self.browser.open(self.site.url('/chosen.html'))
        self.relay = Relay(self.browser.port); self.addCleanup(self.relay.close)
        self.address = f'ws://127.0.0.1:{self.relay.port}{self.browser.path}'

    def attach(self, target=None, address=None, **engine):
        engine = Engine('--address', address or self.address, '--target', target or self.target, **engine); self.addCleanup(engine.close)
        return engine

    def tab(self, engine, expected):
        self.browser.key(self.session)
        engine.wait(lambda: any(expected in text for text in engine.speech()), f'{expected!r} to be said, of {engine.speech()}')

    def assertScoped(self):
        """No command of the runtime asks the browser for all its pages, names another page, or is sent to a session that is not the page's or a frame's of it."""
        commands = [command for _, command in self.relay.commands]
        self.assertTrue(commands)
        self.assertEqual([c for c in commands if c['method'] in ('Target.setDiscoverTargets', 'Target.getTargets', 'Target.activateTarget', 'Page.bringToFront', 'Page.navigate', 'Page.reload', 'Browser.close', 'Target.closeTarget')
                          or c['method'].startswith(('Emulation.', 'Input.'))], [])
        for c in commands:
            if c['method'] == 'Target.setAutoAttach':
                self.assertIn('sessionId', c)
                self.assertEqual(c['params'].get('filter'), [{'type': 'iframe'}])
            if c['method'] in ('Target.attachToTarget', 'Target.getTargetInfo'): self.assertEqual(c['params']['targetId'], self.target)

    def test_one_page_is_read_and_nothing_of_another_tab_or_browser(self):
        second = Browser(); self.addCleanup(second.close)
        second.open(self.site.url('/unrelated.html'))
        engine = self.attach(); engine.watching()
        for expected in ('First link', 'Your name', 'Open a window', 'Shadow button', 'Framed button'): self.tab(engine, expected)
        before = len(self.browser.pages())
        self.browser.send('Runtime.evaluate', {'expression': 'document.getElementById("open").click()', 'userGesture': True}, self.session)
        engine.wait(lambda: 'window-opened' in engine.states(), 'the window to be told of')
        self.browser.wait(lambda: len(self.browser.pages()) == before + 1, 'the window')
        self.browser.send('Runtime.evaluate', {'expression': 'location.hash = "#moved"'}, self.session)
        engine.wait(lambda: 'navigated' in engine.states(), 'the navigation to be told of')
        engine.say(cmd='drain', id=1); engine.wait(lambda: any(m['type'] == 'drained' for m in engine.messages), 'the drain')
        engine.say(cmd='quit'); self.assertEqual(engine.end()[0], 0)
        self.assertScoped()
        self.assertTrue([c for connection, c in self.relay.commands if connection > 1 and c['method'] == 'DOMSnapshot.captureSnapshot'], 'no reader process read through the relay')
        told = json.dumps(engine.messages)
        for secret in ('Secret heading', 'Opened heading', 'Unrelated page', 'unrelated.html', 'opened.html', self.browser.folder): self.assertNotIn(secret, told)
        watching = next(m for m in engine.scopes() if m['state'] == 'watching')
        self.assertEqual(watching['url'], self.site.url('/chosen.html'))
        self.assertEqual(watching['flags'], [])
        self.assertRegex(watching['build'], r'^\d+\.\d+\.\d+\.\d+$')
        self.assertGreater(min(watching['width'], watching['height']), 0)
        self.assertEqual(next(m for m in engine.scopes() if m['state'] == 'navigated')['url'], self.site.url('/chosen.html') + '#moved')
        self.assertNotIn('url', next(m for m in engine.scopes() if m['state'] == 'window-opened'))
        types = [(m['type'], m.get('state')) for m in engine.messages if m['type'] in ('scope', 'page')]
        self.assertEqual(types[:2], [('scope', 'watching'), ('page', None)])

    def test_the_flags_a_browser_was_started_with_are_told(self):
        flagged = Browser('--force-renderer-accessibility', '--disable-renderer-backgrounding'); self.addCleanup(flagged.close)
        target, _ = flagged.open(self.site.url('/chosen.html'))
        engine = self.attach(target, flagged.address); engine.wait(lambda: 'watching' in engine.states(), 'watching')
        self.assertEqual(engine.scopes()[0]['flags'], ['--force-renderer-accessibility', '--disable-renderer-backgrounding'])

    def test_a_tab_says_what_it_says_in_a_browser_the_runtime_launched(self):
        attached = self.attach(); attached.watching()
        for expected in ('First link', 'Your name'): self.tab(attached, expected)
        launched_browser = Browser(); self.addCleanup(launched_browser.close)
        launched = Engine('--cdp', str(launched_browser.port)); self.addCleanup(launched.close)
        _, session = launched_browser.open(self.site.url('/chosen.html'))
        launched.wait(lambda: any('Chosen heading' in text for text in launched.speech()), 'the load')
        before = len(launched.speech())
        for expected in ('First link', 'Your name'):
            launched_browser.key(session); launched.wait(lambda: any(expected in text for text in launched.speech()[before:]), expected)
        said = lambda texts: [next(text for text in texts if name in text) for name in ('First link', 'Your name')]
        self.assertEqual(said(attached.speech()), said(launched.speech()[before:]))

    def test_a_detach_leaves_the_page_the_tabs_and_the_browser_as_they_were_and_the_page_can_be_attached_again(self):
        self.browser.value(self.session, 'document.getElementById("name").value = "kept"; document.cookie = "kept=1"; localStorage.setItem("kept", "1"); scrollTo(0, 40); 1')
        own, pages, heard = self.browser.value(self.session, STATE), self.browser.pages(), listeners(self.browser, self.session)
        near, far = same_site(self.browser, self.session), other_site(self.browser)
        for round_ in range(2):
            engine = self.attach(); engine.watching()
            self.browser.click_heading(self.session)
            self.tab(engine, 'First link'); self.tab(engine, 'Your name'); self.tab(engine, 'Open a window'); self.tab(engine, 'Shadow button')
            self.assertNotEqual(listeners(self.browser, self.session), heard)
            self.assertNotEqual(same_site(self.browser, self.session), near)
            self.assertNotEqual(other_site(self.browser), far)
            self.browser.value(self.session, 'document.activeElement.blur(); scrollTo(0, 40); 1')
            engine.say(cmd='quit')
            code, took = engine.end()
            self.assertEqual((code, engine.states().count('left-behind'), engine.states().count('page-closed')), (0, 0, 0))
            self.assertLess(took, 2.5)
            self.assertEqual(self.browser.value(self.session, STATE), own, round_)
            self.assertEqual(listeners(self.browser, self.session), heard, round_)
            self.assertEqual((same_site(self.browser, self.session), other_site(self.browser)), (near, far), round_)
            self.assertEqual(self.browser.value(self.session, 'typeof window.__ae'), 'undefined')
            self.assertEqual(self.browser.pages(), pages)
            self.assertTrue(os.path.isdir(self.browser.folder))
            self.assertNotIn({'page': 0, 'closed': True, 'type': 'page'}, engine.messages)
        self.assertIsNone(self.browser.process.poll())
        self.assertScoped()

    def test_input_that_ends_without_a_quit_detaches(self):
        own = self.browser.value(self.session, STATE)
        engine = self.attach(); engine.watching()
        self.assertEqual(engine.end()[0], 0)
        self.assertEqual(self.browser.value(self.session, STATE), own)

    def test_a_quit_during_a_drain_and_during_the_first_read_detaches(self):
        own = self.browser.value(self.session, STATE)
        for drain_first in (True, False):
            before = self.relay.connections      # an engine that has ended can still be heard from: only this one's connections say how far it is
            engine = self.attach()
            if drain_first: engine.watching(); engine.say(cmd='drain', id=1)
            else: engine.wait(lambda: any('Target.attachToTarget' in methods for methods in self.relay.opened_after(before).values()), 'the attach')
            engine.say(cmd='quit')
            self.assertEqual(engine.end()[0], 0)
            self.assertEqual(self.browser.value(self.session, STATE), own, drain_first)
            self.assertNotIn('left-behind', engine.states())

    def test_a_quit_or_the_end_of_input_detaches_while_the_main_loop_is_held(self):
        own = listeners(self.browser, self.session)
        for quit_said in (True, False):
            engine = self.attach(program=('-c', HELD)); engine.watching()
            self.assertNotEqual(listeners(self.browser, self.session), own)
            self.browser.send('Runtime.evaluate', {'expression': 'document.getElementById("open").click()', 'userGesture': True}, self.session)
            engine.wait(lambda: 'window-opened' in engine.states(), 'the window to be told of')
            if quit_said: engine.say(cmd='quit')
            else: engine.process.stdin.close()
            self.browser.wait(lambda: listeners(self.browser, self.session) == own, f'the listeners to be taken out, quit said: {quit_said}', 5)
            engine.close()

    def test_a_listener_that_a_killed_runtime_left_does_not_keep_the_next_one_from_reading(self):
        own = listeners(self.browser, self.session)
        killed = self.attach(); killed.watching()
        killed.process.kill(); killed.process.wait()
        self.assertNotEqual(listeners(self.browser, self.session), own)
        again = self.attach(); again.watching()
        self.browser.click_heading(self.session)
        self.tab(again, 'First link')
        again.say(cmd='quit'); self.assertEqual(again.end()[0], 0)
        self.assertEqual(listeners(self.browser, self.session), own)

    def test_the_observers_are_disconnected(self):
        self.browser.value(self.session, '''window.watching = new Set(); window.MutationObserver = class extends MutationObserver {
            observe(...asked) { window.watching.add(this); super.observe(...asked); } disconnect() { window.watching.delete(this); super.disconnect(); } }; 1''')
        engine = self.attach(); engine.watching()
        self.assertGreater(self.browser.value(self.session, 'watching.size'), 0)
        engine.say(cmd='quit'); self.assertEqual(engine.end()[0], 0)
        self.assertEqual(self.browser.value(self.session, 'watching.size'), 0)

    def test_the_timers_the_listener_has_still_to_run_are_cleared(self):
        # The page's own `setTimeout`, which the listener takes: what it queues is kept, and while `holding` none of it runs, so that some of the listener's is still to run at the detach
        self.browser.value(self.session, '''window.queued = new Set(); const set = window.setTimeout.bind(window), clear = window.clearTimeout.bind(window);
            window.setTimeout = (then, ms) => { const id = set(() => { if (!window.holding) { window.queued.delete(id); then(); } }, ms); window.queued.add(id); return id; };
            window.clearTimeout = id => { window.queued.delete(id); clear(id); }; 1''')
        engine = self.attach(); engine.watching()
        self.browser.value(self.session, 'window.holding = true')
        self.browser.key(self.session)
        self.browser.wait(lambda: self.browser.value(self.session, 'queued.size'), 'a timer of the listener')
        engine.say(cmd='quit'); self.assertEqual(engine.end()[0], 0)
        self.assertEqual(self.browser.value(self.session, 'queued.size'), 0)

    def assertEndsInTimeAndSaysTheListenerIsLeft(self, engine):
        engine.say(cmd='quit')
        code, took = engine.end()
        self.assertEqual((code, engine.states().count('left-behind')), (0, 1))
        self.assertLess(took, 2.5)

    def test_a_browser_that_stops_reading_its_socket_does_not_hold_the_end_and_is_left_as_it_was_once_it_reads(self):
        def page():
            return (self.browser.value(self.session, STATE), listeners(self.browser, self.session), same_site(self.browser, self.session), other_site(self.browser), self.browser.value(self.session, 'typeof window.__ae'))
        own = page()
        engine = self.attach(); engine.watching()
        self.assertNotEqual(page(), own)
        self.relay.stall()
        self.assertEndsInTimeAndSaysTheListenerIsLeft(engine)
        self.relay.resume()      # the browser reads what the runtime sent before it ended
        deadline = time.time() + 10
        while page() != own and time.time() < deadline: time.sleep(0.2)
        self.assertEqual(page(), own)
        self.assertScoped()

    def test_a_page_kept_busy_by_its_own_script_does_not_hold_the_end(self):
        engine = self.attach(); engine.watching()
        self.browser.value(self.session, 'setTimeout(() => { window.busy = true; const end = Date.now() + 8000; while (Date.now() < end); }); 1')
        time.sleep(0.5)      # the page answers nothing from here on, this test's own question of it included
        self.assertEndsInTimeAndSaysTheListenerIsLeft(engine)

    def test_the_listener_of_an_earlier_build_is_stopped_before_this_one_goes_in(self):
        self.browser.value(self.session, 'window.__aeKeys = true; window.__aeStop = () => { window.stoppedEarlier = true; delete window.__aeKeys; delete window.__aeStop; }; 1')
        engine = self.attach(); engine.watching()
        self.browser.click_heading(self.session)
        self.tab(engine, 'First link')
        self.assertTrue(self.browser.value(self.session, 'window.stoppedEarlier'))

    def test_an_open_dialog_stays_open_and_the_listener_is_said_to_be_left(self):
        engine = self.attach(); engine.watching()
        self.browser.send('Page.enable', {}, self.session)
        self.browser.send('Runtime.evaluate', {'expression': 'setTimeout(() => { window.answer = confirm("Really?"); }, 0); 1'}, self.session)
        self.browser.wait(lambda: self.browser.send('Target.getTargets') and any(e.get('method') == 'Page.javascriptDialogOpening' for e in self.browser.events), 'the dialog')
        engine.say(cmd='quit')
        code, took = engine.end()
        self.assertEqual((code, engine.states()[-1]), (0, 'left-behind'))
        self.assertLess(took, 2.5)
        self.assertNotIn('Page.handleJavaScriptDialog', [c['method'] for _, c in self.relay.commands])
        self.browser.send('Page.handleJavaScriptDialog', {'accept': True}, self.session)      # it is still open to be answered
        self.assertTrue(self.browser.value(self.session, 'window.answer'))
        again = self.attach(); again.watching()      # the idle listener is taken out, and the new one is heard
        self.browser.click_heading(self.session)
        self.tab(again, 'First link')

    def test_a_connection_that_is_cut_is_made_again_to_the_same_page_which_is_checked_first(self):
        engine = self.attach(); engine.watching()
        cut = self.relay.cut()
        engine.wait(lambda: engine.states().count('watching') == 2, 'the page to be listened on again')
        self.assertEqual(engine.states(), ['watching', 'reconnected', 'watching'])
        [main_connection] = [methods for methods in self.relay.opened_after(cut).values() if 'Browser.getVersion' in methods]
        self.assertEqual(main_connection[:4], ['Browser.getVersion', 'Target.getTargetInfo', 'SystemInfo.getInfo', 'Target.attachToTarget'])
        self.browser.click_heading(self.session)
        before = len(engine.speech())
        self.browser.key(self.session)
        engine.wait(lambda: any('First link' in text for text in engine.speech()[before:]), 'speech after the reconnect')
        assert_page_checked_first(self, self.relay, cut)
        self.assertScoped()

    def test_a_page_that_closes_is_said_to_have_closed_and_no_other_is_taken(self):
        engine = self.attach(); engine.watching()
        self.browser.send('Target.closeTarget', {'targetId': self.target})
        engine.wait(lambda: 'page-closed' in engine.states(), 'the close')
        self.assertIn({'type': 'page', 'page': 0, 'closed': True}, engine.messages)
        self.relay.cut(); time.sleep(0.5)
        self.assertEqual((engine.states()[-1], self.relay.connections <= 3), ('page-closed', True))
        self.assertScoped()

    def test_a_page_that_is_not_there_is_not_replaced_by_one_that_is(self):
        engine = self.attach(target='0' * 32)
        engine.wait(lambda: 'page-closed' in engine.states(), 'the refusal')
        self.assertEqual([c['method'] for _, c in self.relay.commands], ['Browser.getVersion', 'Target.getTargetInfo'])

    def test_another_browser_on_the_port_is_not_read(self):
        stale = f'ws://127.0.0.1:{self.browser.port}/devtools/browser/00000000-0000-0000-0000-000000000000'
        engine = self.attach(address=stale)
        engine.wait(lambda: 'browser-gone' in engine.states(), 'the refusal', 20)
        self.assertEqual(engine.states(), ['browser-gone'])

    def test_a_browser_that_ends_is_said_to_be_gone(self):
        engine = self.attach(address=self.browser.address); engine.watching()
        self.browser.kill()
        engine.wait(lambda: 'browser-gone' in engine.states(), 'the browser to be found gone', 20)
        engine.say(cmd='quit')
        self.assertEqual((engine.end()[0], engine.states()), (0, ['watching', 'browser-gone']))

    def test_a_browser_that_ends_just_before_the_quit_has_no_listener_left(self):
        engine = self.attach(address=self.browser.address); engine.watching()
        self.browser.kill(); engine.say(cmd='quit')
        self.assertEqual(engine.end()[0], 0)
        self.assertNotIn('left-behind', engine.states())


def rows(folder, database, query):
    """What `query` finds in the `database` of a closed browser's profile."""
    held = sqlite3.connect(pathlib.Path(folder, 'Default', database))
    try: return sorted(held.execute(query).fetchall())
    finally: held.close()


def kept(folder):
    """What a person keeps in a profile, read from its files: none of the times and counts a browser rewrites by itself."""
    return {'cookies': rows(folder, 'Cookies', 'select host_key, name, encrypted_value, path, expires_utc from cookies'),
            'local storage': rows(folder, 'LocalStorage', 'select key, value from map_entries'),
            'history': rows(folder, 'History', 'select url, title, visit_count, typed_count from urls'),
            'search engines': rows(folder, 'Web Data', 'select short_name, keyword, url from keywords'),
            'bookmarks': pathlib.Path(folder, 'Default', 'Bookmarks').read_bytes()}


# Settings a person chooses, none of which the browser signs (it puts a signed one back where another program wrote it) or rewrites by itself
CHOSEN = {('intl', 'selected_languages'): 'cy,en', ('download', 'default_directory'): '/nowhere/kept', ('webkit', 'webprefs', 'default_font_size'): 23, ('profile', 'name'): 'Kept',
          ('bookmark_bar', 'show_on_all_tabs'): True, ('profile', 'content_settings', 'exceptions', 'notifications'): {'http://example.invalid:80,*': {'setting': 2}}}


def preferences(folder):
    return json.loads(pathlib.Path(folder, 'Default', 'Preferences').read_text(encoding='utf-8'))


def chosen(folder):
    """{name: value} of `CHOSEN` as a closed browser's settings have them."""
    settings, found = preferences(folder), {}
    for names in CHOSEN:
        value = settings
        for name in names: value = (value or {}).get(name)
        found[names] = value
    return found


def choose(folder):
    settings = preferences(folder)
    for names, value in CHOSEN.items():
        at = settings
        for name in names[:-1]: at = at.setdefault(name, {})
        at[names[-1]] = value
    pathlib.Path(folder, 'Default', 'Preferences').write_text(json.dumps(settings), encoding='utf-8')


BOOKMARKS = {'roots': {name: {'children': [], 'id': str(number), 'name': name, 'type': 'folder'} for number, name in enumerate(('bookmark_bar', 'other', 'synced'), 1)}, 'version': 1}
BOOKMARKS['roots']['bookmark_bar']['children'] = [{'id': '4', 'name': 'Kept', 'type': 'url', 'url': 'http://example.invalid/'}]


@unittest.skipUnless(HAVE and CHROMIUM, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS and a Chromium")
class TheProfileOfAnAttachedBrowser(unittest.TestCase):
    """The browser rewrites files of its profile by itself, so two copies of one profile are each run as far: one with the runtime attached and detached, one with nothing attached."""
    def setUp(self):
        self.site = Site(); self.addCleanup(self.site.server_close); self.addCleanup(self.site.shutdown)

    def browser(self, folder=None):
        browser = Browser(folder=folder); self.addCleanup(browser.close)
        return browser

    def used(self, profile, attach):
        """The folder of a copy of `profile`, once a browser has run on it, opened the page, pressed Tab and been closed."""
        folder = tempfile.mkdtemp(prefix='a11-1209-'); self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        shutil.copytree(profile, folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns('Singleton*'))
        browser = self.browser(folder)
        target, session = browser.open(self.site.url('/chosen.html'))
        if attach:
            engine = Engine('--address', browser.address, '--target', target); self.addCleanup(engine.close); engine.watching()
        browser.click_heading(session); browser.key(session)
        if attach:
            engine.wait(lambda: any('First link' in text for text in engine.speech()), 'the Tab to be heard')
            engine.say(cmd='quit'); self.assertEqual(engine.end()[0], 0)
        browser.quit()
        return folder

    def test_what_a_person_keeps_in_it_is_as_in_a_copy_that_nothing_was_attached_to(self):
        first = self.browser()
        _, session = first.open(self.site.url('/chosen.html'))
        first.value(session, 'document.cookie = "kept=1; max-age=999"; localStorage.setItem("kept", "1"); 1')
        first.quit()
        pathlib.Path(first.folder, 'Default', 'Bookmarks').write_text(json.dumps(BOOKMARKS), encoding='utf-8')
        choose(first.folder)
        alone, attached = self.used(first.folder, attach=False), self.used(first.folder, attach=True)
        self.assertTrue(all(kept(alone).values()), kept(alone))      # there is something to lose
        self.assertEqual(kept(attached), kept(alone))
        self.assertEqual(chosen(alone), CHOSEN)
        self.assertEqual(chosen(attached), CHOSEN)


if __name__ == '__main__': unittest.main()
