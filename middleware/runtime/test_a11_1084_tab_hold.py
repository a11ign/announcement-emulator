"""A11-1084: a held Tab is let go once, when both the page's pause and the predictor's answer are in (tab_hold.py)."""
import threading, unittest

from frame_tree import namespaced
from predictor.answers import Answers
from tab_hold import LISTENER_FUNCTION, TabHolds


class Browser(TabHolds):
    """A `TabHolds` whose commands are kept, and answered with `answers` by method."""
    def __init__(self, answers=None):
        self.holds, self.hold_count, self.holding, self.sent, self.failed, self.told = {}, 0, threading.Lock(), [], [], []
        self.on_followed = self.told.append
        self.answers = answers or {}
        self.on_hold_failed = self.failed.append

    def _send(self, method, params, session): self.sent.append((method, params, session))

    def _post(self, method, params, session, then):
        self.sent.append((method, params, session))
        then(self.answers.get(method, {'result': {'object': {'objectId': 'obj'}}}))

    def methods(self): return [method for method, _, _ in self.sent]


def pause(function=LISTENER_FUNCTION): return {'callFrames': [{'functionName': function, 'callFrameId': 'frame'}]}


class HeldTabs(unittest.TestCase):
    def test_the_element_is_handed_over_and_the_page_resumed_whichever_comes_first(self):
        for pause_first in (True, False):
            with self.subTest(pause_first=pause_first):
                browser = Browser()
                number = browser._new_hold('s')
                steps = [lambda: browser._paused('s', pause()), lambda: browser.decide(number, 7)]
                for step in steps if pause_first else steps[::-1]: step()
                self.assertEqual(browser.methods(), ['DOM.resolveNode', 'Runtime.callFunctionOn', 'Debugger.resume'])
                self.assertEqual(browser.sent[0][1], {'backendNodeId': 7})

    def test_the_move_is_told_once_it_is_made_and_not_where_it_fails(self):
        for answers, told in (({}, ['moved']), ({'DOM.resolveNode': {'error': {'message': 'No node'}}}, [])):
            with self.subTest(answers=answers):
                browser = Browser(answers)
                number = browser._new_hold('s')
                browser.decide(number, 7, 'moved')
                self.assertEqual(browser.told, [])
                browser._paused('s', pause())
                self.assertEqual(browser.told, told)

    def test_an_element_of_a_frame_is_asked_of_its_frame_by_its_own_number(self):
        browser = Browser()
        number = browser._new_hold('frame', 2)
        browser._paused('frame', pause()); browser.decide(number, namespaced(7, 2))
        self.assertEqual(browser.sent[0][1], {'backendNodeId': 7})

    def test_an_element_of_another_process_than_the_keys_is_not_looked_up_by_its_number(self):
        for key_in, element in ((2, 7), (0, namespaced(7, 2))):
            with self.subTest(key_in=key_in):
                browser = Browser()
                number = browser._new_hold('s', key_in)
                browser._paused('s', pause()); browser.decide(number, element, 'moved')
                self.assertEqual((browser.methods(), browser.told), (['Debugger.resume'], []))
                self.assertIn('another process', browser.failed[0])

    def test_a_tab_nvda_sends_on_is_only_resumed(self):
        browser = Browser()
        number = browser._new_hold('s')
        browser._paused('s', pause()); browser.decide(number, None)
        self.assertEqual(browser.methods(), ['Debugger.resume'])

    def test_the_first_answer_is_the_one(self):
        browser = Browser()
        number = browser._new_hold('s')
        browser.decide(number, 7); browser.decide(number, None); browser._paused('s', pause())
        self.assertEqual(browser.sent[0][1], {'backendNodeId': 7})

    def test_a_debugger_statement_of_the_pages_own_is_resumed_at_once(self):
        browser = Browser()
        number = browser._new_hold('s')
        browser._paused('s', pause('onClick'))
        self.assertEqual(browser.methods(), ['Debugger.resume'])
        browser.holds[number].timer.cancel()

    def test_an_element_that_cannot_be_had_lets_the_page_go_and_says_so(self):
        for method in ('DOM.resolveNode', 'Runtime.callFunctionOn'):
            with self.subTest(method=method):
                browser = Browser({method: {'error': {'message': 'No node'}}})
                number = browser._new_hold('s')
                browser._paused('s', pause()); browser.decide(number, 7)
                self.assertEqual(browser.methods()[-1], 'Debugger.resume')
                self.assertIn('No node', browser.failed[0])

    def test_the_guard_lets_a_page_go_that_got_no_answer(self):
        browser = Browser()
        number = browser._new_hold('s')
        browser._paused('s', pause())
        browser.holds[number].timer.cancel()
        browser._give_up_hold(number)
        self.assertEqual(browser.methods(), ['Debugger.resume'])
        self.assertEqual(len(browser.failed), 1)
        browser.decide(number, 7)      # an answer that comes late moves nothing
        self.assertEqual(browser.methods(), ['Debugger.resume'])


class AHeldKeyThatCannotBeHeard(unittest.TestCase):
    def test_it_is_let_go_all_the_same(self):
        predictor, released = Answers(), []
        def fails(page, event): raise ValueError('a tree NVDA was not made for')
        predictor.hear_key, predictor.release_tab = fails, lambda hold, backend: released.append((hold, backend))
        with self.assertRaises(ValueError): predictor.on_key(None, {'held': True, 'hold': 4})
        self.assertEqual(released, [(4, None)])


if __name__ == '__main__': unittest.main()
