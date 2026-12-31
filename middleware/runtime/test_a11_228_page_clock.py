"""A walk that holds the page's clock gives the runtime its time, and is answered once there is nothing left to do at that time (page_clock.py, cdp.py `waits_for_page_time`)."""
import json, os, socket, tempfile, threading, time, unittest

import page_clock
from cdp import Cdp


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


class WhatPageTimeAlone(unittest.TestCase):
    """The answers. An event held for a question that needs page time is no reason to keep the walk waiting: it would wait for ever."""
    def cdp(self, asked, outbox=({'event': {'e': 'focusin'}, 'ready': False},), serving=(), wanted=None):
        cdp = Cdp.__new__(Cdp)
        cdp.lock = threading.Lock(); cdp.out = threading.RLock(); cdp.wake = threading.Condition()
        cdp.replies = {n: {'method': method} for n, method in enumerate(asked)}; cdp.outbox = list(outbox); cdp.serving = set(serving); cdp.wanted = dict(wanted or {}); cdp.held = {}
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


if __name__ == '__main__': unittest.main()
