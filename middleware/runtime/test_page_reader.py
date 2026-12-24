"""A11-613: each page's tree is read and converted in a reader process of its own (page_reader.py). Its protocol, against a fake browser (test_fast_close.py); and the runtime's side of it, with that browser or with
stand-ins for the process. Nothing here needs NVDA or a browser."""
import json, os, sys, tempfile, threading, time, unittest
from unittest import mock

import cdp
import devtools
import incremental
import page_reader
from devtools import BROWSER_GONE, PAGE_CLOSED
from test_cdp import FakeSocket, reader
from test_fast_close import RunningBrowser, page_of
from test_incremental import Browser

# A stand-in for a reader process; `argv[1]` is what it does. What it answers carries the request it answers, as `tree.asked`, and a tree of two nodes.
STAND_IN = r"""
import json, sys, time
how = sys.argv[1]
def say(message): print(json.dumps(message), flush=True)
if how == 'ends': sys.exit()
if how == 'silent': time.sleep(60)
for line in sys.stdin:
    asked = json.loads(line)
    if 'page' in asked: say({'attached': True}); continue
    if how == 'gone': say({'gone': 'the page was closed'}); sys.exit()
    if how == 'slow': time.sleep(2.5)
    if how == 'urgent':
        say({'urgent': asked['read'], 'since': time.time()}); time.sleep(0.5)
        say({'urgent': asked['read'], 'since': None}); time.sleep(1.0)
    mismatches = [[3, 'link', [['name', 'a', 'b']]]] if how == 'differs' else []
    say({'read': asked['read'], 'nodes': [[0, {}], [1, {}]]})
    say({'read': asked['read'], 'count': 2, 'tree': {'asked': asked}, 'cost': {'how': 'full', 'totalMs': 1.0}, 'mismatches': mismatches, 'axFound': []})
"""


def stand_in(how='answers'): return [sys.executable, '-c', STAND_IN, how]


def until(condition, limit=5.0):
    deadline = time.time() + limit
    while not condition() and time.time() < deadline: time.sleep(0.01)
    return condition()


def ended(pid):
    """Whether no process of this number is left, within a few seconds: not even one that waits to be waited for."""
    def gone():
        try: os.kill(pid, 0)
        except ProcessLookupError: return True
        return False
    return until(gone)


def as_sent(tree): return json.loads(json.dumps(tree))


class WithReaders(unittest.TestCase):
    def readers(self, argv, **kw):
        made = page_reader.PageReaders(argv, **kw); self.addCleanup(made.close)
        return made


class AReaderProcess(WithReaders):
    def setUp(self):
        self.browser = RunningBrowser(); self.addCleanup(self.browser.close)
        self.made = self.readers(page_reader.command(False)); self.wants = []
        self.made.browser = f'ws://127.0.0.1:{self.browser.port}/devtools'
        self.process = self.made.of('a', 'A', self.wants.append)

    def test_the_tree_it_reads_is_the_tree_read_in_this_process_each_time(self):
        browser = Browser(page_of('A')); here = incremental.Reader()
        for _ in range(4):
            expected = here.read(browser.call_many); answer = self.process.read([], False)
            self.assertEqual(answer.tree, as_sent(expected))
            self.assertEqual((answer.cost['nodes'], answer.mismatches, answer.ax_found), (len(expected['nodes']), [], []))

    def test_a_node_that_did_not_change_is_the_node_the_runtime_has(self):
        trees = [self.process.read([], False).tree['nodes'] for _ in range(3)]      # the third is made from what changed
        self.assertTrue(all(a is b for a, b in zip(trees[1], trees[2])))
        self.assertEqual(len(trees[2]), len(trees[1]))

    def test_it_keeps_what_it_read_and_is_told_of_a_load(self):
        hows = [self.process.read([], False).cost for _ in range(3)]
        self.assertEqual([cost['how'] for cost in hows], ['full', 'full', 'incremental'])      # a young document is read whole until two reads agree
        loaded = self.process.read([], True).cost
        self.assertEqual((loaded['how'], loaded['reason']), ('full', 'loadComplete'))

    def test_a_change_the_browser_tells_it_of_asks_for_a_read(self):
        self.process.read([], False)
        self.browser.say('changed', 'A')
        self.assertTrue(until(lambda: self.wants == ['nodesUpdated']), self.wants)

    def test_it_says_when_its_page_is_closed_and_ends(self):
        self.process.read([], False)
        self.browser.say('close', 'A')
        self.assertTrue(until(lambda: not self.process.alive()))
        with self.assertRaisesRegex(RuntimeError, PAGE_CLOSED): self.process.read([], False)

    def test_it_says_when_the_browser_goes_and_ends(self):
        self.process.read([], False)
        self.browser.say('relaunch')
        self.assertTrue(until(lambda: not self.process.alive()))
        with self.assertRaisesRegex(RuntimeError, BROWSER_GONE): self.process.read([], False)

    def test_a_load_the_browser_tells_it_of_asks_for_a_read(self):
        self.process.read([], False)
        self.browser.say('loaded', 'A')
        self.assertTrue(until(lambda: self.wants == ['loadComplete']), self.wants)

    def test_a_page_that_is_closed_before_it_is_taken_is_said_to_be_gone_and_is_not_a_process_that_failed(self):
        self.browser.say('close', 'B')
        process = self.made.of('b', 'B', self.wants.append)
        with self.assertRaisesRegex(RuntimeError, PAGE_CLOSED): process.read([], False)
        self.assertTrue(until(lambda: not process.alive()))

    def test_a_spare_ends_when_its_input_does(self):
        self.assertTrue(until(lambda: self.made.spare is not None))
        spare = self.made.spare
        spare.child.stdin.close()
        self.assertTrue(until(lambda: not spare.alive()))


class TheLinesOfAnAnswer(unittest.TestCase):
    class Reader: cost = {'how': 'full'}; mismatches = []; ax_found = []

    def test_what_is_the_same_as_in_the_tree_before_is_not_sent_and_the_rest_comes_in_lines_of_a_size(self):
        same = {'ix': 0}; before = [same, {'ix': 1}, {'ix': 2}]
        tree = {'nodes': [same, {'ix': 1}, {'ix': 2, 'name': 'x'}, {'ix': 3}, {'ix': 4}], 'focusIx': 2, 'url': 'u'}
        with mock.patch.object(page_reader, 'CHUNK', 2):
            lines = page_reader.answer_lines(7, tree, before, self.Reader)
        self.assertEqual([line.get('nodes') for line in lines[:-1]], [[[2, {'ix': 2, 'name': 'x'}], [3, {'ix': 3}]], [[4, {'ix': 4}]]])
        self.assertEqual(lines[-1], {'read': 7, 'count': 5, 'tree': {'focusIx': 2, 'url': 'u'}, 'cost': {'how': 'full'}, 'mismatches': [], 'axFound': []})

    def test_a_tree_that_is_shorter_is_told_by_its_count(self):
        lines = page_reader.answer_lines(1, {'nodes': [{'ix': 0}]}, [{'ix': 0}, {'ix': 1}], self.Reader)
        self.assertEqual([line.get('count') for line in lines], [1])


class TheFirstReadOfADocument(unittest.TestCase):
    def test_it_is_said_to_begin_and_to_end_and_no_other_read_is(self):
        said = []; browser = Browser(page_of('A'))
        telling = page_reader.telling_reader(False, said.append)
        began = time.time()
        telling.read(browser.call_many)
        self.assertEqual([(m['urgent'], m['since'] is None) for m in said], [(1, False), (1, True)])
        self.assertGreaterEqual(said[0]['since'], began)
        del said[:]
        telling.read(browser.call_many)      # whole again, to settle, and not waited for
        self.assertEqual(said, [])


class TheProcesses(WithReaders):
    def test_a_page_is_given_the_spare_and_keeps_it_and_another_spare_is_started(self):
        made = self.readers(stand_in()); spare = made.spare
        process = made.of('a', 'A', None)
        self.assertIs(process, spare)
        self.assertIs(made.of('a', 'A', None), process)
        self.assertTrue(until(lambda: made.spare is not None))
        self.assertIsNot(made.spare, process)

    def test_a_page_beyond_the_cap_has_none_until_one_is_gone(self):
        made = self.readers(stand_in(), cap=1)
        self.assertIsNotNone(made.of('a', 'A', None))
        self.assertIsNone(made.of('b', 'B', None))
        made.drop('a')
        self.assertIsNotNone(made.of('c', 'C', None))
        self.assertIsNone(made.of('b', 'B', None))      # a page read in the runtime stays there: a second converter would number its nodes again

    def test_a_process_that_cannot_be_started_leaves_the_page_to_the_runtime(self):
        with mock.patch('traceback.print_exc'):
            made = self.readers(['/nonexistent'])
            self.assertIsNone(made.of('a', 'A', None))

    def test_a_page_closed_before_it_is_given_up_is_not_remembered_again(self):
        made = self.readers(stand_in()); made.of('a', 'A', None)
        made.drop('a'); made.give_up('a')
        self.assertEqual(made.pages, {})

    def test_the_process_of_a_page_that_is_closed_ends(self):
        made = self.readers(stand_in()); process = made.of('a', 'A', None)
        made.drop('a')
        self.assertTrue(ended(process.child.pid))

    def test_a_read_in_flight_when_its_page_is_closed_is_still_answered(self):
        made = self.readers(stand_in('slow')); process = made.of('a', 'A', None); answers = []
        reading = threading.Thread(target=lambda: answers.append(process.read([], False))); reading.start()
        self.assertTrue(until(lambda: not process.idle.is_set()))
        made.drop('a'); reading.join(10)
        self.assertEqual([a.tree['asked']['read'] for a in answers], [1])      # it takes longer than a process is given to end
        self.assertTrue(ended(process.child.pid))

    def test_a_browser_launched_again_ends_every_process_and_starts_a_new_spare(self):
        made = self.readers(stand_in()); process = made.of('a', 'A', None)
        self.assertTrue(until(lambda: made.spare is not None))
        spare = made.spare
        made.restart()
        self.assertTrue(ended(process.child.pid)); self.assertTrue(ended(spare.child.pid))
        self.assertTrue(made.spare.alive())
        self.assertIsNot(made.of('a', 'A', None), process)

    def test_the_end_of_the_run_leaves_no_process_and_no_new_one(self):
        made = self.readers(stand_in('silent'))      # which does not end when its input does
        made.of('a', 'A', None); made.close()
        for process in made.started: self.assertTrue(ended(process.child.pid))
        self.assertGreaterEqual(len(made.started), 1)
        self.assertIsNone(made.of('b', 'B', None))


class TheRuntimesReads(unittest.TestCase):
    def cdp_with(self, how):
        """A `Cdp` that is not connected, whose pages are read by stand-ins and, in the runtime, from a recorded page."""
        c = reader(); c.stopped = False; c.target_of = {'s': 't'}; browser = Browser(page_of('A'))
        c.call_many = lambda commands, session=None, timeout=20: browser.call_many(commands)
        c.page_readers = page_reader.PageReaders(stand_in(how)); self.addCleanup(c.page_readers.close)
        return c

    def read(self, c, cost=None): return c._read('s', 't', 0, cost)

    def test_the_process_is_told_what_was_heard_of_the_page_and_its_answer_is_counted(self):
        c = self.cdp_with('answers'); c.visited = {'s': {8, 7}}; c.loaded = {'s'}; c.hints = {'s': [[{'nodeId': '5'}]]}; cost = {}
        tree = self.read(c, cost)
        self.assertEqual(tree['asked'], {'read': 1, 'visits': [7, 8], 'loaded': True})
        self.assertEqual((c.visited, c.loaded, c.hints, c.reading), ({}, set(), {}, {}))
        self.assertEqual((c.reads['full'], c.reads['fullMs'], c.reads['inProcess'], cost['how']), (1, 1.0, 0, 'full'))

    def test_a_difference_the_process_found_is_reported(self):
        c = self.cdp_with('differs'); said = []; c.on_verify = said.append
        self.read(c)
        self.assertEqual(([(r['page'], r['diff'], r['nodes']) for r in said], c.reads['differing']), ([('t', [[3, 'link', [['name', 'a', 'b']]]], 2)], 1))

    def test_a_process_that_ends_leaves_the_page_to_be_read_here_from_then_on_and_it_is_counted(self):
        c = self.cdp_with('ends')
        with mock.patch('sys.stderr'):
            trees = [self.read(c), self.read(c)]
        self.assertEqual([len(t['nodes']) > 2 for t in trees], [True, True])
        self.assertEqual((c.reads['inProcess'], c.page_readers.pages), (2, {(0, 't'): None}))

    def test_a_process_that_does_not_take_its_page_in_time_is_given_up(self):
        c = self.cdp_with('silent'); began = time.time()
        with mock.patch('sys.stderr'): self.read(c)
        self.assertGreaterEqual(time.time() - began, page_reader.ATTACH_LIMIT - 0.1)
        self.assertLess(time.time() - began, page_reader.ATTACH_LIMIT + 3)
        self.assertEqual(c.reads['inProcess'], 1)

    def test_a_read_that_the_end_of_the_run_cut_off_is_not_made_again_here(self):
        c = self.cdp_with('ends'); c.stopped = True
        with self.assertRaisesRegex(RuntimeError, 'the run ended'): self.read(c)
        self.assertEqual(c.reads['inProcess'], 0)

    def test_a_page_that_is_gone_is_a_read_that_failed_and_not_one_made_here(self):
        c = self.cdp_with('gone')
        with self.assertRaisesRegex(RuntimeError, PAGE_CLOSED): self.read(c)
        self.assertEqual(c.reads['inProcess'], 0)

    def test_a_load_the_process_heard_is_a_load_unless_this_connection_heard_it_a_moment_ago(self):
        c = self.cdp_with('answers')
        c._process_wants('s', 'loadComplete')
        self.assertEqual((c.loaded, c.wanted), ({'s'}, {'s': {'loadComplete'}}))
        c.loaded.clear(); c.heard_load['s'] = time.time()
        c._process_wants('s', 'loadComplete')
        self.assertEqual(c.loaded, set())
        c._process_wants('s', 'nodesUpdated')
        self.assertEqual(c.wanted['s'], {'loadComplete', 'nodesUpdated'})

    def test_a_browser_launched_again_ends_the_processes_of_the_one_before(self):
        c = reader(); c.stopped = False; c.generation = 1; c.installed = set(); c.url_of = {}; c.on_connect = lambda: None; c.page_readers = mock.Mock()
        class Gone(FakeSocket):
            def recv(self): raise ConnectionError()
        connections = []
        def connect():
            connections.append(1)
            return Gone() if len(connections) == 1 else None      # one browser, and the run is over
        c._connect = connect
        c._run()
        c.page_readers.restart.assert_called_once_with()

    def test_the_end_of_the_run_does_not_wait_for_a_read_in_flight_and_the_process_is_gone_after_a_moment(self):
        c = self.cdp_with('slow'); c.stopped = False; c.ws = FakeSocket(); c.ending = None
        cut_off = []
        def read():
            try: c._read('s', 't', 0)
            except RuntimeError as e: cut_off.append(str(e))
        reading = threading.Thread(target=read); reading.start()
        self.assertTrue(until(lambda: c.reading.get('s') is not None))
        pid = c.reading['s'].child.pid
        began = time.time(); c.stop(); self.assertLess(time.time() - began, 0.5)
        c.join(); self.assertLess(time.time() - began, 2.5); self.assertTrue(ended(pid))
        reading.join(5); self.assertEqual(len(cut_off), 1)      # told so, and not read again here

    def test_a_page_that_is_closed_ends_its_process(self):
        c = self.cdp_with('answers'); self.read(c)
        process = c.page_readers.pages[(0, 't')]
        c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 's'}})
        self.assertEqual(c.page_readers.pages, {}); self.assertTrue(ended(process.child.pid))

    def test_the_first_read_of_a_document_is_waited_for_until_the_process_says_it_has_been_made(self):
        c = self.cdp_with('urgent')
        reading = threading.Thread(target=self.read, args=(c,)); reading.start()
        self.assertTrue(until(lambda: 's' in c.reading and c.reading['s'].urgent_since is not None))
        began = time.time(); c.wait_for_first_reads()
        self.assertGreaterEqual(time.time() - began, 0.2)
        self.assertTrue(reading.is_alive())      # what ended the wait is what the process said, and not the answer
        reading.join(5)


class TheWholeRuntimeSide(unittest.TestCase):
    """`Cdp` against the fake browser, with its two pages."""
    def connected(self):
        self.browser = RunningBrowser(); self.addCleanup(self.browser.close); self.trees = []
        c = cdp.Cdp(devtools.AtPort(self.browser.port), lambda event: None, self.trees.append); self.addCleanup(c.stop)
        return c

    def read_of(self, since=0): return sorted({tree['title'] for tree in self.trees[since:]})

    def test_a_browser_launched_again_and_the_end_of_the_run_leave_no_process(self):
        c = self.connected()
        self.assertTrue(until(lambda: self.read_of() == ['A', 'B']), self.trees)
        first = [p.child.pid for p in c.page_readers.pages.values()]
        self.assertEqual(len(first), 2)
        before = len(self.trees); self.browser.say('relaunch')
        self.assertTrue(until(lambda: self.read_of(before) == ['A', 'B']), self.trees[before:])
        for pid in first: self.assertTrue(ended(pid))
        self.assertEqual(c.reads['inProcess'], 0)
        c.stop()
        for process in c.page_readers.started: self.assertTrue(ended(process.child.pid))

    def test_a_run_that_keeps_what_each_read_was_given_reads_in_the_runtime(self):
        for name in ('RAW_LOG', 'CONVERSATION_LOG'):
            with tempfile.TemporaryDirectory() as directory, mock.patch.object(cdp, name, os.path.join(directory, 'kept.jsonl')):
                c = self.connected()
                self.assertIsNone(c.page_readers, name)
                self.assertTrue(until(lambda: self.read_of() == ['A', 'B']), name)
                self.assertTrue(until(lambda: c.reads['inProcess'] >= 2), name)
                c.stop()


if __name__ == '__main__': unittest.main()
