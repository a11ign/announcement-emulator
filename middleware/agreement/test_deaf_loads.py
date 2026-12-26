"""How `deaf_loads.py` names a load, what it counts of one, and what its log keeps, on made-up messages (A11-853)."""
import contextlib, io, json, pathlib, shutil, subprocess, tempfile, unittest
from unittest import mock

import deaf_loads

SECRET = 'what the page says'


def attached(session, target, url='http://192.0.2.1:18506/'):
    return {'method': 'Target.attachedToTarget', 'params': {'sessionId': session, 'targetInfo': {'targetId': target, 'type': 'page', 'attached': True, 'title': SECRET, 'url': url}, 'waitingForDebugger': True}}


class Naming(unittest.TestCase):
    def test_a_load_is_named_by_its_keys_and_trees(self):
        self.assertEqual([deaf_loads.name_of(keys, trees) for keys, trees in ((1, 1), (0, 0), (0, 2), (1, 0))], ['whole', 'deaf', 'unheard', 'treeless'])

    def test_what_the_page_before_says_late_is_not_counted(self):
        load = deaf_loads.Load()
        load.received(attached('s2', 't2'))
        load.keys.append(1); load.trees.append(1); load.failed_reads.append((1, 'RuntimeError'))
        load.received({'method': 'Accessibility.loadComplete', 'sessionId': 's1', 'params': {}})
        self.assertEqual(load.heard({2}), {'name': 'deaf', 'keys': 0, 'trees': 0, 'failedReads': [], 'emptyReads': 0, 'loadComplete': False})

    def test_what_the_page_says_is_counted(self):
        load = deaf_loads.Load()
        load.received(attached('s2', 't2'))
        load.keys.append(2); load.trees.append(2); load.failed_reads.append((2, 'RuntimeError')); load.empty_reads.append('t2')
        load.received({'method': 'Accessibility.loadComplete', 'sessionId': 's2', 'params': {}})
        self.assertEqual(load.heard({2}), {'name': 'whole', 'keys': 1, 'trees': 1, 'failedReads': ['RuntimeError'], 'emptyReads': 1, 'loadComplete': True})


class Log(unittest.TestCase):
    def test_a_log_holds_no_page_text(self):
        load = deaf_loads.Load()
        for message in (
            attached('s', 't', f'http://192.0.2.1:18506/{SECRET}'),
            {'method': 'Target.targetInfoChanged', 'params': {'targetInfo': {'targetId': 't', 'type': 'page', 'title': SECRET, 'url': f'http://192.0.2.1:18506/{SECRET}'}}},
            {'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'names': [SECRET], 'url': SECRET, 'doc': 'd'})}},
            {'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': SECRET})}},
            {'method': 'Accessibility.nodesUpdated', 'sessionId': 's', 'params': {'nodes': [{'name': {'value': SECRET}}]}},
            {'method': 'Page.javascriptDialogOpening', 'sessionId': 's', 'params': {'message': SECRET}},
        ): load.received(message)
        load.sends(7, 'Runtime.evaluate', {'expression': deaf_loads.page_script.LISTENER}, 's')
        load.received({'id': 7, 'sessionId': 's', 'result': {'result': {'value': SECRET}, 'exceptionDetails': {'text': SECRET}}})
        kept = json.dumps(load.messages)
        self.assertNotIn(SECRET, kept)
        self.assertNotIn('192.0.2.1', kept)
        self.assertEqual(len(load.messages), 8)

    def test_an_install_command_is_kept_with_its_answer_and_no_other_command_is(self):
        load = deaf_loads.Load()
        load.received(attached('s', 't'))
        load.sends(1, 'Page.enable', {}, 's'); load.sends(2, 'Accessibility.getFullAXTree', {}, 's'); load.sends(3, 'Runtime.evaluate', {'expression': '1'}, 's')
        for ident in (1, 2, 3): load.received({'id': ident, 'sessionId': 's', 'error': {'message': 'Inspected target navigated or closed'}})
        self.assertEqual([(m.get('sent'), m.get('answers'), m.get('error')) for m in load.messages[1:]], [('Page.enable', None, None), (None, 'Page.enable', 'Inspected target navigated or closed')])

    def test_the_log_keeps_the_sessions_of_the_target_messages(self):
        kept = deaf_loads.logged({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 's', 'targetId': 't'}})
        self.assertEqual(kept, {'method': 'Target.detachedFromTarget', 'targetId': 't', 'attachedSession': 's'})


class Sessions(unittest.TestCase):
    def test_a_target_message_before_the_attach_is_kept(self):
        load = deaf_loads.Load()
        load.received({'method': 'Target.targetCreated', 'params': {'targetInfo': {'targetId': 't', 'type': 'page', 'url': ''}}})
        self.assertEqual([m['method'] for m in load.messages], ['Target.targetCreated'])

    def test_the_messages_of_a_frame_of_the_page_are_kept_and_its_load_is_not_the_pages(self):
        load = deaf_loads.Load()
        load.received(attached('s', 't'))
        load.received({'method': 'Target.attachedToTarget', 'sessionId': 's', 'params': {'sessionId': 'f', 'targetInfo': {'targetId': 'u', 'type': 'iframe'}}})
        load.received({'method': 'Accessibility.loadComplete', 'sessionId': 'f', 'params': {}})
        self.assertEqual(load.messages[-1]['sessionId'], 'f')
        self.assertFalse(load.heard(set())['loadComplete'])

    def test_a_popup_is_not_the_page_of_the_load(self):
        load = deaf_loads.Load()
        load.received(attached('s', 't')); load.received(attached('p', 'popup'))
        self.assertEqual(load.targets, {'t'})


class FakeRuntime:
    """The runtime's side of a `Browser`: page 1 is the load's."""
    def __init__(self): self.generation = 1; self.thread = mock.Mock(is_alive=lambda: True)
    def pages_of(self, load): return {1}
    def busy(self): return False


def browser(ask):
    made = deaf_loads.Browser.__new__(deaf_loads.Browser)
    made.cdp = FakeRuntime(); made._ask = lambda command: ask(made.cdp, command)
    return made


class Loading(unittest.TestCase):
    def test_a_read_that_the_close_ends_is_counted(self):
        def ask(runtime, command):
            if command: runtime.load.keys.append(1); runtime.load.trees.append(1); return {'pressed': True}
            runtime.load.failed_reads.append((1, 'RuntimeError')); return {'closed': True}
        self.assertEqual(browser(ask).load('http://192.0.2.1:18506/')[0]['failedReads'], ['RuntimeError'])

    def test_a_page_that_did_not_load_keeps_its_messages(self):
        def ask(runtime, command):
            if command: runtime.load.received(attached('s', 't')); return {'error': 'HeldTooLong'}
            return {'closed': True}
        heard, messages = browser(ask).load('http://192.0.2.1:18506/')
        self.assertEqual((heard['name'], heard['error'], len(messages)), ('not loaded', 'HeldTooLong', 1))

    def test_a_runtime_that_lost_the_browser_is_not_a_deaf_page(self):
        for lose in (lambda runtime: setattr(runtime, 'generation', 2), lambda runtime: setattr(runtime, 'thread', mock.Mock(is_alive=lambda: False))):
            def ask(runtime, command):
                if command: lose(runtime)
                return {'error': 'Error'}
            with self.assertRaisesRegex(RuntimeError, 'lost the browser'): browser(ask).load('http://192.0.2.1:18506/')

    def test_a_browser_that_fails_makes_the_run_broken(self):
        run = deaf_loads.Run(['http://192.0.2.1:18506/'], 1, 3, 1, io.StringIO())
        with mock.patch.object(deaf_loads, 'Browser', side_effect=RuntimeError('no browser')), contextlib.redirect_stderr(io.StringIO()): run.read('nowhere')
        self.assertTrue(run.broken)


@unittest.skipUnless(shutil.which('node'), 'no node')
class Driver(unittest.TestCase):
    def test_a_page_that_is_never_let_go_is_given_up(self):
        fake = "const forever = () => new Promise(() => {}); exports.chromium = {launch: async () => ({version: () => '1', newContext: async () => ({newPage: forever, close: async () => {}}), close: async () => {}})};"
        with tempfile.TemporaryDirectory() as folder:
            package = pathlib.Path(folder, 'node_modules', '@playwright', 'test'); package.mkdir(parents=True); (package / 'index.js').write_text(fake)
            asked = '{"url": "http://192.0.2.1/"}\n{}\n'
            done = subprocess.run(['node', '-e', deaf_loads.DRIVER, folder, '0', '100'], input=asked, capture_output=True, text=True, timeout=20)
        self.assertEqual([json.loads(line) for line in done.stdout.splitlines()], [{'ready': '1'}, {'error': 'HeldTooLong'}, {'closed': True}])


if __name__ == '__main__': unittest.main()
