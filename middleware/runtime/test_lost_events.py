"""A11-591: every event a test's browser reports is told, or a `lost` record says that it was not. Before, an event whose page never had a tree spoken was dropped without a trace, and the test's report was
short or empty with nothing to say why.

No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`, which say nothing; what is told shows in the predictor's counts of keys and focus moves."""
import os, queue, sys, threading, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main
from predictor import lost_events as predictor_lost_events
from predictor.predictor import Predictor
from test_node_loss import StandInNvda, node, tree


def key(t, url='http://x/', name='a', **extra): return {'e': 'keydown', 't': t, 'key': name, 'url': url, 'pageUrl': url, **extra}
def focus(t, url='http://x/', **extra): return {'e': 'focusin', 't': t, 'tag': 'a', 'names': ['Law'], 'url': url, 'pageUrl': url, **extra}
def report(t, dialogs=(), errors=(), url='http://x/', **extra): return {'e': 'observe', 't': t, 'url': url, 'pageUrl': url, 'dialogs': list(dialogs), 'errors': list(errors), **extra}
DIALOG = {'tag': 'div', 'id': 'banner', 'names': ['Cookies']}


def page_tree(t, page=1, url='http://x/', root=0):
    """A loaded tree of page `page` at `url`; another `root` is another document."""
    snap = tree(t, url=url, dialog=False)
    snap['nodes'][0]['uid'] = root
    return dict(snap, page=page)


class Predicting(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def hear(self, *events):
        for event in events: self.predictor.on_page_event(event)

    def lost(self): return [r for r in self.records if r['kind'] == 'lost']

    def lost_events(self): return [(r['t'], r['event'], r['cause']) for r in self.lost()]


class EventsThatCannotBeTold(Predicting):
    def test_events_of_a_page_that_never_had_a_tree_are_reported_lost(self):
        self.hear(key(20), key(30), focus(10), key(40))
        stats = self.predictor.finish()
        self.assertEqual(self.lost_events(), [(10, 'focusin', 'no-tree'), (20, 'keydown', 'no-tree'), (30, 'keydown', 'no-tree'), (40, 'keydown', 'no-tree')])
        self.assertEqual(self.lost()[0], {'kind': 'lost', 't': 10, 'url': 'http://x/', 'event': 'focusin', 'cause': 'no-tree', 'resolution': 'none', 'element': {'tag': 'a', 'id': None, 'name': 'Law'}})
        self.assertEqual(stats['lostEvents'], 4)

    def test_a_lost_key_press_is_named_and_one_that_types_is_only_a_character(self):
        """A11-1153: agreement/own_page.py reads which keys were lost. No record holds what a test typed."""
        presses = [dict(name='Tab'), dict(name='Tab', shift=True), dict(name='Escape'), dict(name='Control', ctrl=True), dict(name='Home', ctrl=True),
                   dict(name='a'), dict(name='A', shift=True), dict(name='7'), dict(name=' '), dict(name='é'), dict(name='a', ctrl=True)]
        self.hear(*(key(20 + at, **press) for at, press in enumerate(presses)), focus(99))
        self.predictor.finish()
        by_event = [r.get('key') for r in sorted(self.lost(), key=lambda r: r['t'])]
        self.assertEqual(by_event, ['Tab', 'Shift+Tab', 'Escape', 'Control', 'Control+Home', 'character', 'character', 'character', 'character', 'character', 'character', None])

    def test_each_lost_event_keeps_its_own_time_so_that_tests_sharing_a_page_are_each_told_theirs(self):
        self.hear(key(20), key(5000))
        self.predictor.finish()
        self.assertEqual([r['t'] for r in self.lost()], [20, 5000])

    def test_events_dropped_by_a_restart_are_reported_lost(self):
        self.hear(key(20), key(30), focus(10), key(40))
        self.predictor.restart()
        self.assertEqual([r['cause'] for r in self.lost()], ['no-tree'] * 4)
        self.predictor.on_snapshot(page_tree(50))      # the browser that came next, at the same address: it is told nothing of the old one's
        stats = self.predictor.finish()
        self.assertEqual((stats['keys'], stats['focusEvents'], stats['lostEvents'], len(self.lost())), (0, 0, 4, 4))

    def test_a_focus_move_whose_element_no_tree_of_its_page_holds_is_reported_lost(self):
        self.predictor.on_snapshot(page_tree(1))
        self.hear(dict(focus(20), tag='video', names=['Player']))
        stats = self.predictor.finish()
        self.assertEqual(stats['unresolvedFocus'], 1)
        self.assertEqual(self.lost_events(), [(20, 'focusin', 'no-node')])
        self.assertEqual(stats['lostEvents'], 1)

    def test_a_lost_focus_move_says_how_the_browser_answered_and_which_element_it_was(self):
        self.predictor.on_snapshot(page_tree(1))
        self.hear(dict(focus(20), tag='video', id='player', names=['Player'], resolution='timeout'))
        self.predictor.finish()
        self.assertEqual([(r['resolution'], r['element']) for r in self.lost()], [('timeout', {'tag': 'video', 'id': 'player', 'name': 'Player'})])

    def test_the_element_is_named_as_the_browser_named_it_and_the_name_is_cut(self):
        self.predictor.on_snapshot(page_tree(1))
        self.hear(dict(focus(20), tag='td', names=['page script'], axName='x' * 100, backendNodeId=9, resolution='node'))
        self.predictor.finish()
        self.assertEqual(self.lost()[0]['element'], {'tag': 'td', 'id': None, 'name': 'x' * 80})
        self.assertEqual(self.lost()[0]['resolution'], 'node')

    def test_a_recorded_focus_move_with_no_resolution_reads_as_none_and_a_key_has_neither_field(self):
        self.hear(focus(10), key(20))
        self.predictor.finish()
        by_event = {r['event']: r for r in self.lost()}
        self.assertEqual(by_event['focusin']['resolution'], 'none')
        self.assertNotIn('resolution', by_event['keydown']); self.assertNotIn('element', by_event['keydown'])

    def test_a_page_that_had_its_tree_loses_nothing(self):
        self.predictor.speak = lambda *a, **k: {'kind': 'speech'}      # the stand-in NVDA says nothing, and a move it says nothing for is `lost` as `silent` (test_walk_ends_early.py)
        self.predictor.on_snapshot(element(page_tree(1), 'Open', 40))
        self.hear(key(20), focused(30, 'Open', 40))
        stats = self.predictor.finish()
        self.assertEqual((stats['keys'], stats['focusEvents'], stats['unresolvedFocus']), (1, 1, 0))
        self.assertEqual((self.lost(), stats['lostEvents']), ([], 0))

    def test_a_report_of_no_dialog_and_no_error_is_not_an_event_that_can_be_lost(self):
        self.hear(report(10))
        self.assertEqual(self.predictor.finish()['lostEvents'], 0)
        self.assertEqual(self.lost(), [])

    def test_a_report_of_a_dialog_is_one(self):
        self.hear(report(10, dialogs=[DIALOG]))
        self.assertEqual(self.predictor.finish()['lostEvents'], 1)
        self.assertEqual([r['event'] for r in self.lost()], ['observe'])

    def test_events_the_connection_had_not_delivered_are_lost_under_that_cause(self):
        self.hear(key(20, undelivered=True))
        self.predictor.finish()
        self.assertEqual([r['cause'] for r in self.lost()], ['undelivered'])

    def test_an_undelivered_event_whose_page_has_a_tree_is_told(self):
        self.predictor.on_snapshot(page_tree(1))
        self.hear(key(20, undelivered=True))
        self.assertEqual((self.predictor.finish()['keys'], self.lost()), (1, []))


class TwoPagesAtOneAddress(Predicting):
    """Two tests of a run open the same page one after the other, and the first is closed before its tree is read."""
    def test_the_events_of_the_first_are_lost_and_are_not_told_to_the_second(self):
        self.hear(key(10, page=1), key(20, page=1))
        self.hear(key(100, page=2)); self.predictor.on_snapshot(page_tree(110, page=2))
        stats = self.predictor.finish()
        self.assertEqual(stats['keys'], 1)
        self.assertEqual([r['t'] for r in self.lost()], [10, 20])

    def test_the_load_of_the_second_is_not_dated_by_the_events_of_the_first(self):
        spoken = []
        self.predictor.speak = lambda cause, t, *a, **k: spoken.append((cause, t))
        self.hear(key(10, page=1), key(100, page=2))
        self.predictor.on_snapshot(page_tree(110, page=2))
        self.assertEqual(spoken[0], ('load', 99))


class TheKeyThatLeavesAPage(Predicting):
    """The Enter on a link: the page has its new address before there is a tree at or after the key."""
    def press_enter_then_read(self, after):
        self.predictor.on_snapshot(page_tree(1))
        self.hear(key(20, name='Enter'))
        self.predictor.on_snapshot(after)
        return self.predictor.finish()

    def test_it_is_told_when_the_address_changes_in_the_same_document(self):
        stats = self.press_enter_then_read(page_tree(30, url='http://x/?step=2'))
        self.assertEqual(stats['keys'], 1)
        self.assertEqual((stats['lostEvents'], self.lost()), (0, []))

    def test_it_is_told_when_another_document_loads(self):
        stats = self.press_enter_then_read(page_tree(30, url='http://x/next', root=7))
        self.assertEqual(stats['keys'], 1)
        self.assertEqual((stats['lostEvents'], self.lost()), (0, []))


def element(snap, name, backend):
    """The tree with a button of this name in it, the DOM node `backend`."""
    nodes = snap['nodes'] + [node(9, 'button', name, htmlTag='button', backendId=backend)]
    nodes[0] = dict(nodes[0], childrenIx=nodes[0]['childrenIx'] + [9])
    return dict(snap, nodes=nodes)


def focused(t, name, backend, url='http://x/', **extra): return focus(t, url=url, tag='button', names=[name], axName=name, axRole='button', backendNodeId=backend, **extra)


class APageThatMoves(Predicting):
    """A single-page app: its address changes and its document stays."""
    def setUp(self):
        super().setUp()
        self.spoken = []
        self.predictor.speak = self.say

    def say(self, cause, t, page, node, action, **_):
        """What `Predictor.speak` does for something it tells: the stand-in notes it and returns a record, as the real one does (what says nothing returns None)."""
        self.spoken.append((cause, t, node and node['name']))
        return {'kind': 'speech', 'cause': cause, 't': t}

    def moves(self): return [s for s in self.spoken if s[0] == 'focus']

    def see(self, t, url='http://x/', root=0, holding=(), page=1):
        snap = page_tree(t, page=page, url=url, root=root)
        for name, backend in holding: snap = element(snap, name, backend)
        self.predictor.on_snapshot(snap)

    def test_a_focus_is_not_given_up_while_the_tree_that_holds_its_element_is_still_being_read(self):
        self.see(1)
        self.hear(focused(20, 'Open', 40))
        main.idle(self.predictor, True, False, 10)      # long after the event would settle, with a read in hand
        self.see(30, holding=[('Open', 40)])
        stats = self.predictor.finish()
        self.assertEqual((len(self.moves()), stats['unresolvedFocus']), (1, 0))

    def test_a_focus_made_before_the_address_changed_is_told_from_the_tree_that_holds_its_element(self):
        self.see(1, holding=[('Open', 40)])
        self.hear(focused(20, 'Terms of use', 41, page=1))      # the router focused the new view, and has not yet said where it is
        self.see(30, url='http://x/terms', holding=[('Terms of use', 41)])
        stats = self.predictor.finish()
        self.assertEqual(self.moves(), [('focus', 20, 'Terms of use')])
        self.assertEqual(stats['focusEvents'], 1)
        self.assertEqual(stats['lostEvents'], 0)

    def test_a_focus_no_tree_holds_the_element_of_is_reported_lost_and_not_guessed(self):
        self.see(1, holding=[('Open', 40)])
        self.hear(focused(20, 'Gone', 41, page=1))
        self.see(30, url='http://x/terms', holding=[('Other', 42)])
        stats = self.predictor.finish()
        self.assertEqual(self.moves(), [])
        self.assertEqual(stats['lostEvents'], 1)

    def test_a_focus_on_an_element_of_the_tree_it_leaves_is_told_from_that_tree(self):
        self.see(1, holding=[('Open', 40)])
        self.hear(focused(20, 'Open', 40, page=1))
        self.see(30, url='http://x/next', root=7)
        self.assertEqual(self.moves(), [('focus', 20, 'Open')])
        self.assertEqual(self.predictor.finish()['lostEvents'], 0)

    def test_keys_made_at_addresses_no_tree_was_read_at_are_told(self):
        self.see(1, url='http://x/?q=')
        self.hear(*[key(10 + n, url=f'http://x/?q={"abc"[:n]}', page=1) for n in range(3)])
        self.see(30, url='http://x/?q=abc')
        stats = self.predictor.finish()
        self.assertEqual(stats['keys'], 3)
        self.assertEqual(stats['lostEvents'], 0)

    def test_keys_made_while_the_tree_of_a_later_address_was_being_read_are_told(self):
        """A tree is dated when its read began and has the address the page had when it ended (measured in Chromium: five of six keys typed into such a box fell between)."""
        self.see(1, url='http://x/?q=')
        self.hear(*[key(10 + n, url=f'http://x/?q={"abc"[:n]}', page=1) for n in range(3)])
        self.predictor.on_snapshot(dict(page_tree(9, url='http://x/?q=abc'), ms=5))
        stats = self.predictor.finish()
        self.assertEqual(stats['keys'], 3)
        self.assertEqual(stats['lostEvents'], 0)

    def test_keys_made_at_an_address_of_another_document_that_was_never_read_are_not(self):
        self.see(1)
        self.hear(key(10, url='http://x/unread', page=1))
        self.see(30, url='http://x/next', root=7)
        stats = self.predictor.finish()
        self.assertEqual(stats['keys'], 0)
        self.assertEqual(stats['lostEvents'], 1)

    def test_a_key_made_at_the_new_address_is_not_told_against_the_tree_of_the_old_one(self):
        self.see(1)
        self.hear(dict(key(20, url='http://x/terms', page=1), pageUrl='http://x/'))      # the browser had not yet said the address changed
        against = []
        self.predictor.on_key = lambda page, event: against.append(page.last['t'])
        self.see(30, url='http://x/terms')
        self.assertEqual(against, [30])


class SweepsAndTheTreeReader(Predicting):
    def with_a_sweep_waiting(self):
        self.predictor.on_snapshot(page_tree(1))
        self.predictor.end_state(self.predictor.pages[1], 'quiet')

    def test_no_sweep_starts_while_a_page_waits_for_its_tree(self):
        self.assertTrue(main.may_sweep(cdp_busy=False, awaiting_tree=False, held={}))
        for busy, awaiting, held in ((True, False, {}), (False, True, {}), (False, False, {2: None})):
            self.assertFalse(main.may_sweep(busy, awaiting, held), (busy, awaiting, held))

    def test_the_idle_runtime_puts_a_sweep_off_while_the_browser_is_busy_or_a_tree_is_awaited_and_runs_it_after(self):
        self.with_a_sweep_waiting()
        now = time.time()
        main.idle(self.predictor, True, {}, now)
        self.hear(key(now * 1000, url='http://y/'))
        main.idle(self.predictor, False, {}, now)
        self.assertEqual(self.walks, [])
        self.predictor.on_snapshot(page_tree(now * 1000 + 1, page=2, url='http://y/'))
        main.idle(self.predictor, False, {}, now)
        self.assertEqual(len(self.walks), 1)

    def test_a_tree_is_awaited_for_an_event_of_a_page_that_has_none(self):
        now = time.time()
        self.hear(key(now * 1000))
        self.assertTrue(self.predictor.awaiting_tree(now))

    def test_a_tree_is_not_awaited_for_an_event_dated_far_ahead_by_the_page_clock(self):
        now = time.time()
        self.hear(key(now * 1000 + 3_600_000))
        self.assertFalse(self.predictor.awaiting_tree(now))

    def test_a_tree_is_not_awaited_for_ever_nor_for_a_report_of_nothing(self):
        now = time.time()
        self.hear(report(now * 1000))
        self.assertFalse(self.predictor.awaiting_tree(now))
        self.hear(key(now * 1000))
        self.assertFalse(self.predictor.awaiting_tree(now + predictor_lost_events.AWAIT_TREE_MS / 1000 + 1))


class TheDrain(unittest.TestCase):
    def setUp(self):
        self.inbox = queue.Queue(); self.taken = []

    def take(self, *item): self.taken.append(item[:2])

    def test_it_waits_past_the_quiet_for_what_the_browser_still_has_to_give(self):
        busy = [True]
        def arrive(): self.inbox.put(('page', 'late', 0)); busy[0] = False
        threading.Timer(0.3, arrive).start()
        main.drain_inbox(self.inbox, self.take, lambda: busy[0], quiet=0.05, limit=5)
        self.assertEqual(self.taken, [('page', 'late')])

    def test_it_does_not_wait_past_the_limit_for_a_browser_that_stays_busy(self):
        started = time.time()
        main.drain_inbox(self.inbox, self.take, lambda: True, quiet=0.05, limit=0.3)
        self.assertLess(time.time() - started, 2)

    def test_it_stops_when_it_is_told_to(self):
        for body in ('one', 'two'): self.inbox.put(('cmd', body, 0))
        main.drain_inbox(self.inbox, lambda *item: self.take(*item) or False, lambda: False, quiet=0.05)
        self.assertEqual(self.taken, [('cmd', 'one')])

    def test_what_was_not_delivered_is_taken_after_what_was_and_is_marked(self):
        inbox = self.inbox
        class Cdp:
            def undelivered(self):
                inbox.put(('page', {'e': 'keydown', 'n': 1}, 0))      # handed on while the connection was being asked
                return [{'e': 'keydown', 'n': 2}]
        main.take_the_rest(inbox, self.take, Cdp())
        self.assertEqual(self.taken, [('page', {'e': 'keydown', 'n': 1}), ('page', {'e': 'keydown', 'n': 2, 'undelivered': True})])


if __name__ == '__main__': unittest.main()
