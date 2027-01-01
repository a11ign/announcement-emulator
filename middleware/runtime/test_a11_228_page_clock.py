"""A walk that holds the page's clock gives the runtime its time, and is answered once there is nothing left to do at that time (page_clock.py, cdp.py `waits_for_page_time`)."""
import contextlib, json, os, queue, socket, subprocess, sys, tempfile, threading, time, types, unittest, urllib.request

import incremental, page_clock
import main as runtime_main
from unittest import mock

import cdp as cdp_module
from cdp import Cdp
from predictor.asked import Asked, AskedLists


class TheClock(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.asked = []; self.heard = threading.Semaphore(0)
        path = os.path.join(folder.name, 'clock.sock')
        self.clock = page_clock.PageClock(path, lambda answer: (self.asked.append(answer), self.heard.release()))
        self.addCleanup(self.clock.server.close)
        self.walk = socket.socket(socket.AF_UNIX); self.walk.connect(path); self.walk.settimeout(5); self.addCleanup(self.walk.close)

    def says(self, now):
        self.walk.sendall(json.dumps({'now': now}).encode() + b'\n')
        self.assertTrue(self.heard.acquire(timeout=5))

    def test_the_time_is_the_walks_until_it_gives_it_back(self):
        self.assertAlmostEqual(self.clock.time(), time.time(), delta=1)
        self.says(1_798_700_000_050)
        self.assertEqual(self.clock.time(), 1_798_700_000.05)
        self.says(None)
        self.assertAlmostEqual(self.clock.time(), time.time(), delta=1)

    def test_the_walk_is_answered_when_the_runtime_says_so_and_not_before(self):
        self.says(1000)
        self.walk.settimeout(0.2)
        with self.assertRaises(socket.timeout): self.walk.recv(10)
        self.asked[0]()
        self.assertEqual(self.walk.recv(10), b'{}\n')


class ASocketThatWasLeft(unittest.TestCase):
    def test_is_taken_again(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); path = os.path.join(folder.name, 'clock.sock')
        with socket.socket(socket.AF_UNIX) as left: left.bind(path)
        page_clock.PageClock(path, lambda answer: None).server.close()


class TheComputersOwnWaits(unittest.TestCase):
    """What the runtime waits for of the computer's work goes by the real clock: with the page's time standing (`time.time` then gives it, main.py) none of these would end."""
    def setUp(self): patched = mock.patch.object(time, 'time', lambda: 5.0); patched.start(); self.addCleanup(patched.stop)

    def ends(self, work):
        thread = threading.Thread(target=work, daemon=True); thread.start(); thread.join(5)
        return not thread.is_alive()

    def test_the_wait_for_a_heavy_page_to_load(self):
        loading = ({'elements': incremental.HEAVY}, {'page': {'readyState': 'loading'}})
        reader = types.SimpleNamespace(look=lambda *given: loading, page=None)
        began = time.monotonic()
        with mock.patch.object(incremental, 'LOAD_WAIT', 0.2):
            self.assertTrue(self.ends(lambda: incremental.Reader.after_load(reader, None, *loading, None)))
        self.assertGreaterEqual(time.monotonic() - began, 0.19)      # it was waited for, and no longer than the limit

    def test_a_first_read_is_dated_for_the_wait_for_it(self):
        reader = types.SimpleNamespace(urgent_since=None)
        reader.read_whole = lambda *given: reader.urgent_since
        self.assertAlmostEqual(incremental.Reader.full(reader, None, 'first'), page_clock.real_time(), delta=5)

    def test_the_wait_for_a_first_read(self):
        cdp = Cdp.__new__(Cdp); cdp.reading = {'page': types.SimpleNamespace(urgent_since=page_clock.real_time())}
        self.assertTrue(self.ends(lambda: cdp.wait_for_first_reads(limit=0.2)))

    def test_a_drain(self):
        self.assertTrue(self.ends(lambda: runtime_main.drain_inbox(queue.Queue(), None, lambda: False, quiet=0.2)))


class AQuestionPutToTheBrowser(unittest.TestCase):
    def test_keeps_its_name_while_it_is_open(self):
        cdp = Cdp.__new__(Cdp); cdp.lock = threading.Lock(); cdp.next_id = 0; cdp.replies = {}; cdp.ws = types.SimpleNamespace(send=lambda message: None)
        number, _ = cdp._post('Accessibility.queryAXTree', {}, None)
        self.assertEqual(cdp.replies[number]['method'], 'Accessibility.queryAXTree')


class WhatPageTimeAlone(unittest.TestCase):
    """The answers. An event held for a question that needs page time is no reason to keep the walk waiting: it would wait for ever."""
    def cdp(self, asked, outbox=({'event': {'e': 'focusin'}, 'ready': False},), serving=(), wanted=None):
        cdp = Cdp.__new__(Cdp)
        cdp.lock = threading.Lock(); cdp.out = threading.RLock(); cdp.wake = threading.Condition()
        cdp.replies = {n: {'method': method} for n, method in enumerate(asked)}; cdp.outbox = list(outbox); cdp.serving = set(serving); cdp.wanted = dict(wanted or {}); cdp.held = {}; cdp.begun = {}
        return cdp

    def test_a_tree_question_that_waits_for_a_clean_tree(self):
        self.assertTrue(self.cdp(['Accessibility.queryAXTree']).waits_for_page_time())

    def test_anything_else_under_way_is_waited_for(self):
        query = 'Accessibility.queryAXTree'
        self.assertFalse(self.cdp([query, 'DOM.describeNode']).waits_for_page_time())
        self.assertFalse(self.cdp([query], serving=['page']).waits_for_page_time())
        self.assertFalse(self.cdp([query], wanted={'page': 'focusin'}).waits_for_page_time())
        self.assertFalse(self.cdp([]).waits_for_page_time())
        self.assertFalse(self.cdp([query], outbox=()).waits_for_page_time())

    def test_a_page_is_read_only_while_its_time_stands(self):
        cdp = self.cdp([], outbox=(), wanted={'page': 'focusin'})
        cdp.stand(False)
        self.assertFalse(cdp.busy())
        cdp.stand(True)
        self.assertTrue(cdp.busy())


class ChangesAlone(WhatPageTimeAlone):
    """What only changes is read once in a while of the page's time, however long the browser takes to answer; a key, a focus move and a scroll are read at once."""
    def due(self, why, passed_ms, is_held=True):
        cdp = self.cdp([], outbox=(), wanted={'page': why}); cdp.begun = {'page': 1000.0}
        cdp.stand(True, is_held=is_held)
        with mock.patch.object(cdp_module.time, 'time', lambda: 1000 + passed_ms / 1000): return cdp.busy()

    def test_are_read_at_most_four_times_a_second(self):
        self.assertEqual([self.due({'mutation'}, passed) for passed in (0, 200, 249, 250, 300)], [False, False, False, True, True])

    def test_with_anything_else_are_read_at_once(self):
        for other in ('keydown', 'focusin', 'scroll', 'asked-lists'): self.assertTrue(self.due({'mutation', other}, 50), other)

    def test_are_read_at_once_by_the_real_clock(self):
        for passed in (0, -50): self.assertTrue(self.due({'mutation'}, passed, is_held=False), passed)      # also one that has stepped back

    def test_of_a_page_not_read_yet_are_read(self):
        cdp = self.cdp([], outbox=(), wanted={'page': {'mutation'}})
        cdp.stand(True)
        self.assertTrue(cdp.busy())


class AReadThatIsBegun(WhatPageTimeAlone):
    def test_is_noted_so_that_the_next_for_changes_alone_waits(self):
        cdp = self.cdp([], outbox=(), wanted={'page': {'mutation'}})
        cdp.stopped = False; cdp.tree_threads = {}; cdp.target_of = {}; cdp._serve = lambda session, why: 0
        cdp.stand(True)
        cdp._page_trees('page')
        cdp.wanted['page'] = {'mutation'}
        self.assertFalse(cdp.busy())


class WhenTheWalkMayGoOn(unittest.TestCase):
    def may(self, is_busy=False, at_work=False, needs_page_time=False, waiting=()):
        inbox = queue.Queue()
        for each in waiting: inbox.put(each)
        return page_clock.may_go_on(types.SimpleNamespace(walk_is_at_work=lambda: at_work), types.SimpleNamespace(waits_for_page_time=lambda: needs_page_time), inbox, is_busy)

    def test_once_there_is_nothing_left_to_do(self):
        self.assertTrue(self.may())
        self.assertFalse(self.may(is_busy=True))

    def test_while_all_that_is_left_needs_page_time_and_nothing_has_come_that_is_not_taken(self):
        self.assertTrue(self.may(is_busy=True, needs_page_time=True))
        self.assertFalse(self.may(is_busy=True, needs_page_time=True, waiting=['an event']))

    def test_not_while_a_walk_of_the_lists_waits_for_the_next_word(self):
        self.assertFalse(self.may(at_work=True))
        self.assertFalse(self.may(at_work=True, is_busy=True, needs_page_time=True))


class AWalkOfTheLists(unittest.TestCase):
    def setUp(self):
        page = types.SimpleNamespace(uid='page', url='http://h/', root_uid='root', asked=None)
        self.walk = Asked(page, 1, 0, 0); self.page = page
        self.lists = AskedLists(); self.lists.pages = {'page': page}

    def test_it_is_at_work_from_when_it_begins_but_for_the_questions_it_puts_to_the_page(self):
        self.assertFalse(self.lists.walk_is_at_work())
        self.page.asked = self.walk      # the call, that waits for the load to go quiet: for page time
        self.assertFalse(self.lists.walk_is_at_work())
        self.walk.requests = ['links']
        self.assertTrue(self.lists.walk_is_at_work())
        self.walk.question = {'scroll': 1}
        self.assertFalse(self.lists.walk_is_at_work())
        self.walk.question = None; self.walk.stopped = 'the run ended'
        self.assertFalse(self.lists.walk_is_at_work())


# `main.main` as it is, with a predictor that says what the runtime was at when asked, so that nothing of NVDA is booted
STAND_IN = r'''
import os, sys, time, types
sys.path.insert(0, sys.argv[1]); busy_flag = sys.argv.pop(2); sys.argv.pop(1)
class Predictor:
    def __init__(self, emit, **given): self.emit, self.sweeping, self.stats = emit, {}, {}
    def told(self, kind): self.emit({'kind': kind, 'time': time.time(), 'standing': self.ask_page.__self__.standing, 'changes': self.ask_page.__self__.changes_every})
    def walk_is_at_work(self):
        self.told('asked'); return os.path.exists(busy_flag)
    def on_page_event(self, body, at): self.told('event')
    def __getattr__(self, name): return lambda *given, **named: None
sys.modules['predictor.predictor'] = types.SimpleNamespace(Predictor=Predictor)
import main
main.finished = lambda *given: {}
main.main()
'''


class TheRuntimeOfAWalkThatHoldsTheClock(unittest.TestCase):
    asked = '1'      # `AE_PAGE_CLOCK`

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.busy = os.path.join(folder.name, 'busy')
        with socket.socket() as free: free.bind(('127.0.0.1', 0)); self.port = free.getsockname()[1]
        mark = f'a11-228-main-{os.getpid()}'; path = page_clock.path_of(mark)
        command = [sys.executable, '-B', '-c', STAND_IN, os.path.dirname(os.path.abspath(__file__)), self.busy, '--no-sweeps', '--port', str(self.port), '--browser-mark', mark, '--profiles', folder.name]
        self.runtime = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={**os.environ, 'AE_PAGE_CLOCK': self.asked})
        self.addCleanup(self.stop, path)
        self.said = queue.Queue(); threading.Thread(target=lambda: [self.said.put(json.loads(line)) for line in self.runtime.stdout], daemon=True).start()
        self.assertEqual(self.said.get(timeout=20)['type'], 'ready')
        if self.asked != '1': return
        self.walk = socket.socket(socket.AF_UNIX); self.walk.connect(path); self.addCleanup(self.walk.close)

    def stop(self, path):
        self.runtime.kill(); self.runtime.wait(); self.runtime.stdin.close(); self.runtime.stdout.close()
        with contextlib.suppress(FileNotFoundError): os.unlink(path)

    def says(self, now): self.walk.sendall(json.dumps({'now': now}).encode() + b'\n')

    def answered(self, within=5):
        self.walk.settimeout(within)
        try: return self.walk.recv(10) == b'{}\n'
        except socket.timeout: return False

    def told(self, kind):
        while True:
            said = self.said.get(timeout=5)
            if said.get('rec', {}).get('kind', said['type']) == kind: return said.get('rec', said)

    def event(self):
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{self.port}/page', data=b'{}'), timeout=5).close()
        return self.told('event')

    def test_the_walk_is_answered_once_the_runtime_has_nothing_to_do_and_no_page_is_read_from_then_on(self):
        open(self.busy, 'w').close()
        self.says(5000)
        self.assertFalse(self.answered(0.5))
        asked = self.told('asked')
        self.assertEqual((asked['time'], asked['standing'], asked['changes']), (5, True, cdp_module.CHANGES_EVERY_MS))
        os.unlink(self.busy)
        self.assertTrue(self.answered())
        self.assertFalse(self.event()['standing'])

    def test_pages_are_read_as_ever_once_the_real_time_is_given_back(self):
        self.says(None)
        self.assertTrue(self.answered())
        event = self.event()
        self.assertEqual((event['standing'], event['changes']), (True, 0))
        self.assertAlmostEqual(event['time'], time.time(), delta=5)

    def test_a_drain_ends_while_the_time_stands_and_answers_the_walk_at_once(self):
        self.says(5000); self.assertTrue(self.answered())
        open(self.busy, 'w').close()
        self.runtime.stdin.write('{"cmd":"drain","id":1}\n'); self.runtime.stdin.flush()
        time.sleep(0.1)
        self.says(6000)
        self.assertTrue(self.answered())
        self.assertEqual(self.told('drained')['id'], 1)


class ARuntimeNotAskedToHoldTheClock(TheRuntimeOfAWalkThatHoldsTheClock):
    asked = '0'

    def test_listens_for_no_walk(self):
        self.assertFalse(os.path.exists(page_clock.path_of(f'a11-228-main-{os.getpid()}')))

    test_the_walk_is_answered_once_the_runtime_has_nothing_to_do_and_no_page_is_read_from_then_on = None
    test_pages_are_read_as_ever_once_the_real_time_is_given_back = None
    test_a_drain_ends_while_the_time_stands_and_answers_the_walk_at_once = None


if __name__ == '__main__': unittest.main()
