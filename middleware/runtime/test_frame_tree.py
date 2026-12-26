"""A11-742, step 3: the tree of a frame of another site, spliced under the page's `Iframe` node, and the way cdp.py holds a frame's session as its page's.

The recorded pair (`fixtures/late-dialog/page-and-frame.json.gz`) is what cdp.py read of sample-suite/pages/late-dialog/frame-overlay.html, a page of 51 nodes whose last is the `iframe` of another site, and of the signup
dialog in that frame (13 nodes, the focus on its Join button), under `--site-per-process` (the `site-isolation` project). `owner` is the DOM node of the `iframe` element."""
import copy, gzip, json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame_tree
from resolution import Resolution
from predictor import matching
from test_cdp import reader

with gzip.open(os.path.join(HERE, 'fixtures', 'late-dialog', 'page-and-frame.json.gz'), 'rt') as f: PAIR = json.load(f)


def spliced(): return frame_tree.splice(copy.deepcopy(PAIR['page']), copy.deepcopy(PAIR['frame']), PAIR['owner'], PAIR['number'])


def small(names, owner_at=None, focus=-1):
    """A page of a root and the nodes in `names` (children of the root), the one at `owner_at` an iframe of DOM node 900."""
    nodes = [{'ix': 0, 'depth': 0, 'uid': 0, 'role': 'rootWebArea', 'backendId': 1, 'state': {}, 'childrenIx': list(range(1, len(names) + 1))}]
    for i, name in enumerate(names, 1):
        nodes.append({'ix': i, 'depth': 1, 'uid': i, 'role': 'iframe' if i - 1 == owner_at else 'link', 'name': name, 'backendId': 900 if i - 1 == owner_at else 100 + i, 'state': {'focused': True} if i == focus else {}, 'indexInParent': i - 1, 'children': []})
    return {'nodes': nodes, 'focusIx': focus}


class TheNamespace(unittest.TestCase):
    def test_a_frames_numbers_are_the_frames_number_times_two_to_the_fortieth_above_its_own(self):
        self.assertEqual(frame_tree.FRAME_BASE, 2 ** 40)
        self.assertEqual([frame_tree.namespaced(7, n) for n in (1, 2, 3)], [1099511627783, 2199023255559, 3298534883335])
        self.assertEqual(len({frame_tree.namespaced(b, n) for b in range(1, 50) for n in (1, 2, 3)}), 147)      # no two frames' elements, and no frame's and the page's, are one number


class TheSplice(unittest.TestCase):
    def test_the_frames_document_is_the_child_of_the_iframe_node_and_its_dialog_is_below_it(self):
        tree = spliced(); nodes = tree['nodes']
        owner = nodes[50]
        self.assertEqual((owner['role'], owner['childrenIx']), ('iframe', [51]))
        self.assertEqual([(n['role'], n['depth']) for n in nodes[51:54]], [('rootWebArea', 2), ('dialog', 3), ('paragraph', 4)])
        self.assertEqual(nodes[52]['name'], 'Sign up for texts')
        self.assertEqual([n['ix'] for n in nodes], list(range(len(nodes))))      # every place is the node's place in the list
        self.assertEqual(len(nodes), 51 + 13)

    def test_the_focus_is_the_frames_join_button_and_its_dom_node_is_the_frames_own_number_of_it(self):
        tree = spliced(); focus = tree['nodes'][tree['focusIx']]
        self.assertEqual((focus['role'], focus['name']), ('button', 'Join'))      # the recording was read as the frame's third stop was made
        self.assertEqual(PAIR['number'], 1)
        self.assertEqual(focus['backendId'], 1099511627780)      # 4 + 1 * 2**40, written out: not computed by the code under test      # the frame's element 4: the page's own element 4 is its document
        self.assertEqual(tree['nodes'][tree['focusIx']]['uid'], PAIR['frame']['nodes'][PAIR['frame']['focusIx']]['uid'] + 1099511627776)
        self.assertEqual(len({n['uid'] for n in tree['nodes']}), len(tree['nodes']))      # no two nodes of the tree are the same node

    def test_the_page_before_the_frame_is_what_it_was_and_the_children_of_each_node_are_nodes_that_name_it_as_their_depth_says(self):
        tree = spliced(); page = PAIR['page']['nodes']
        self.assertEqual([n for n in tree['nodes'][:50]], page[:50])
        by_ix = {n['ix']: n for n in tree['nodes']}
        for n in tree['nodes']:
            for c in n.get('childrenIx', []): self.assertEqual(by_ix[c]['depth'], n['depth'] + 1)

    def test_the_tree_it_was_given_is_not_changed(self):
        page, frame = copy.deepcopy(PAIR['page']), copy.deepcopy(PAIR['frame'])
        frame_tree.splice(page, frame, PAIR['owner'], PAIR['number'])
        self.assertEqual((page, frame), (PAIR['page'], PAIR['frame']))      # a reader keeps its node lists from one read to the next

    def test_what_comes_after_the_iframe_moves_by_the_frames_nodes_and_what_names_a_node_follows_it(self):
        page = small(['Before', 'Frame', 'After'], owner_at=1, focus=1)
        page['nodes'][3]['labelledByIx'] = [1]; page['nodes'][1]['labelForIx'] = [3]; page['nodes'][0]['childrenIx'] = [1, 2, 3]
        frame = small(['Inside'], focus=1); frame['nodes'][0]['role'] = 'rootWebArea'
        tree = frame_tree.splice(page, frame, 900, 2)
        self.assertEqual([(n['ix'], n.get('name')) for n in tree['nodes']], [(0, None), (1, 'Before'), (2, 'Frame'), (3, None), (4, 'Inside'), (5, 'After')])
        self.assertEqual(tree['nodes'][0]['childrenIx'], [1, 2, 5])
        self.assertEqual(tree['nodes'][2]['childrenIx'], [3])
        self.assertEqual((tree['nodes'][5]['labelledByIx'], tree['nodes'][1]['labelForIx']), ([1], [5]))
        self.assertEqual(tree['focusIx'], 4)
        self.assertNotIn('focused', tree['nodes'][2]['state'])      # the focus is in the frame, not on its element

    def test_a_page_whose_focus_is_after_the_iframe_keeps_it_there_when_the_frame_has_none(self):
        page = small(['Frame', 'After'], owner_at=0, focus=2)
        tree = frame_tree.splice(page, small(['Inside']), 900, 1)
        self.assertEqual(tree['nodes'][tree['focusIx']]['name'], 'After')

    def test_a_page_with_no_such_element_or_one_that_already_has_children_is_not_spliced(self):
        self.assertIsNone(frame_tree.splice(small(['A']), small(['Inside']), 900, 1))
        held = small(['Frame'], owner_at=0); held['nodes'][1]['childrenIx'] = [2]
        self.assertIsNone(frame_tree.splice(held, small(['Inside']), 900, 1))
        self.assertIsNone(frame_tree.splice(small(['Frame'], owner_at=0), {'nodes': [], 'focusIx': -1}, 900, 1))


class TheFirstStopInsideTheDialog(unittest.TestCase):
    def test_a_focus_move_in_the_frame_is_matched_to_the_node_by_the_frames_number_of_the_element(self):
        tree = spliced()
        event = {'e': 'focusin', 'tag': 'input', 'backendNodeId': 1099511627777, 'axName': 'Phone number', 'axRole': 'textField'}
        node = matching.match_focus(tree, event)
        self.assertEqual((node['role'], node['name']), ('textField', 'Phone number'))

    def test_the_same_number_in_the_page_is_not_taken_for_the_frames_element(self):
        tree = spliced()
        page_own = next(n for n in tree['nodes'] if n.get('backendId') == 1 or n.get('backendId') == 4)
        self.assertNotEqual(page_own['role'], 'textField')
        self.assertNotEqual(matching.match_focus(tree, {'e': 'focusin', 'tag': 'input', 'backendNodeId': 1}), tree['nodes'][tree['focusIx']])


class TheFramesSession(unittest.TestCase):
    def cdp_with_a_frame(self):
        c = reader(); c.target_of = {'page-session': 'page-target'}
        c._send = lambda method, params=None, session=None: self.sent.append((method, session))
        return c

    def setUp(self): self.sent = []

    def test_a_frame_of_another_site_is_given_the_listener_and_let_go(self):
        c = self.cdp_with_a_frame()
        c._handle({'method': 'Target.attachedToTarget', 'sessionId': 'page-session', 'params': {'sessionId': 'frame-session', 'waitingForDebugger': True, 'targetInfo': {'type': 'iframe', 'targetId': 'frame-1', 'url': 'http://localhost/'}}})
        self.assertEqual(c.frames, {'frame-session': {'page': 'page-session', 'id': 'frame-1', 'number': 1}})
        methods = [m for m, s in self.sent if s == 'frame-session']
        self.assertIn('Page.addScriptToEvaluateOnNewDocument', methods)
        self.assertEqual(methods[-1], 'Runtime.runIfWaitingForDebugger')      # held until its listener is in

    def test_a_frame_of_a_page_that_is_not_read_is_let_go_and_given_nothing(self):
        c = self.cdp_with_a_frame()
        c._handle({'method': 'Target.attachedToTarget', 'sessionId': 'another-session', 'params': {'sessionId': 'frame-session', 'waitingForDebugger': True, 'targetInfo': {'type': 'iframe', 'targetId': 'frame-1'}}})
        self.assertEqual(c.frames, {})
        self.assertEqual(self.sent, [('Runtime.runIfWaitingForDebugger', 'frame-session')])

    def test_a_page_asks_the_browser_for_the_frames_it_holds(self):
        c = reader(); c.installed = set(); c.on_attach = lambda t, b: None; c.browser = None; c._send = lambda method, params=None, session=None: self.sent.append((method, params, session))
        c._install('page-session', 'page-target')
        self.assertIn(('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True}, 'page-session'), self.sent)

    def test_what_a_frame_wants_is_wanted_of_its_page_and_the_frame_that_has_the_focus_is_the_one_that_told_of_it_last(self):
        c = self.cdp_with_a_frame(); c.frames = {'frame-session': {'page': 'page-session', 'id': 'frame-1', 'number': 1}}
        c._want('frame-session', 'mutation')
        self.assertEqual(c.wanted, {'page-session': {'mutation'}})
        c._note_focus('page-session', 'frame-session', {'e': 'focusin', 'tag': 'input'})
        self.assertEqual(c.focus_frame, {'page-session': 'frame-session'})
        c._note_focus('page-session', None, {'e': 'focusin', 'tag': 'iframe'})      # the element that holds the frame: the focus is still in it
        self.assertEqual(c.focus_frame, {'page-session': 'frame-session'})
        c._note_focus('page-session', None, {'e': 'focusin', 'tag': 'a'})      # an element of the page's own
        self.assertEqual(c.focus_frame, {})

    def test_a_frame_that_is_gone_holds_the_focus_no_more(self):
        c = self.cdp_with_a_frame(); c.frames = {'frame-session': {'page': 'page-session', 'id': 'frame-1', 'number': 1}}; c.focus_frame = {'page-session': 'frame-session'}; c.url_of = {}; c._fail_session = lambda s: None
        c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 'frame-session'}})
        self.assertEqual((c.frames, c.focus_frame), ({}, {}))

    def test_the_tree_of_the_frame_that_has_the_focus_is_spliced_in_and_a_frame_that_cannot_be_read_leaves_the_pages_tree_as_it_was(self):
        c = self.cdp_with_a_frame(); c.frames = {'frame-session': {'page': 'page-session', 'id': 'frame-1', 'number': PAIR['number']}}; c.focus_frame = {'page-session': 'frame-session'}
        import axtree, page_raw
        real = (page_raw.fetch, axtree.Converter.convert)
        page_raw.fetch = lambda call: {}; axtree.Converter.convert = lambda self, raw: copy.deepcopy(PAIR['frame'])
        self.addCleanup(lambda: (setattr(page_raw, 'fetch', real[0]), setattr(axtree.Converter, 'convert', real[1])))
        c.call_many = lambda commands, session: [{'backendNodeId': PAIR['owner']}]
        cost = {}
        tree = c._read_frame('page-session', copy.deepcopy(PAIR['page']), cost)
        self.assertEqual((len(tree['nodes']), cost['frameNodes']), (64, 13))
        def unreadable(commands, session): raise TimeoutError('the frame did not answer')
        c.call_many = unreadable
        self.assertEqual(c._read_frame('page-session', copy.deepcopy(PAIR['page']), {}), PAIR['page'])
        c.focus_frame = {}
        self.assertEqual(c._read_frame('page-session', copy.deepcopy(PAIR['page']), {}), PAIR['page'])      # no frame has the focus: nothing is read of one


class TheResolutionOfAFramesElement(unittest.TestCase):
    def test_its_dom_node_is_the_frames_number_of_it_and_it_is_not_one_the_pages_reader_reads_again(self):
        c = reader(); c.frames = {'frame-session': {'page': 'page-session', 'id': 'f', 'number': 3}}
        r = Resolution(c, 'frame-session', {'e': 'focusin', 'seq': 1}, {'ready': False, 'event': {}})
        said = r.of_frame({'backendNodeId': 7, 'axName': 'Phone number'})
        self.assertEqual(said, {'backendNodeId': 3298534883335, 'axName': 'Phone number'})      # 7 + 3 * 2**40
        page = Resolution(c, 'page-session', {'e': 'focusin', 'seq': 1}, {'ready': False, 'event': {}})
        self.assertEqual(page.of_frame({'backendNodeId': 7}), {'backendNodeId': 7})


if __name__ == '__main__': unittest.main()
