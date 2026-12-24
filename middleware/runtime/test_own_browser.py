"""A11-945: the runtime reads its own worker's browser and no other (own_browser.py). Against fake browsers: each answers on a port of its own, at one WebSocket path, with the command line it was "launched" with,
and keeps what it was asked. No Chromium and no NVDA."""
import argparse, base64, contextlib, hashlib, io, json, os, pathlib, queue, socket, tempfile, threading, time, unittest, uuid
from unittest import mock

import main
import own_browser
from test_fast_close import frame
from wsclient import GUID, WebSocket


class Browser:
    def __init__(self, mark, port=0):
        self.mark, self.path = mark, f'/devtools/browser/{uuid.uuid4()}'; self.asked = []; self.connections = 0; self.answering = threading.Event(); self.answering.set()
        self.listener = socket.create_server(('127.0.0.1', port)); self.port = self.listener.getsockname()[1]; self.open = []
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try: sock = self.listener.accept()[0]
            except OSError: return
            self.open.append(sock); threading.Thread(target=self._serve, args=(sock,), daemon=True).start()

    def _serve(self, sock):
        try:
            head = b''
            while b'\r\n\r\n' not in head: head += sock.recv(4096) or b'\r\n\r\n'
            lines = head.decode().split('\r\n')
            headers = dict(line.split(': ', 1) for line in lines[1:] if ': ' in line)
            self.connections += 1
            if lines[0].split()[1] != self.path: return sock.sendall(b'HTTP/1.1 404 Not Found\r\n\r\n')
            accept = base64.b64encode(hashlib.sha1((headers['Sec-WebSocket-Key'] + GUID).encode()).digest()).decode()
            sock.sendall(f'HTTP/1.1 101 Switching Protocols\r\nSec-WebSocket-Accept: {accept}\r\n\r\n'.encode())
            ws = WebSocket.__new__(WebSocket); ws.sock, ws._buffer = sock, b''
            while True:
                message = json.loads(ws.recv()); self.asked.append(message['method']); self.answering.wait()
                results = {'SystemInfo.getInfo': {'commandLine': f'chrome --headless --foresay-browser={self.mark} --no-first-run'}, 'Browser.getVersion': {'product': 'Chrome/1.2.3.4'}}
                sock.sendall(frame(json.dumps({'id': message['id'], 'result': results.get(message['method'], {})})))
        except (ConnectionError, OSError): pass

    def close(self):
        self.listener.close()
        for sock in self.open:
            with contextlib.suppress(OSError): sock.close()


class WithProfiles(unittest.TestCase):
    def setUp(self):
        made = tempfile.TemporaryDirectory(); self.addCleanup(made.cleanup); self.profiles = made.name
        self.finder = own_browser.OwnBrowser('mine', self.profiles); self.made = 0

    def browser(self, mark, port=0):
        browser = Browser(mark, port); self.addCleanup(browser.close); return browser

    def profile(self, port, path, name='playwright_chromiumdev_profile-', text=None):
        self.made += 1
        folder = pathlib.Path(self.profiles, f'{name}{self.made:06}'); folder.mkdir()
        (folder / own_browser.PORT_FILE).write_text(f'{port}\n{path}' if text is None else text)
        os.utime(folder, (self.made, self.made))      # the later made, the newer
        return folder

    def find(self, within=5.0):
        """What `connect` gives when it is stopped after `within` seconds, and what it said meanwhile."""
        until = time.monotonic() + within
        with contextlib.redirect_stderr(io.StringIO()) as said:
            ws, product, address = self.finder.connect(lambda: time.monotonic() > until)
        if ws: self.addCleanup(ws.close)
        return ws, product, address, said.getvalue()


class TheRuntimeReadsItsOwnBrowser(WithProfiles):
    def test_of_two_browsers_the_one_with_its_mark_is_taken_and_the_other_is_asked_one_question(self):
        mine, theirs = self.browser('mine'), self.browser('theirs')
        self.profile(mine.port, mine.path); self.profile(theirs.port, theirs.path)      # theirs is the newer, so it is asked first
        ws, product, address, said = self.find()
        self.assertEqual((product, address), ('Chrome/1.2.3.4', f'ws://127.0.0.1:{mine.port}{mine.path}'))
        self.assertEqual(theirs.asked, ['SystemInfo.getInfo'])
        self.assertIn(f'the browser at 127.0.0.1:{theirs.port} is not this worker\'s and is not read', said)
        ws.send(json.dumps({'id': 9, 'method': 'Target.setDiscoverTargets'}))      # the socket that proved itself is the one that goes on
        self.assertEqual(json.loads(ws.recv())['id'], 9); self.assertEqual(mine.connections, 1)

    def test_a_mark_that_is_only_the_start_of_another_is_not_it(self):
        other = self.browser('mine-and-more'); self.profile(other.port, other.path)
        self.assertIsNone(self.find(0.3)[0])

    def test_a_refused_address_is_asked_once(self):
        theirs = self.browser('theirs'); self.profile(theirs.port, theirs.path)
        ws, *_, said = self.find(0.5)
        self.assertIsNone(ws); self.assertEqual(theirs.connections, 1); self.assertEqual(said.count('not this worker'), 1)

    def test_a_stale_file_whose_port_another_browser_now_holds_gets_no_command(self):
        theirs = self.browser('theirs'); self.profile(theirs.port, '/devtools/browser/gone')
        ws, *_ = self.find(0.3)
        self.assertIsNone(ws); self.assertEqual((theirs.connections, theirs.asked), (1, []))

    def test_a_file_that_is_still_being_written_is_read_again(self):
        mine = self.browser('mine'); folder = self.profile(mine.port, mine.path, text=f'{mine.port}\n')
        threading.Timer(0.2, (folder / own_browser.PORT_FILE).write_text, (f'{mine.port}\n{mine.path}',)).start()
        self.assertIsNotNone(self.find()[0])

    def test_a_browser_that_does_not_answer_is_asked_again_and_then_taken(self):
        mine = self.browser('mine'); self.profile(mine.port, mine.path); mine.answering.clear()
        threading.Timer(0.4, mine.answering.set).start()
        with mock.patch.object(own_browser, 'ANSWER_LIMIT', 0.1), mock.patch.object(own_browser, 'ASK_AGAIN', 0.1):
            ws, *_, said = self.find()
        self.assertIsNotNone(ws); self.assertGreater(mine.connections, 1); self.assertEqual(said, '')

    def test_a_port_nothing_listens_on_is_asked_again(self):
        with socket.create_server(('127.0.0.1', 0)) as free: port = free.getsockname()[1]
        self.profile(port, '/devtools/browser/later')
        def start():
            mine = self.browser('mine', port); mine.path = '/devtools/browser/later'
        threading.Timer(0.3, start).start()
        with mock.patch.object(own_browser, 'ASK_AGAIN', 0.1): self.assertIsNotNone(self.find()[0])

    def test_a_browser_launched_again_with_the_same_mark_is_found_in_its_new_folder(self):
        first = self.browser('mine'); folder = self.profile(first.port, first.path)
        self.assertIsNotNone(self.find()[0])
        first.close(); (folder / own_browser.PORT_FILE).unlink()
        again = self.browser('mine'); self.profile(again.port, again.path)
        self.assertEqual(self.find()[2], f'ws://127.0.0.1:{again.port}{again.path}')

    def test_a_folder_that_is_not_one_of_playwrights_is_not_looked_in(self):
        mine = self.browser('mine'); self.profile(mine.port, mine.path, name='a-suites-own-folder-')
        self.assertIsNone(self.find(0.3)[0]); self.assertEqual(mine.connections, 0)

    def test_a_slow_listing_of_the_temporary_folder_is_made_less_often(self):
        waited = []; began = []
        def listing(profiles):      # takes 50 ms, on a clock of its own
            began.append(True); return []
        clock = iter([0.0, 0.05, 1.0, 1.05])
        with mock.patch.object(own_browser, 'port_files', listing), mock.patch.object(own_browser.time, 'monotonic', lambda: next(clock)), mock.patch.object(own_browser.time, 'sleep', waited.append):
            self.finder.connect(lambda: bool(waited))
        self.assertEqual(waited, [0.05 * own_browser.LOOK_SHARE])

    def test_a_browser_that_is_slow_to_be_refused_does_not_make_the_next_look_late(self):
        theirs = self.browser('theirs'); self.profile(theirs.port, theirs.path); theirs.answering.clear()
        threading.Timer(0.3, theirs.answering.set).start()
        waited = []
        def sleep(seconds): waited.append(seconds)
        with mock.patch.object(own_browser.time, 'sleep', sleep), contextlib.redirect_stderr(io.StringIO()): self.finder.connect(lambda: bool(waited))
        self.assertLess(waited[0], 0.1)


class TheMiddlewaresRuntime(unittest.TestCase):
    def test_given_a_mark_and_no_port_it_looks_for_its_own_browser_and_listens_for_nothing(self):
        args = argparse.Namespace(browser_mark='mine', profiles='/p', cdp=0)
        finder = main.browser_finder(args)
        self.assertEqual((type(finder), finder.mark, finder.profiles), (own_browser.OwnBrowser, 'mine', '/p'))
        self.assertIsNone(main.start_collector(None, queue.Queue()))


if __name__ == '__main__': unittest.main()
