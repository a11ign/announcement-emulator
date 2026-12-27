"""A11-662: what a focus move carries when the browser is slow to answer: when each answer came (`resolveMs`), whether the page's tree was being read (`readInFlight`), the DOM node kept when only that answer came before the wait ended, and an event
that is not written to once it has been handed on."""
import importlib.util, json, os, tempfile, time, unittest

from resolution import Resolution
from test_cdp import reader


class Waiting(unittest.TestCase):
    def setUp(self):
        self.c = reader(); self.c.on_tree = lambda snap: None; self.c.target_of = {'s': 't'}; self.c.url_of = {'t': 'http://x/'}; self.told = []; self.c.on_event = self.told.append
        self.wait = Resolution.WAIT

    def tearDown(self): Resolution.WAIT = self.wait

    def focus(self):
        self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'executionContextId': 7, 'payload': json.dumps({'e': 'focusin', 'seq': 3, 'tag': 'a', 'names': ['Read more']})}})

    def answer(self, method, result=None):
        sent = next(m for m in self.c.ws.sent if m['method'] == method)
        self.c._handle({'id': sent['id'], 'result': result})

    def until_told(self):
        for _ in range(200):
            if self.told: return
            time.sleep(0.01)
        self.fail('the event was not told')

    def element(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})      # the element's answer (the menu root's, in the same order, is the next)

    def test_the_pages_reading_is_handed_on_after_the_move_it_is_of_and_asks_no_tree(self):
        self.focus()
        self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'reading', 'stop': 'd:3'})}})
        self.assertEqual(self.told, [], 'the move is still asking the browser which element it is')
        self.element(); self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'x'}, 'chromeRole': {'value': 110}}]})
        self.until_told()
        self.assertEqual([event['e'] for event in self.told], ['focusin', 'reading'])
        self.assertNotIn('reading', self.c.wanted.get('s', ()))

    def test_an_answered_move_says_when_each_answer_came_and_that_no_read_was_running(self):
        self.focus(); self.element()
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'x'}, 'chromeRole': {'value': 110}}]})
        self.until_told()
        said = self.told[0]
        self.assertEqual(said['readInFlight'], False)
        self.assertEqual(set(said['resolveMs']), {'element', 'node', 'ax'})
        self.assertTrue(all(isinstance(ms, float) and ms >= 0 for ms in said['resolveMs'].values()))

    def test_a_move_asked_while_the_page_is_read_says_so(self):
        self.c.serving.add('s'); self.focus()
        self.assertEqual(self.c.outbox[0]['event']['readInFlight'], True)

    def test_a_move_that_times_out_says_which_stages_had_answered(self):
        Resolution.WAIT = 0.05; self.focus(); self.element()
        self.until_told()
        self.assertEqual(list(self.told[0]['resolveMs']), ['element']); self.assertEqual(self.told[0]['resolution'], 'timeout')

    def test_a_node_that_came_before_the_wait_ended_is_kept_when_the_role_and_name_did_not(self):
        Resolution.WAIT = 0.05; self.focus(); self.element()
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.until_told()
        said = self.told[0]
        self.assertEqual((said['backendNodeId'], said['resolution']), (41, 'node')); self.assertNotIn('axName', said); self.assertEqual(list(said['resolveMs']), ['element', 'node'])

    def test_an_answer_that_comes_after_the_wait_does_not_write_to_the_event(self):
        Resolution.WAIT = 0.05; self.focus(); self.element(); self.until_told()
        before = json.dumps(self.told[0], sort_keys=True)
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'x'}, 'chromeRole': {'value': 110}}]})
        self.assertEqual(json.dumps(self.told[0], sort_keys=True), before); self.assertNotIn('backendNodeId', self.told[0])
        methods = [m['method'] for m in self.c.ws.sent]
        self.assertIn('Runtime.releaseObject', methods)      # the browser's element is let go all the same
        self.assertEqual(len(self.told), 1)

    def test_a_late_node_after_the_wait_does_not_change_a_move_told_as_it_was(self):
        Resolution.WAIT = 0.05; self.focus(); self.until_told()
        self.element(); self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.assertNotIn('backendNodeId', self.told[0]); self.assertEqual(self.told[0]['resolution'], 'timeout')

    def test_an_answer_the_converter_cannot_read_still_lets_the_element_go_and_tells_the_event(self):
        self.focus(); self.element()
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'ignored': True, 'ignoredReasons': [{}]}]})
        self.until_told()
        self.assertIn('Runtime.releaseObject', [m['method'] for m in self.c.ws.sent]); self.assertEqual(len(self.told), 1); self.assertIn('resolution', self.told[0])

    def test_a_browser_that_goes_while_the_element_is_let_go_leaves_the_move_closed_and_without_a_node(self):
        self.focus(); self.element()
        def gone(text): raise OSError('closed')
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.c.ws.send = gone
        self.answer('Accessibility.getPartialAXTree', {'nodes': []})
        self.until_told()
        self.assertEqual((self.told[0]['resolution'], 'backendNodeId' in self.told[0]), ('closed', False))


def counter():
    spec = importlib.util.spec_from_file_location('count_nodes', os.path.join(os.path.dirname(__file__), '..', 'results', 'heavy-page-nodes', 'count_nodes.py'))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


def recording(path, moves):
    with open(path, 'w') as out:
        out.write(json.dumps({'k': 'meta', 'v': 2}) + '\n'); out.write(json.dumps({'k': 'tick', 'arrived': 1}) + '\n')
        for move in moves: out.write(json.dumps({'k': 'page', 'arrived': 2, 'body': {'e': 'focusin', 'pageUrl': 'http://x/', **move}}) + '\n')
        out.write(json.dumps({'k': 'page', 'arrived': 3, 'body': {'e': 'keydown', 'pageUrl': 'http://x/'}}) + '\n')


class Counting(unittest.TestCase):
    def counted(self, moves):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'r.jsonl'); recording(path, moves)
            module = counter()
            with open(path) as handle: return module.count(module.focus_moves(handle))['http://x/']

    def test_moves_with_and_without_a_node_are_counted_by_how_the_browser_answered(self):
        said = self.counted([{'backendNodeId': 1, 'resolution': 'node'}, {'resolution': 'timeout', 'readInFlight': True, 'resolveMs': {'element': 4.0}}, {'resolution': 'timeout', 'readInFlight': False, 'resolveMs': {'element': 8.0, 'node': 20.0}}, {'resolution': 'no-element'}, {}])
        self.assertEqual((said['moves'], said['withNode']), (5, 1)); self.assertEqual(said['byResolution'], {'node': 1, 'timeout': 2, 'no-element': 1, 'none': 1})

    def test_the_moves_that_timed_out_say_whether_a_read_ran_and_which_stages_answered_when(self):
        lost = self.counted([{'resolution': 'timeout', 'readInFlight': True, 'resolveMs': {'element': 4.0}}, {'resolution': 'timeout', 'readInFlight': False, 'resolveMs': {'element': 8.0, 'node': 20.0}}])['timeout']
        self.assertEqual((lost['moves'], lost['readInFlight']), (2, 1)); self.assertEqual(lost['answered'], {'element': 2, 'node': 1}); self.assertEqual(lost['medianMs']['node'], 20.0)
        self.assertEqual(lost['p90Ms']['element'], 8.0)


if __name__ == '__main__': unittest.main()
