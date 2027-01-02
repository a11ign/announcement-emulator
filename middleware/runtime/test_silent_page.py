"""A page that begins to navigate while its listener is being put in (A11-807). The messages are those of five silent loads of a development page: the navigation ends the `Runtime.evaluate` of LISTENER with an error, and
`addScriptToEvaluateOnNewDocument` is answered after the new document is made, so that document has no listener unless the script is run again."""
import contextlib, io, unittest

import frame_listening
import page_script
from devtools import BROWSER_GONE, PAGE_CLOSED
from test_cdp import reader

NAVIGATED = 'Inspected target navigated or closed'


def attached():
    c = reader(); c.browser = '160.0.8195.19'; c.installed = set(); c.on_attach = lambda target, browser: None
    c._install('s', 't')
    return c


def listens(c): return [m for m in c.ws.sent if m['method'] == 'Runtime.evaluate' and m['params']['expression'] == page_script.LISTENER]


def answer(c, message, error=None):
    c._handle({'id': message['id'], 'sessionId': message['sessionId'], **({'error': {'code': -32000, 'message': error}} if error else {'result': {'result': {'type': 'undefined'}}})})


class ListenerAcrossANavigation(unittest.TestCase):
    def test_the_listener_is_run_again_when_a_navigation_ended_it(self):
        c = attached()
        answer(c, listens(c)[0], NAVIGATED)
        self.assertEqual([m['sessionId'] for m in listens(c)], ['s', 's'])
        answer(c, listens(c)[1])
        self.assertEqual(len(listens(c)), 2)

    def test_a_listener_that_ran_is_told_of_without_an_error(self):
        c, said = attached(), io.StringIO()
        with contextlib.redirect_stderr(said): answer(c, listens(c)[0])
        self.assertEqual(said.getvalue(), '')

    def test_a_listener_that_ran_is_told_of_where_that_is_asked_for(self):
        c = attached(); c.target_of, c.page_numbers, told = {'s': 't'}, {}, []
        c.on_listening = lambda target, number: told.append(target)
        answer(c, listens(c)[0])
        self.assertEqual(told, ['t'])

    def test_a_listener_that_ran_is_not_run_again(self):
        c = attached()
        answer(c, listens(c)[0])
        self.assertEqual(len(listens(c)), 1)

    def test_the_listener_of_a_frame_is_run_again_too(self):
        c = attached()
        c._install_frame('f', 's', 'frame-1')
        answer(c, listens(c)[1], NAVIGATED)
        self.assertEqual([m['sessionId'] for m in listens(c)], ['s', 'f', 'f'])

    def test_a_page_or_a_browser_that_has_gone_is_not_asked_again(self):
        for error in (PAGE_CLOSED, BROWSER_GONE):
            c = attached()
            answer(c, listens(c)[0], error)
            self.assertEqual(len(listens(c)), 1, error)

    def test_a_target_that_is_replaced_every_time_is_given_up_after_a_few_tries_and_said_so(self):
        c = attached()
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            for n in range(frame_listening.LISTEN_TRIES): answer(c, listens(c)[n], NAVIGATED)
        self.assertEqual(len(listens(c)), frame_listening.LISTEN_TRIES)
        self.assertIn('could not be listened on', said.getvalue())


if __name__ == '__main__': unittest.main()
