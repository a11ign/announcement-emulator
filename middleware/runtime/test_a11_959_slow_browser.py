"""A11-959: on a busy host the browser answers late, being busy reading the page's tree. A focus move goes on waiting while its page is read, to a limit; the listener keeps the elements of far more moves than it
did; and a `keyup` that a script dispatched is no key of the test's. The pages here are made up."""
import json, shutil, subprocess, threading, time, types, unittest

import cdp, main, resolution
from resolution import Resolution
import focus_tree
import page_script
from predictor import keys
from test_cdp import A_PAGE, reader

WAIT, LIMIT = Resolution.WAIT, Resolution.LIMIT


class HandClock:
    """The time and the timers `cdp` and `resolution` use, moved on by the test alone: how busy this host is changes nothing. A timer runs on the test's own thread, at its own second, as `passes` goes by it."""
    def __init__(self): self.now = 1000.0; self.timers = []

    def monotonic(self): return self.now

    def timer(self, seconds, then):
        made = types.SimpleNamespace(at=self.now + seconds, then=then, daemon=False)
        made.start = lambda: self.timers.append(made)
        made.cancel = lambda: self.timers.remove(made) if made in self.timers else None
        return made

    def passes(self, seconds):
        end = self.now + seconds
        while due := [t for t in self.timers if t.at <= end + 1e-9]:
            first = min(due, key=lambda t: t.at); self.timers.remove(first); self.now = max(self.now, first.at); first.then()
        self.now = end


class Except:
    """A module with some of its names replaced."""
    def __init__(self, module, **names): self.__dict__.update(names); self.module = module

    def __getattr__(self, name): return getattr(self.module, name)


class ABusyBrowser(unittest.TestCase):
    def setUp(self):
        self.c = reader(); self.c.target_of = {'s': 't'}; self.c.url_of = {'t': 'http://x/'}; self.told = []; self.told_at = []
        self.c.on_event = lambda event: (self.told.append(event), self.told_at.append(self.clock.now))
        self.clock = HandClock()
        for name, module in (('time', Except(time, monotonic=self.clock.monotonic)), ('threading', Except(threading, Timer=self.clock.timer))):
            for holder in (cdp, resolution): self.addCleanup(setattr, holder, name, getattr(holder, name)); setattr(holder, name, module)

    def focus(self, seq=1, session='s'):
        self.began = self.clock.now
        self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'executionContextId': 7, 'payload': json.dumps({'e': 'focusin', 'seq': seq, 'tag': 'a', 'names': ['Same name']})}})

    def answer(self, message, result): self.c._handle({'id': message['id'], 'result': result})

    def asked(self, method, saying=''):
        return [m for m in self.c.ws.sent if m['method'] == method and saying in json.dumps(m['params'])]

    def element(self, seq=1, root=None):
        self.answer(self.asked('Runtime.evaluate', f'__aeFocused.get({seq})')[0], {'result': {'objectId': f'obj-{seq}'}})
        self.answer(self.asked('Runtime.evaluate', f'__aeFocused.get({seq})')[1], {'result': {'objectId': root} if root else {}})

    def named(self, seq=1):
        self.answer(self.asked('DOM.describeNode', f'"obj-{seq}"')[0], {'node': {'backendNodeId': 40 + seq}})
        self.answer(self.asked('Accessibility.getPartialAXTree', f'"obj-{seq}"')[0], {'nodes': [{'backendDOMNodeId': 40 + seq, 'name': {'value': 'Same name'}, 'chromeRole': {'value': 110}}]})

    def read_begins(self): self.c.serving.add('s')

    def read_ends(self):
        """What `_page_trees` does as a read ends, by `_page_trees` itself."""
        self.c.serving.discard('s'); self.c.wanted['s'] = {'tick'}; self.c._serve = lambda session, why: 0; self.c.stopped = False
        self.c._page_trees('s')

    def until_told(self, count=1):
        self.clock.passes(LIMIT * 2)
        self.assertEqual(len(self.told), count)

    def told_after(self): return self.told_at[0] - self.began

    def test_an_answer_that_comes_after_the_wait_is_used_while_the_page_is_read(self):
        self.read_begins(); self.focus(); self.clock.passes(WAIT * 2)
        self.assertEqual(self.told, [])
        self.element(); self.named()
        self.assertEqual((self.told[0]['resolution'], self.told[0]['backendNodeId']), ('node', 41))

    def test_a_read_that_is_only_wanted_holds_the_move_too(self):
        self.c.wanted['s'] = {'tick'}; self.focus(); self.clock.passes(WAIT * 2)
        self.assertEqual(self.told, [])

    def test_with_no_read_the_move_ends_at_the_wait(self):
        self.focus(); self.until_told()
        self.assertEqual(self.told[0]['resolution'], 'timeout'); self.assertAlmostEqual(self.told_after(), WAIT)

    def test_a_move_queued_behind_moves_the_browser_is_still_answering_is_waited_for(self):
        """A11-1233: Tabs faster than the browser answers, and no read in flight when WAIT ends."""
        self.focus(1); self.focus(2)
        self.clock.passes(WAIT - 0.1); self.element(1); self.named(1); self.c.wanted.clear()      # the read the first move asked for has been made and is over
        self.clock.passes(0.2)
        self.assertEqual(len(self.told), 1)
        self.element(2); self.named(2)
        self.assertEqual([(e['resolution'], e['backendNodeId']) for e in self.told], [('node', 41), ('node', 42)])

    def test_a_move_whose_second_question_waits_behind_later_moves_is_waited_for(self):
        """The name and the node are asked once the element is answered, so they wait behind what later moves have asked by then."""
        for seq in (1, 2, 3): self.focus(seq); self.clock.passes(0.04)
        self.clock.passes(WAIT - 0.22)
        self.element(1); self.element(2); self.c.wanted.clear()
        self.clock.passes(0.3)
        self.assertEqual(self.told, [])
        self.named(1)
        self.assertEqual(self.told[0]['backendNodeId'], 41)

    def test_a_name_or_node_answered_late_holds_the_moves_queued_behind_it(self):
        self.focus(1); self.focus(2); self.element(1); self.c.wanted.clear()
        self.clock.passes(WAIT - 0.1)
        self.named(1); self.told.clear(); self.c.wanted.clear()      # the told move asks for a read, which would hold the next one by itself
        self.clock.passes(0.3)
        self.assertEqual(self.told, [])

    def test_an_error_is_not_the_browser_answering(self):
        """It can be the socket's own, as the browser goes."""
        self.focus(1); self.focus(2); self.element(1); self.c.wanted.clear()
        self.clock.passes(WAIT - 0.1)
        self.c._handle({'id': self.asked('DOM.describeNode', '"obj-1"')[0]['id'], 'error': {'message': 'Target closed'}})
        self.clock.passes(0.3)
        self.assertIn('timeout', [event.get('resolution') for event in self.told])

    def test_an_element_question_that_errs_is_not_the_browser_answering(self):
        self.focus(1); self.focus(2)
        self.clock.passes(WAIT - 0.1)
        self.c._handle({'id': self.asked('Runtime.evaluate', '__aeFocused.get(1)')[0]['id'], 'error': {'message': 'Target closed'}}); self.c.wanted.clear()
        self.clock.passes(0.3)
        self.assertEqual([event.get('resolution') for event in self.told], ['failed', 'timeout'])

    def test_a_queued_move_ends_one_wait_after_the_browser_last_answered(self):
        self.focus(1); self.focus(2); asked = self.began
        self.clock.passes(WAIT - 0.1); self.element(1); self.named(1); self.c.wanted.clear()      # the read the first move asked for has been made and is over
        self.until_told(2)
        self.assertEqual(self.told[1]['resolution'], 'timeout')
        self.assertAlmostEqual(self.told_at[1] - asked, WAIT - 0.1 + WAIT, places=6)

    def test_answers_for_another_page_hold_nothing(self):
        self.c.target_of['other'] = 'u'; self.c.url_of['u'] = 'http://y/'
        self.focus(1, session='other'); self.focus(2); asked = self.began
        self.clock.passes(WAIT - 0.1); self.element(1); self.named(1); self.c.wanted.clear()      # the read the first move asked for has been made and is over
        self.until_told(2)
        self.assertAlmostEqual(self.told_at[[e['seq'] for e in self.told].index(2)] - asked, WAIT, places=6)

    def test_a_read_of_another_page_holds_nothing(self):
        self.c.serving.add('other'); self.focus(); self.until_told()
        self.assertAlmostEqual(self.told_after(), WAIT)

    def test_the_move_is_waited_for_one_wait_more_after_the_read_ends(self):
        self.read_begins(); self.focus(); self.clock.passes(WAIT * 1.5); self.read_ends(); ended = self.clock.now
        self.until_told()
        self.assertEqual(self.told[0]['resolution'], 'timeout')
        self.assertAlmostEqual(self.told_at[0] - ended, WAIT)

    def test_the_limit_ends_a_move_whose_page_is_read_without_end(self):
        self.read_begins(); self.focus(); self.until_told()
        self.assertEqual(self.told[0]['resolution'], 'timeout')
        self.assertAlmostEqual(self.told_after(), LIMIT)

    def test_a_closed_page_ends_the_move_at_once(self):
        self.read_begins(); self.focus(); self.clock.passes(WAIT * 1.5); self.c._detached('s')
        self.assertEqual(self.told[0]['resolution'], 'closed')

    def test_a_move_from_a_frame_waits_for_the_reads_of_its_page(self):
        self.c.frames['f'] = {'page': 's', 'id': 'F', 'number': 1}; self.read_begins(); self.focus(session='f'); self.clock.passes(WAIT * 2)
        self.assertEqual(self.told, [])

    def test_a_move_that_waits_holds_back_the_events_of_its_page_and_of_no_other(self):
        self.c.target_of['other'] = 'u'; self.read_begins(); self.focus()
        for session, key in (('s', 'a'), ('other', 'b')): self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'payload': json.dumps({'e': 'keydown', 'key': key})}})
        self.assertEqual([e['key'] for e in self.told], ['b'])
        self.element(); self.named()
        self.assertEqual([e.get('key', e['e']) for e in self.told], ['b', 'focusin', 'a'])

    def test_a_hundred_moves_that_wait_at_once_all_find_their_element(self):
        self.read_begins()
        for seq in range(1, 101): self.focus(seq)
        self.clock.passes(WAIT * 2)
        for seq in range(1, 101): self.element(seq); self.named(seq)
        self.until_told(100)
        self.assertEqual([e['backendNodeId'] for e in self.told], list(range(41, 141)))

    def test_a_named_move_does_not_wait_for_a_focus_tree_that_would_come_too_late(self):
        self.read_begins(); self.focus(); self.element(root='menu'); self.named()
        self.until_told()
        self.assertEqual(self.told[0]['resolution'], 'node'); self.assertAlmostEqual(self.told_after(), WAIT)

    def test_a_move_named_after_the_wait_is_told_at_once_and_without_a_focus_tree(self):
        self.read_begins(); self.focus(); self.element(root='menu'); self.clock.passes(WAIT * 2); self.named()
        self.assertEqual(self.told[0]['resolution'], 'node'); self.assertNotIn('focusTree', self.told[0])

    def focus_tree_of_a_move_answered_after(self, seconds):
        captured, focus_tree.capture = focus_tree.capture, lambda *answers: {'found': True, 'nodes': []}
        self.addCleanup(setattr, focus_tree, 'capture', captured)
        self.read_begins(); self.focus(); self.element(root='menu'); self.clock.passes(seconds)
        self.answer(self.asked('Accessibility.queryAXTree')[0], {}); self.answer(self.asked('Accessibility.getPartialAXTree', '"menu"')[0], {}); self.answer(self.asked('DOM.describeNode', '"menu"')[0], {})
        self.named(); self.until_told()
        return self.told[0].get('focusTree')

    def test_a_focus_tree_answered_within_the_wait_is_added_and_a_later_one_is_not(self):
        self.assertEqual(self.focus_tree_of_a_move_answered_after(0), {'found': True, 'nodes': []})
        self.told.clear(); self.c.ws.sent.clear()
        self.assertIsNone(self.focus_tree_of_a_move_answered_after(WAIT * 2))


# The page script's notes for a `keyup`, on the stand-in page of test_cdp. The argument is which of the two are dispatched, in order and in one turn: `true` for the browser's own.
KEYUPS = A_PAGE + r"""
setTimeout(() => {
  told.length = 0;
  for (const isTrusted of JSON.parse(process.argv[2])) for (const handler of handlers.keyup) handler({isTrusted});
  setTimeout(() => console.log(JSON.stringify(told.filter(note => note.e === 'tick').map(note => note.why))), 80);
}, 80);
"""

# 100 elements take the focus, one after another, and none is asked about yet.
FOCUSES = A_PAGE + r"""
for (let i = 0; i < 100; i++) { const link = element('a', {id: 'l' + i}); for (const handler of handlers.focusin) handler({isTrusted: true, target: link, composedPath: () => [link]}); }
console.log(JSON.stringify([window.__aeFocused.size, window.__aeFocused.get(1).id]));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class ThePageScript(unittest.TestCase):
    def run_page(self, script, *args):
        out = subprocess.run(['node', '-e', script, page_script.LISTENER, *args], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def ticks(self, *trusted): return self.run_page(KEYUPS, json.dumps(trusted))

    def test_a_keyup_a_script_dispatched_is_noted_under_its_own_reason(self):
        self.assertEqual(self.ticks(False), ['scripted-key'])

    def test_the_browser_s_keyup_is_noted_as_a_keyup(self):
        self.assertEqual(self.ticks(True), ['keyup'])

    def test_a_scripted_keyup_does_not_take_the_place_of_a_keyup_that_waits(self):
        self.assertEqual(self.ticks(False, True, False), ['scripted-key', 'keyup'])

    def test_the_elements_of_a_hundred_moves_are_all_still_kept(self):
        self.assertEqual(self.run_page(FOCUSES), [100, 'l0'])


class TheDrainAtTheEnd(unittest.TestCase):
    def test_a_drain_outlasts_the_longest_wait_for_a_move(self):
        self.assertGreater(main.DRAIN_LIMIT, Resolution.LIMIT)


class AScriptedKeyAndTheTree(unittest.TestCase):
    def test_a_load_read_for_a_scripted_key_is_not_read_for_a_key(self):
        self.assertFalse(keys.read_for_a_key({'why': ['scripted-key']}))
        self.assertTrue(keys.read_for_a_key({'why': ['keyup']}))


if __name__ == '__main__': unittest.main()
