"""A11-1155: while the walk of a live page has a page, it is read for the walk alone, and the helper is told that the runtime is at work. All but the last class need no browser and no NVDA: `Cdp` is given no socket, and the walk no sweeper. The last
reads a generated page that changes as it scrolls (sample-suite/pages/a11-1155) through the package's own `readListsAsNvda`, and counts the trees read. It skips as test_a11_1127_lists_as_scrolled.py does."""
import collections, json, os, pathlib, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cdp as cdp_module
from cdp import Cdp
from predictor.asked import AT_WORK_EVERY, QUIET_LIMIT, Asked, AskedLists
from visited_links import VisitedLinks
from test_a11_1127_lists_as_scrolled import DRIVE, HAVE, NODE, PYTHON, RUNTIME, driven


def a_cdp():
    cdp = Cdp.__new__(Cdp); cdp.begun = {}
    cdp.wake = threading.Condition(); cdp.out = threading.Lock(); cdp.stopped = False; cdp.outbox = []
    cdp.calling, cdp.retried = {}, {}
    cdp.wanted, cdp.held, cdp.hints, cdp.visited, cdp.contexts, cdp.heard_load, cdp.read_ended, cdp.focus_answered = {}, {}, {}, {}, {}, {}, {}, {}
    cdp.loaded, cdp.serving, cdp.installed = set(), set(), set()
    cdp.frames, cdp.frame_count, cdp.focus_frame, cdp.facts_asked, cdp.url_of, cdp.tree_threads = {}, {}, {}, {}, {}, {}
    cdp.generation = 1; cdp.target_of = {'s': 'T'}; cdp.page_numbers = {(1, 'T'): 0}; cdp.reads = collections.Counter(); cdp.heard_answers = set()
    cdp.on_event = mock.Mock(); cdp.on_read_failed = mock.Mock(); cdp._post = mock.Mock(); cdp.visited_links = VisitedLinks()
    return cdp


def said(cdp, **event):
    cdp._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': cdp_module.json.dumps(event)}})


def reads(cdp):
    """The reasons of each read that the page's reader makes of what is wanted now."""
    made = []
    with mock.patch.object(cdp, '_serve', lambda session, why: made.append(sorted(why)) or 0): cdp._page_trees('s')
    return made


# the page's main window as the waiting helper leaves it: what it is handed, and what is left in the window for a helper that waits later
HEAR = 'const window = {}, heard = []; window.__aeAskHear = said => heard.push(said); eval(process.argv[1]); delete window.__aeAskHear; process.stdout.write(JSON.stringify({heard, left: window}))'


class WhatReachesThePage(unittest.TestCase):
    def sent(self, tell):
        cdp = a_cdp(); tell(cdp)
        (method, params, session), = [call.args for call in cdp._post.call_args_list]
        self.assertEqual((method, session), ('Runtime.evaluate', 's'))
        return params['expression']

    def in_a_window(self, expression):
        return cdp_module.json.loads(subprocess.run([NODE, '-e', HEAR, expression], capture_output=True, text=True, timeout=60, check=True).stdout)

    @unittest.skipUnless(NODE, 'needs node to run the expression')
    def test_the_word_of_being_at_work_is_heard_and_takes_no_questions_place(self):
        word = {'id': 'call', 'atWork': 2}
        self.assertEqual(self.in_a_window(self.sent(lambda cdp: cdp.tell_at_work(0, word))), {'heard': [word], 'left': {'__aeAtWork': word}})

    @unittest.skipUnless(NODE, 'needs node to run the expression')
    def test_a_question_and_the_end_of_a_call_are_heard(self):
        for message in ({'id': 'call', 'n': 1, 'uid': 7}, {'id': 'call', 'done': True}):
            self.assertEqual(self.in_a_window(self.sent(lambda cdp: cdp.ask_page(0, message))), {'heard': [message], 'left': {'__aeAsked': message}})

    def test_a_page_that_is_not_known_and_a_browser_that_has_gone_are_told_nothing(self):
        cdp = a_cdp(); cdp.tell_at_work(1, {})
        cdp._post.assert_not_called()
        cdp._post.side_effect = ConnectionError
        cdp.tell_at_work(0, {})
        cdp._post.assert_called_once()


class AHeldPage(unittest.TestCase):
    def held(self):
        cdp = a_cdp()
        said(cdp, e='asked-lists', id='call'); cdp.wanted.clear()
        cdp.ask_page(0, {'id': 'call', 'n': 1})
        return cdp

    def test_a_change_or_a_scroll_begins_no_read_and_the_walks_scroll_takes_them_with_it(self):
        cdp = self.held()
        said(cdp, e='tick', why='scroll'); cdp._want('s', 'mutation'); cdp._want('s', 'nodesUpdated')
        self.assertEqual(reads(cdp), [])
        said(cdp, e='asked-scrolled', id='call', n=1, moved=True)
        self.assertEqual(reads(cdp), [['asked-scrolled', 'mutation', 'nodesUpdated', 'scroll']])

    def test_what_is_kept_does_not_make_the_runtime_busy_and_a_read_under_way_does(self):
        cdp = self.held(); cdp._want('s', 'mutation')
        self.assertFalse(cdp.busy())
        cdp.serving.add('s')
        self.assertTrue(cdp.busy())
        cdp.serving.clear(); cdp._want('s', 'asked-scrolled')
        self.assertTrue(cdp.busy())

    def test_done_of_the_call_lifts_the_hold_and_what_was_kept_is_read(self):
        cdp = self.held(); cdp._want('s', 'mutation')
        cdp.ask_page(0, {'id': 'call', 'done': True})
        self.assertEqual(reads(cdp), [['mutation']])

    def test_done_of_another_call_of_the_page_lifts_nothing(self):
        cdp = self.held(); cdp._want('s', 'mutation')
        cdp.ask_page(0, {'id': 'second', 'done': True})
        self.assertEqual(reads(cdp), [])

    def test_a_new_document_lifts_the_hold_however_it_is_heard_of(self):
        for heard in (lambda cdp: cdp._handle({'method': 'Accessibility.loadComplete', 'sessionId': 's'}),
                      lambda cdp: cdp._process_wants('s', 'loadComplete'),
                      lambda cdp: cdp._handle({'method': 'Runtime.executionContextsCleared', 'sessionId': 's', 'params': {}})):
            cdp = self.held(); cdp._want('s', 'mutation')
            heard(cdp)
            self.assertEqual(len(reads(cdp)), 1)

    def test_the_contexts_of_a_frame_of_another_site_lift_nothing(self):
        cdp = self.held(); cdp.frames['f'] = {'page': 's', 'id': 'F', 'number': 1}
        cdp._handle({'method': 'Runtime.executionContextsCleared', 'sessionId': 'f', 'params': {}})
        self.assertEqual(cdp.held, {'s': 'call'})

    def test_a_page_that_is_closed_is_held_no_more(self):
        cdp = self.held()
        cdp._forget_session('s')
        self.assertEqual(cdp.held, {})

    def test_the_browser_reached_again_holds_no_page(self):
        cdp = self.held(); cdp.page_readers = None; cdp.ws = None; connections = iter([mock.Mock(recv=mock.Mock(side_effect=ConnectionError)), None])
        cdp._connect = lambda: next(connections); cdp.on_connect = mock.Mock(); cdp._send = mock.Mock(); cdp._abandon_replies = mock.Mock(); cdp._detach_all = mock.Mock()
        cdp._run()
        self.assertEqual(cdp.held, {})

    def failed_read(self, cdp, why):
        cdp._read = mock.Mock(side_effect=RuntimeError('navigating'))
        with mock.patch.object(cdp_module, 'READ_AGAIN_REST', 0): cdp._read_and_hand_on('s', 'T', 1, why)
        return cdp.wanted.get('s')

    def test_a_walks_read_that_failed_is_asked_for_again(self):
        self.assertEqual(self.failed_read(self.held(), {'asked-scrolled'}), {'asked-scrolled'})

    def test_no_other_failed_read_is_and_none_of_a_page_no_walk_holds(self):
        self.assertIsNone(self.failed_read(self.held(), {'mutation'}))
        self.assertIsNone(self.failed_read(a_cdp(), {'asked-scrolled'}))

    def test_a_call_whose_document_has_gone_holds_the_new_one_no_more(self):
        cdp = self.held()
        cdp._handle({'method': 'Runtime.executionContextsCleared', 'sessionId': 's', 'params': {}})
        cdp.ask_page(0, {'id': 'call', 'n': 2})
        self.assertEqual(cdp.held, {})

    def test_a_load_that_completes_in_the_same_document_leaves_the_next_question_to_hold_again(self):
        cdp = self.held()
        cdp._handle({'method': 'Accessibility.loadComplete', 'sessionId': 's'})
        cdp.ask_page(0, {'id': 'call', 'n': 2})
        self.assertEqual(cdp.held, {'s': 'call'})

    def test_a_page_that_cannot_be_read_is_read_again_so_many_times_for_one_question(self):
        cdp = self.held(); made = []
        for _ in range(cdp_module.READ_AGAIN_TIMES + 2): made.append(self.failed_read(cdp, {'asked-scrolled'})); cdp.wanted.clear()
        self.assertEqual(made.count({'asked-scrolled'}), cdp_module.READ_AGAIN_TIMES)
        cdp.ask_page(0, {'id': 'call', 'n': 2})
        self.assertEqual(self.failed_read(cdp, {'asked-scrolled'}), {'asked-scrolled'})

    def test_the_read_a_scroll_asks_for_waits_until_its_event_is_handed_on(self):
        cdp = self.held(); waiting = cdp._deliver({'e': 'focusin', 'page': 0}, pending=True)
        said(cdp, e='asked-scrolled', id='call', n=1, moved=True, page=0)
        self.assertEqual(cdp.wanted, {})
        cdp._release(waiting)
        self.assertEqual(cdp.wanted, {'s': {'asked-scrolled'}})

    def test_the_helpers_word_that_it_leaves_is_handed_on_and_asks_for_no_tree(self):
        cdp = a_cdp()
        said(cdp, e='asked-left', id='call', t=round(time.time() * 1000))
        self.assertEqual((cdp.on_event.call_args.args[0]['e'], cdp.wanted), ('asked-left', {}))

    def test_a_question_of_the_focus_does_not_wait_for_a_read_the_hold_keeps_back(self):
        from resolution import Resolution
        cdp = self.held(); cdp._want('s', 'mutation')
        asked = Resolution(cdp, 's', {}, {}); asked.began = time.monotonic()
        self.assertEqual(asked.seconds_more(), 0)


class AWalk(AskedLists):
    def __init__(self, now=1000.0):
        self.stats = collections.Counter(); self.calls = {}; self.pending_sweeps = []; self.records = []
        self.words, self.messages, self.answers = [], [], []
        self.sweeper = mock.Mock(answer=lambda number, reply: self.answers.append(reply))
        self.tell_at_work = lambda number, word: self.words.append(word['atWork'])
        self.ask_page = lambda number, message, node=None: self.messages.append(message)
        self.page = mock.Mock(uid=0, url='http://h/a#top', root_uid='a', last={}, state=None)
        self.page.asked = self.walk = Asked(self.page, 'call', 0, now)
        self.pages = {0: self.page}

    def record_not_made(self, number, url, request, reason): self.records.append(reason)


class TheRuntimeAtWork(unittest.TestCase):
    def test_a_call_that_waits_behind_a_sweep_is_told_every_so_often(self):
        walk = AWalk(); walk.walk.requests = ['queued']
        for later in (AT_WORK_EVERY - 1, AT_WORK_EVERY, AT_WORK_EVERY + 1, 2 * AT_WORK_EVERY): walk.start_walks(1000 + later, reading=False)
        self.assertEqual(walk.words, [1, 2])

    def test_a_walk_that_has_a_question_out_is_told_nothing(self):
        walk = AWalk(); walk.walk.requests = ['queued']; walk.walk.question = {'n': 1}
        walk.start_walks(1000 + 10 * AT_WORK_EVERY, reading=False)
        self.assertEqual(walk.words, [])

    def test_a_page_that_never_rests_is_told_as_its_trees_come(self):
        walk = AWalk(); walk.walk.requests = []; walk.start_overdue = lambda call: None
        walk.seen_now = lambda: 1000 + min(AT_WORK_EVERY, QUIET_LIMIT)
        walk.take_walk_tree(walk.page, {})
        self.assertEqual(walk.words, [1])


class TheHelperLeaves(unittest.TestCase):
    REASON = 'the test stopped waiting for the runtime'

    def left(self, walk, ident='call'):
        walk.on_asked({'e': 'asked-left', 'page': 0, 'id': ident})

    def test_a_queued_walk_ends_with_that_reason_and_is_not_sent(self):
        walk = AWalk(); walk.walk.requests = [mock.Mock()]; walk.pending_sweeps = [walk.walk]
        self.left(walk)
        self.assertEqual((walk.records, walk.pending_sweeps, walk.page.asked), ([self.REASON], [], None))

    def test_a_running_walk_is_told_to_stop(self):
        walk = AWalk(); walk.walk.requests = [mock.Mock()]; walk.walk.question = {'n': 1}; walk.walk.number = 3
        self.left(walk)
        self.assertEqual((walk.records, walk.answers), ([self.REASON], [{'stop': self.REASON}]))

    def test_a_call_that_has_no_walk_yet_ends_too(self):
        walk = AWalk(); walk.page.asked = None; walk.calls = {0: ('call', 0, 1000, 'http://h/a', None)}
        self.left(walk)
        self.assertEqual((walk.records, walk.calls), ([self.REASON], {}))

    def test_another_calls_word_ends_no_call_that_has_no_walk_yet(self):
        walk = AWalk(); walk.page.asked = None; walk.calls = {0: ('call', 0, 1000, 'http://h/a', None)}
        self.left(walk, ident='second')
        self.assertEqual((walk.records, list(walk.calls)), ([], [0]))

    def test_the_word_reaches_the_walk_as_an_event_of_the_page(self):
        from predictor.page_events import PageEvents
        walk = AWalk(); walk.walk.requests = [mock.Mock()]
        PageEvents.on_page_event(walk, {'e': 'asked-left', 'page': 0, 'id': 'call'})
        self.assertEqual(walk.records, [self.REASON])

    def test_another_calls_word_ends_nothing(self):
        walk = AWalk()
        self.left(walk, ident='second')
        self.assertEqual((walk.records, walk.page.asked), ([], walk.walk))


class TheScroll(unittest.TestCase):
    def scrolled(self, **event):
        walk = AWalk(); walk.walk.requests = [mock.Mock()]; walk.walk.url = 'http://h/a#top'; walk.walk.question = {'n': 1, 'uid': 'b', 'fresh': False}
        walk.walk_scrolled(walk.page, {'id': 'call', 'n': 1, 'uid': 'b', 'moved': True, 't': 5000, **event})
        return walk

    def test_a_page_whose_clock_is_ahead_dates_its_scroll_by_when_the_runtime_heard_of_it(self):
        walk = AWalk(); walk.walk.url = 'http://h/a'; walk.walk.question = {'n': 1, 'uid': 'b', 'fresh': False}
        walk.on_asked({'e': 'asked-scrolled', 'page': 0, 'id': 'call', 'n': 1, 'uid': 'b', 'moved': True, 't': 9000}, arrived=5.0004)
        self.assertEqual(walk.walk.after, 5000)

    def test_another_address_ends_the_walk(self):
        walk = self.scrolled(url='http://h/other')
        self.assertEqual((walk.records, walk.answers), (['the page navigated'], [{'stop': 'the page navigated'}]))

    def test_another_fragment_of_the_same_address_does_not(self):
        walk = self.scrolled(url='http://h/a#further')
        self.assertEqual((walk.records, walk.walk.reads), ([], 1))

    def test_the_scrolls_after_which_the_page_had_not_stopped_are_counted(self):
        self.assertEqual([self.scrolled(still=False).walk.never_still, self.scrolled(still=True).walk.never_still, self.scrolled().walk.never_still], [1, 0, 0])

    def test_the_sweeps_record_counts_them(self):
        walk = AWalk(); walk.walk.requests = [mock.Mock()]; walk.walk.never_still = 2
        walk.record_sweep = mock.Mock(); walk.stats = {'sweeps': []}
        walk.walked(walk.walk, {'found': {'ms': 1, 'lists': {}}})
        self.assertEqual(walk.record_sweep.call_args.args[0]['neverStill'], 2)


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class APageThatChangesAsItScrolls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(made.cleanup)
        profile = pathlib.Path(made.name) / 'profile.jsonl'
        with mock.patch.dict(os.environ, {'AE_PROFILE': str(profile)}):
            cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), json.dumps([{'name': 'churn', 'page': '../a11-1155/churn', 'on': True}]), str(profile) + '.rec')['churn']
        cls.reads = [json.loads(line)['why'] for line in profile.read_text(encoding='utf-8').splitlines()]

    def test_from_its_first_scroll_to_its_last_the_walk_reads_one_tree_for_each_scroll_that_moved(self):
        self.assertEqual((self.got['errors'], self.got['skipped']), ([], []))
        asked = self.got['asked']
        self.assertGreater(asked['treeReads'], 3)
        of_the_walk = [at for at, why in enumerate(self.reads) if 'asked-scrolled' in why]
        during = self.reads[of_the_walk[0]:of_the_walk[-1] + 1]
        self.assertEqual([why for why in during if 'asked-scrolled' not in why], [])
        self.assertEqual(len(during), asked['treeReads'])


if __name__ == '__main__': unittest.main()
