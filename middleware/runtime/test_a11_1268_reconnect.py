"""A11-1268: after a connection is cut, nothing is sent to the page on a new one before the page has been looked at on it: neither what was under way for the connection that ended, nor what a reader process asks.

The two tests in a real browser make each happen every time: a program holds the runtime, or its reader process, at a named place until the cut has been made. They need what test_a11_1209_scoped.py needs and skip without it;
what needs none of it runs everywhere."""
import json, pathlib, queue, sys, tempfile, threading, types, unittest
from unittest import mock

import page_reader
import test_a11_1209_scoped as scoped_tests      # the module and not its classes, or their tests would run twice
from devtools import BROWSER_GONE, PAGE_CLOSED, Devtools
from tab_hold import TabHolds
from test_cdp import FakeSocket

HERE = pathlib.Path(__file__).resolve().parent


# ------------------------------------------------------------------------------------------------ without a browser

class ASessionOfAnEndedConnection(unittest.TestCase):
    def setUp(self):
        self.it = Devtools(); self.it.lock = threading.Lock(); self.it.next_id = 0; self.it.replies = {}
        self.ended = self.it.ws = FakeSocket()
        self.it._send('Target.setDiscoverTargets')
        self.it._send('Runtime.enable', {}, 'old')
        self.it._post('Page.enable', {}, 'posted', None)
        self.new = self.it.ws = FakeSocket()

    def test_a_command_with_it_is_not_sent_and_nothing_waits_for_its_answer(self):
        waiting = dict(self.it.replies)
        for session in ('old', 'posted'):
            for send in (lambda: self.it._send('Runtime.evaluate', {}, session), lambda: self.it._post('Runtime.evaluate', {}, session),
                         lambda: self.it.call_many([('Runtime.evaluate', {})], session)):
                with self.assertRaisesRegex(ConnectionError, BROWSER_GONE): send()
        self.assertEqual((self.new.sent, self.it.replies, self.it.next_id), ([], waiting, 3))

    def test_a_command_with_no_session_or_with_one_of_this_connection_is_sent_on_it(self):
        self.it._send('Target.setDiscoverTargets'); self.it._post('Target.getTargetInfo', {}, None)
        self.it._send('Runtime.enable', {}, 'new'); self.it._post('Page.enable', {}, 'new')
        self.assertEqual([(m['method'], m.get('sessionId')) for m in self.new.sent],
                         [('Target.setDiscoverTargets', None), ('Target.getTargetInfo', None), ('Runtime.enable', 'new'), ('Page.enable', 'new')])
        self.assertEqual(len(self.ended.sent), 3)


class AHeldTabOfAnEndedConnection(unittest.TestCase):
    def test_an_element_that_comes_after_the_reconnect_is_said_not_to_have_been_focused(self):
        class Holding(TabHolds, Devtools): pass
        it = Holding(); it.lock = threading.Lock(); it.next_id = 0; it.replies = {}; it.ws = FakeSocket()
        said = []; it.on_hold_failed = said.append
        it._send('Debugger.enable', {}, 'old'); it.ws = FakeSocket()
        it._hand_over(types.SimpleNamespace(session='old', frame_number=0, answer=5, followed=None))
        self.assertEqual((len(said), it.ws.sent), (1, []))
        self.assertIn(BROWSER_GONE, said[0])


class AnsweringSocket:
    """Keeps what is sent, and answers `Target.getTargetInfo` with `info` (never, where it is None) and an attach with a session."""
    def __init__(self, info): self.info, self.sent, self.answers = info, [], queue.Queue()

    def send(self, text):
        message = json.loads(text); self.sent.append(message['method'])
        result = {'targetInfo': self.info} if message['method'] == 'Target.getTargetInfo' else {'sessionId': 'S'}
        if self.info: self.answers.put(json.dumps({'id': message['id'], 'result': result}))

    def recv(self):
        text = self.answers.get()
        if text is None: raise ConnectionError()
        return text


class AReaderProcessLooksAtItsPageBeforeItAttaches(unittest.TestCase):
    def connection(self, info):
        ws = AnsweringSocket(info); self.addCleanup(ws.answers.put, None)
        return page_reader.PageConnection(ws, lambda message: None, queue.Queue()), ws

    def test_nothing_else_is_sent_until_the_browser_has_answered(self):
        page, ws = self.connection(None)
        with mock.patch.object(page_reader, 'ATTACH_LIMIT', 0.05), self.assertRaises(TimeoutError): page.attach('T')
        self.assertEqual(ws.sent, ['Target.getTargetInfo'])

    def test_another_target_or_another_type_is_a_page_that_has_closed_and_is_not_attached_to(self):
        for info in ({'targetId': 'U', 'type': 'page'}, {'targetId': 'T', 'type': 'iframe'}):
            page, ws = self.connection(info)
            with self.assertRaisesRegex(RuntimeError, PAGE_CLOSED): page.attach('T')
            self.assertEqual((ws.sent, page.session), (['Target.getTargetInfo'], None), info)

    def test_the_page_it_was_given_is_attached_to(self):
        page, ws = self.connection({'targetId': 'T', 'type': 'page'})
        page.attach('T')
        self.assertEqual((ws.sent, page.session), (['Target.getTargetInfo', 'Target.attachToTarget'], 'S'))


# ------------------------------------------------------------------------------------------------ in a real browser

# `main.py` with the first connection's tree read held until the browser has been reached again, and the reconnect held between there and the look at the page until that read is over
READ_UNDER_WAY = f'''import sys, threading
sys.path.insert(0, {str(HERE)!r})
import main, page_reader, scoped
read, restart = scoped.ScopedCdp._read, page_reader.PageReaders.restart
held, reconnected, over = [], threading.Event(), threading.Event()
def late(self, *args):
    if held: return read(self, *args)
    held.append(True); print('held', file=sys.stderr, flush=True)
    reconnected.wait()
    try: return read(self, *args)
    finally: over.set()
def after_the_read(self):
    reconnected.set(); over.wait(3)      # a read that is sent waits for answers this thread has yet to hand over
    restart(self)
scoped.ScopedCdp._read, page_reader.PageReaders.restart = late, after_the_read
main.main()'''


def connecting_late(cut_made):
    """`main.py` whose reader processes, once given their page, connect only when the file `cut_made` is there."""
    reader = f'''import os, sys, time
sys.path.insert(0, {str(HERE)!r})
import page_reader
connect = page_reader.WebSocket
def held(address):
    print('connecting', file=sys.stderr, flush=True)
    while not os.path.exists({str(cut_made)!r}): time.sleep(0.01)
    return connect(address)
page_reader.WebSocket = held
page_reader.main()'''
    return f'''import sys
sys.path.insert(0, {str(HERE)!r})
import main, page_reader
page_reader.ATTACH_LIMIT = 30      # the hold is the test's: the runtime must not give the process up for it
page_reader.command = lambda verify: [sys.executable, '-I', '-c', {reader!r}]
main.main()'''


@unittest.skipUnless(scoped_tests.HAVE and scoped_tests.CHROMIUM, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS and a Chromium")
class CutWhileThePageIsRead(unittest.TestCase):
    setUp, attach, tab = (scoped_tests.AttachedToOnePage.setUp, scoped_tests.AttachedToOnePage.attach, scoped_tests.AttachedToOnePage.tab)

    def held_at(self, program, said):
        """An engine running `program` that is listening and has come to the place `said` names."""
        engine = self.attach(program=('-c', program)); engine.watching()
        engine.wait(lambda: any(line.strip() == said for line in list(engine.errors)), f'the runtime to say {said!r}')
        return engine

    def listened_on_again(self, engine):
        engine.wait(lambda: engine.states().count('watching') == 2, 'the page to be listened on again')

    def test_a_tree_read_under_way_sends_nothing_on_the_new_connection_before_the_page_is_looked_at(self):
        engine = self.held_at(READ_UNDER_WAY, 'held')
        cut = self.relay.cut()
        self.listened_on_again(engine)
        scoped_tests.assert_page_checked_first(self, self.relay, cut)

    def test_a_reader_process_that_connects_after_the_cut_looks_at_the_page_first(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        cut_made = pathlib.Path(folder.name, 'cut')
        engine = self.held_at(connecting_late(cut_made), 'connecting')
        cut = self.relay.cut(); cut_made.touch()
        self.listened_on_again(engine)
        self.browser.click_heading(self.session)
        self.tab(engine, 'First link')
        # the process of the connection that ended, and the new connection's: both have asked for the page
        engine.wait(lambda: sum('Target.attachToTarget' in methods and 'Browser.getVersion' not in methods for methods in self.relay.opened_after(cut).values()) >= 2, 'both reader processes to attach')
        scoped_tests.assert_page_checked_first(self, self.relay, cut)


if __name__ == '__main__': unittest.main()
