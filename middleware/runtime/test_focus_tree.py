"""A11-663: a link in a menu that the page draws only while the focus is in it. At rest the browser leaves such a link out of its tree (`ignored`, `notRendered`, a box of 0 by 0), and the trees the runtime reads come some time after a move, when the test
has tabbed on and the menu is shut again. `Resolution` (cdp.py) asks the browser for the part of its tree that holds the element as the `focusin` arrives, and carries it on the event (`focusTree`); `focus_tree.graft` places it in the tree that was in
force at the move, and `answer_focus` tells the move from that.

The shape of the answers is the browser's own (the sample-suite page `misses/focus-within-menu.html`, in a Chromium that had just Tabbed from `Records` to `Reading judgments`): ids are kept as it gave them."""
import json, os, sys, threading, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import focus_tree
from resolution import Resolution
from predictor import trees as predictor_trees
from predictor.predictor import Predictor
from test_cdp import first_sent, reader
from test_lost_events import Predicting, focus, page_tree
from test_node_loss import node
from test_replay import HAVE, replay

# The page: a nav (5) holding a list (6) of three items, the second (10) holding the link Records (11) and a sub-list (13) of four links, which is drawn only while the focus is in it (14 to 25).
LINKS = [('Reading judgments', 14), ('Advanced search', 17), ('Glossary', 20), ('Contact us', 23)]      # (name, the list item's DOM node: the link is the next, its text the one after)


CHROME_ROLE = {'none': 0, 'InlineTextBox': 101, 'link': 110, 'list': 111, 'listitem': 115, 'navigation': 130, 'RootWebArea': 144, 'StaticText': 158}      # the numbers the browser gives (roles.json)


def ax(identity, parent, backend, role, name='', kids=(), ignored=False):
    out = {'nodeId': str(identity), 'ignored': ignored, 'role': {'type': 'role', 'value': role}, 'chromeRole': {'type': 'internalRole', 'value': CHROME_ROLE[role]}, 'name': {'type': 'computedString', 'value': name}, 'properties': [], 'childIds': [str(k) for k in kids], 'backendDOMNodeId': backend}
    if parent is not None: out['parentId'] = str(parent)
    if role == 'link': out['properties'] = [{'name': 'focusable', 'value': {'type': 'booleanOrUndefined', 'value': True}}, {'name': 'url', 'value': {'type': 'string', 'value': 'http://x/#'}}]
    return out


def submenu_nodes():
    """What `queryAXTree` gives of the sub-list (13): the list, and for each link its item, the link, its text and the text's box."""
    nodes = [ax(13, 10, 13, 'list', kids=[i for _, i in LINKS])]
    for n, (name, item) in enumerate(LINKS):
        nodes += [ax(item, 13, item, 'listitem', kids=[item + 1]), ax(item + 1, item, item + 1, 'link', name, kids=[item + 2]), ax(item + 2, item + 1, item + 2, 'StaticText', name, kids=[-1000000004 - n]), ax(-1000000004 - n, item + 2, None, 'InlineTextBox', name)]
    return nodes


def above_the_submenu():
    """What `getPartialAXTree` with `fetchRelatives` gives of the sub-list: it, and the nodes above it up to the document."""
    return [ax(13, 10, 13, 'list', kids=[i for _, i in LINKS]), ax(10, 6, 10, 'listitem', kids=[11, 13]), ax(6, 5, 6, 'list', kids=[7, 10, 26]), ax(5, 4, 5, 'navigation', 'Main', kids=[6]),
            ax(4, 3, 4, 'none', kids=[5], ignored=True), ax(3, 2, 3, 'none', kids=[4], ignored=True), ax(2, None, 2, 'RootWebArea', 'Court records', kids=[3])]


def described():
    """What `describeNode` with `depth: -1` gives of the sub-list."""
    def element(backend, tag, children=(), **attributes): return {'backendNodeId': backend, 'nodeType': 1, 'nodeName': tag.upper(), 'attributes': [x for pair in attributes.items() for x in pair], 'children': list(children)}
    items = [element(item, 'li', [element(item + 1, 'a', [{'backendNodeId': item + 2, 'nodeType': 3, 'nodeName': '#text', 'nodeValue': name}], href='#')]) for name, item in LINKS]
    return {'node': element(13, 'ul', items)}


def captured(element=15, subtree=None, relatives=None):
    return focus_tree.capture(element, {'nodes': above_the_submenu()} if relatives is None else relatives, {'nodes': submenu_nodes()} if subtree is None else subtree, described())


def at_rest(t=1, ms=1, extra=()):
    """The tree of the page as it is when the menu is shut: the nav, its list, and the item that holds Records and no sub-list."""
    nodes = [node(0, 'rootWebArea', 'Court records', childrenIx=[1], docLoaded=True, docUrl='http://x/', backendId=2, depth=0),
             node(1, 'navigation', 'Main', childrenIx=[2], backendId=5, depth=1), node(2, 'list', '', childrenIx=[3, 5], backendId=6, depth=2, setSize=3),
             node(3, 'listItem', '', childrenIx=[4], backendId=10, depth=3, posInSet=2, setSize=3), node(4, 'link', 'Records', backendId=11, depth=4, state={'focusable': True}),
             node(5, 'listItem', '', childrenIx=[6], backendId=26, depth=3, posInSet=3, setSize=3), node(6, 'link', 'About', backendId=27, depth=4, state={'focusable': True}), *extra]
    return predictor_trees.index_children({'nodes': nodes, 'focusIx': 4, 'sel': {}, 'url': 'http://x/', 't': t, 'ms': ms, 'page': 1})


def focus_on_sub_link(t=100, **extra):
    return focus(t, backendNodeId=15, axName='Reading judgments', axRole='link', resolution='node', focusTree=captured(), **extra)


class WhatTheBrowserGives(unittest.TestCase):
    def test_the_chain_to_the_menu_root_and_its_subtree_are_taken_and_the_document_is_not(self):
        got = captured()
        self.assertEqual(got['ancestors'], [14, 13, 10, 6, 5, 4, 3, 2])
        self.assertEqual([(n['role'], n.get('name'), n['depth']) for n in got['nodes'][:6]], [('navigation', 'Main', 0), ('list', None, 1), ('listItem', None, 2), ('list', None, 3), ('listItem', None, 4), ('link', 'Reading judgments', 5)])
        self.assertEqual(sum(n['role'] == 'link' for n in got['nodes']), 4)

    def test_the_size_of_the_menu_is_the_browsers_and_a_node_above_it_says_nothing_of_its_own_set(self):
        got = captured(); by_backend = {n.get('backendId'): n for n in got['nodes']}
        self.assertEqual((by_backend[13]['setSize'], [by_backend[b].get('posInSet') for b in (14, 17, 20, 23)]), (4, [1, 2, 3, 4]))
        self.assertNotIn('setSize', by_backend[6]); self.assertNotIn('posInSet', by_backend[10])

    def test_nothing_is_taken_for_a_subtree_over_the_limit(self):
        many = {'nodes': [ax(100 + i, 13, 100 + i, 'listitem') for i in range(focus_tree.FOCUS_TREE_LIMIT + 1)]}
        self.assertIsNone(captured(subtree=many))

    def test_nothing_is_taken_where_the_browser_did_not_say_where_the_element_is(self):
        self.assertIsNone(captured(element=99))
        self.assertIsNone(captured(relatives={'nodes': []}, subtree={'nodes': [n for n in submenu_nodes() if n['nodeId'] != '15']}))
        self.assertIsNone(focus_tree.capture(15, {'nodes': above_the_submenu()}, {'nodes': submenu_nodes()}, {}))


class Grafting(unittest.TestCase):
    def setUp(self): self.event = focus_on_sub_link(); self.snap = at_rest()

    def grafted(self, snap=None, event=None): return focus_tree.graft(snap or self.snap, event or self.event)

    def test_the_nodes_below_the_nearest_held_ancestor_are_its_last_children(self):
        out = self.grafted(); item = out['_pos'][3]
        self.assertEqual([out['_pos'][i]['role'] for i in item['childrenIx']], ['link', 'list'])      # the link Records, then the sub-list
        self.assertEqual([n['name'] for n in out['nodes'] if n['role'] == 'link'], ['Records', 'Reading judgments', 'Advanced search', 'Glossary', 'Contact us', 'About'])
        self.assertEqual(predictor_trees.node_of_element(out, self.event)['name'], 'Reading judgments')

    def test_a_relation_between_the_focus_trees_nodes_names_their_places_in_the_new_tree(self):      # A11-844: the focus tree numbers its own nodes from 0, and those numbers are other nodes of the tree it is placed in
        nodes = self.event['focusTree']['nodes']
        link = next(n for n in nodes if n.get('name') == 'Reading judgments' and n['role'] == 'link')
        text = next(n for n in nodes if n['ix'] in link['childrenIx'])
        nav = nodes[0]      # held by the tree it is placed in, as its node 1
        for key in ('labelledByIx', 'detailsIx', 'labelForIx'): link[key] = [-1, nav['ix'], text['ix']]
        out = self.grafted()
        grafted = {n['backendId']: n for n in out['nodes'] if n.get('backendId') is not None}
        expected = [1, grafted[text['backendId']]['ix']]
        for key in ('labelledByIx', 'detailsIx', 'labelForIx'): self.assertEqual(grafted[link['backendId']][key], expected, key)

    def test_the_tree_it_was_made_from_is_not_changed(self):
        before = json.dumps(self.snap['nodes'], sort_keys=True); self.grafted()
        self.assertEqual(json.dumps(self.snap['nodes'], sort_keys=True), before); self.assertEqual(len(self.snap['nodes']), 7)

    def test_the_anchor_is_the_nearest_ancestor_the_tree_holds(self):
        far = at_rest(); far['nodes'][3] = dict(far['nodes'][3], backendId=-1); far = predictor_trees.index_children(far)      # the item is not in this tree: the list above it is
        out = self.grafted(far); self.assertEqual([out['_pos'][i]['role'] for i in out['_pos'][2]['childrenIx']], ['listItem', 'listItem', 'listItem'])
        self.assertEqual(out['_pos'][out['_pos'][2]['childrenIx'][-1]]['backendId'], 10)

    def test_a_tree_that_holds_no_ancestor_gives_none(self):
        elsewhere = at_rest(); elsewhere['nodes'] = elsewhere['nodes'][:1]; elsewhere['nodes'][0]['childrenIx'] = []
        self.assertIsNone(self.grafted(predictor_trees.index_children(dict(elsewhere, nodes=[dict(elsewhere['nodes'][0], backendId=900)]))))

    def test_an_event_with_no_focus_tree_gives_none(self):
        self.assertIsNone(focus_tree.graft(self.snap, {k: v for k, v in self.event.items() if k != 'focusTree'}))

    def test_a_node_the_tree_already_holds_is_not_grafted_again(self):
        holds = at_rest(extra=[node(7, 'list', '', childrenIx=[8], backendId=13, depth=4), node(8, 'listItem', '', childrenIx=[9], backendId=14, depth=5), node(9, 'link', 'Reading judgments', backendId=15, depth=6)])
        holds['nodes'][3]['childrenIx'].append(7); holds = predictor_trees.index_children(holds)
        out = self.grafted(holds)
        self.assertEqual([n['backendId'] for n in out['nodes'] if n.get('backendId') in (13, 14, 15)], [13, 14, 15])      # once each
        self.assertEqual(len(out['_pos'][7]['childrenIx']), 4)      # and the items it did not hold are its children

    def test_one_element_has_the_same_uid_and_ix_in_two_grafts_of_two_trees(self):
        a, b = self.grafted(), self.grafted(at_rest(t=50))
        pick = lambda out, name: next(n for n in out['nodes'] if n.get('name') == name and n['role'] == 'link' and n['ix'] >= focus_tree.GRAFTED_BASE)
        for name in ('Reading judgments', 'Contact us'): self.assertEqual((pick(a, name)['ix'], pick(a, name)['uid']), (pick(b, name)['ix'], pick(b, name)['uid']))
        text_boxes = [n['ix'] for n in a['nodes'] if n['role'] == 'inlineTextBox']; self.assertEqual(len(set(text_boxes)), 4)
        self.assertEqual(text_boxes, [n['ix'] for n in b['nodes'] if n['role'] == 'inlineTextBox'])

    def test_a_grafted_node_has_the_number_of_no_node_of_a_converted_tree(self):
        out = self.grafted(); grafted = [n for n in out['nodes'] if n['ix'] >= focus_tree.GRAFTED_BASE]
        self.assertEqual(len(grafted), 1 + 4 * 4)      # the sub-list, and of each link its item, itself, its text and the text's box: and nothing of the nodes above it
        self.assertEqual(len({n['ix'] for n in out['nodes']}), len(out['nodes']))

    def test_the_list_says_its_size_and_each_item_its_place_as_the_browser_does(self):
        out = self.grafted(); sublist = next(n for n in out['nodes'] if n.get('backendId') == 13)
        self.assertEqual(sublist['setSize'], 4); self.assertEqual([out['_pos'][i].get('posInSet') for i in sublist['childrenIx']], [1, 2, 3, 4])

    def test_the_depth_follows_the_node_it_is_placed_under(self):
        out = self.grafted(); depth = {n['backendId']: n['depth'] for n in out['nodes'] if n.get('backendId')}
        self.assertEqual((depth[10], depth[13], depth[14], depth[15], depth[16]), (3, 4, 5, 6, 7))

    def test_the_language_of_the_page_is_the_menus(self):
        snap = at_rest(); snap['nodes'][3]['language'] = 'en-GB'; out = self.grafted(predictor_trees.index_children(snap))
        self.assertEqual({n['language'] for n in out['nodes'] if n['ix'] >= focus_tree.GRAFTED_BASE}, {'en-GB'})


class TellingTheMove(Predicting):
    """The predictor on stand-ins that say nothing: what shows is whether the move was told or is in a `lost` record."""
    def told_and_lost(self, *events, tree=None):
        self.predictor.on_snapshot(at_rest() if tree is None else tree)
        self.hear(*events)
        self.predictor.finish()
        return self.predictor.stats['focusEvents'], self.predictor.stats['unresolvedFocus'], self.lost_events()

    def test_a_move_whose_node_no_tree_holds_is_told_from_the_graft(self):
        self.told = []; real = Predictor.move_focus
        def spy(this, page, snap, node, *args, **kwargs): self.told.append((node['name'], node['role'], snap['_pos'][snap['_parent'][node['ix']]['ix']]['role'])); return real(this, page, snap, node, *args, **kwargs)
        Predictor.move_focus = spy
        try: counted = self.told_and_lost(focus_on_sub_link(t=100))
        finally: Predictor.move_focus = real
        self.assertEqual(counted, (1, 0, [(100, 'focusin', 'silent')]))      # the stand-in NVDA says nothing of it: `silent` is its record, and no `no-node` is
        self.assertEqual([told for told in self.told if told[0] == 'Reading judgments'], [('Reading judgments', 'link', 'listItem')])

    def test_with_no_tree_in_force_it_is_given_up_as_before(self):
        self.assertEqual(self.told_and_lost(focus_on_sub_link(t=100), tree=at_rest(t=500)), (1, 1, [(100, 'focusin', 'no-node')]))

    def test_an_event_without_a_focus_tree_is_lost_as_before(self):
        plain = {k: v for k, v in focus_on_sub_link(t=100).items() if k != 'focusTree'}
        self.assertEqual(self.told_and_lost(plain), (1, 1, [(100, 'focusin', 'no-node')]))

    def test_an_element_the_browser_had_left_out_is_lost_as_before(self):
        ignored = focus(100, backendNodeId=15, axIgnored=['notRendered'], resolution='ignored')
        self.assertEqual(self.told_and_lost(ignored), (1, 1, [(100, 'focusin', 'ignored')]))

    def test_a_focus_tree_none_of_whose_ancestors_the_tree_holds_is_lost_as_before(self):
        other = focus_on_sub_link(t=100); other['focusTree'] = dict(other['focusTree'], ancestors=[901, 902])
        self.assertEqual(self.told_and_lost(other), (1, 1, [(100, 'focusin', 'no-node')]))


def resolve(answers, wait=None):
    """A `focusin` of the link, with the browser's answers given in the order it gives them: the evaluate that finds the element, the one that finds the menu root, and then the rest. `answers` says which are answered and with what."""
    c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {'t': 'http://x/'}; told = []; c.on_event = told.append
    if wait: Resolution.WAIT = wait
    try:
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'seq': 3, 'tag': 'a', 'names': ['Reading judgments']})}})
        evaluates = [m for m in c.ws.sent if m['method'] == 'Runtime.evaluate']
        c._handle({'id': evaluates[0]['id'], 'result': {'result': {'objectId': 'link'}}}); c._handle({'id': evaluates[1]['id'], 'result': {'result': {'objectId': 'menu'}} if answers.get('root', True) else {'result': {'type': 'undefined'}}})
        ours = lambda method, owner: next((m for m in c.ws.sent if m['method'] == method and m['params'].get('objectId') == owner), None)
        replies = [('DOM.describeNode', 'link', answers['node']), ('Accessibility.getPartialAXTree', 'link', answers['ax']), ('Accessibility.queryAXTree', 'menu', answers.get('subtree')),
                   ('Accessibility.getPartialAXTree', 'menu', answers.get('relatives')), ('DOM.describeNode', 'menu', answers.get('described'))]
        for method, owner, result in replies:
            sent = ours(method, owner)
            if sent is not None and result is not None: c._handle({'id': sent['id'], 'result': result})
        if wait:
            import time
            for _ in range(200):
                if told: break
                time.sleep(0.01)
    finally: Resolution.WAIT = 1.5
    return c, told


def whole_answers(**changes):
    own = [ax(15, 14, 15, 'link', 'Reading judgments', kids=[16])]
    answers = {'node': {'node': {'backendNodeId': 15, 'attributes': ['href', '#']}}, 'ax': {'nodes': own}, 'subtree': {'nodes': submenu_nodes()}, 'relatives': {'nodes': above_the_submenu()}, 'described': described()}
    return {**answers, **changes}


class AskingTheBrowserAtTheMove(unittest.TestCase):
    def test_the_menu_root_is_asked_for_beside_the_element_and_the_element_is_asked_as_before(self):
        c, _ = resolve(whole_answers(subtree=None))
        evaluates = [m for m in c.ws.sent if m['method'] == 'Runtime.evaluate']
        self.assertEqual([m['method'] for m in c.ws.sent[:2]], ['Runtime.evaluate', 'Runtime.evaluate'])      # both go out before any answer
        self.assertIn('closest', evaluates[1]['params']['expression']); self.assertIn('get(3)', evaluates[1]['params']['expression'])
        self.assertEqual(first_sent(c, 'Accessibility.getPartialAXTree')['params'], {'objectId': 'link', 'fetchRelatives': False})
        self.assertEqual(next(m for m in c.ws.sent if m['params'].get('depth') == -1)['params'], {'objectId': 'menu', 'depth': -1})

    def test_all_answers_in_time_give_the_focus_tree_and_both_objects_are_let_go(self):
        c, told = resolve(whole_answers())
        self.assertEqual(len(told), 1); self.assertEqual(told[0]['resolution'], 'node')
        self.assertEqual(told[0]['focusTree']['ancestors'], [14, 13, 10, 6, 5, 4, 3, 2]); self.assertEqual(sum(n['role'] == 'link' for n in told[0]['focusTree']['nodes']), 4)
        self.assertEqual(sorted(m['params']['objectId'] for m in c.ws.sent if m['method'] == 'Runtime.releaseObject'), ['link', 'menu'])

    def test_the_event_is_not_told_before_the_subtree_is_answered(self):
        _, told = resolve(whole_answers(subtree=None)); self.assertEqual(told, [])

    def test_an_element_the_browser_left_out_has_no_focus_tree(self):
        _, told = resolve(whole_answers(ax={'nodes': [{'backendDOMNodeId': 15, 'ignored': True, 'ignoredReasons': [{'name': 'notRendered'}]}]}))
        self.assertEqual((told[0]['resolution'], 'focusTree' in told[0]), ('ignored', False))

    def test_a_subtree_over_the_limit_has_no_focus_tree(self):
        many = {'nodes': [*submenu_nodes(), *[ax(100 + i, 13, 100 + i, 'listitem') for i in range(focus_tree.FOCUS_TREE_LIMIT)]]}
        _, told = resolve(whole_answers(subtree=many)); self.assertEqual((told[0]['resolution'], 'focusTree' in told[0]), ('node', False))

    def test_an_answer_that_is_missing_at_the_timer_leaves_the_focus_tree_out_and_the_move_as_it_was(self):
        _, told = resolve(whole_answers(described=None), wait=0.05)
        self.assertEqual((told[0]['resolution'], 'focusTree' in told[0], told[0]['axName']), ('node', False, 'Reading judgments'))      # the node was named by then: the move is told with it, as before

    def test_an_element_with_no_menu_root_is_told_as_it_was(self):
        _, told = resolve({**whole_answers(), 'root': False})
        self.assertEqual((told[0]['resolution'], 'focusTree' in told[0], told[0]['backendNodeId']), ('node', False, 15))

    def test_a_command_that_failed_leaves_the_focus_tree_out(self):
        c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {'t': 'http://x/'}; told = []; c.on_event = told.append
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'seq': 3, 'tag': 'a'})}})
        evaluates = [m for m in c.ws.sent if m['method'] == 'Runtime.evaluate']
        for m in evaluates: c._handle({'id': m['id'], 'result': {'result': {'objectId': 'o'}}})
        for m in list(c.ws.sent):
            if m['method'] == 'DOM.describeNode' and 'depth' in m['params']: c._handle({'id': m['id'], 'error': {'message': 'No node with given id found'}})
            elif m['method'] == 'DOM.describeNode': c._handle({'id': m['id'], 'result': {'node': {'backendNodeId': 15}}})
            elif m['method'] == 'Accessibility.getPartialAXTree' and not m['params']['fetchRelatives']: c._handle({'id': m['id'], 'result': {'nodes': [ax(15, 14, 15, 'link', 'Reading judgments')]}})
            elif m['method'] in ('Accessibility.queryAXTree', 'Accessibility.getPartialAXTree'): c._handle({'id': m['id'], 'result': {'nodes': []}})
        self.assertEqual(len(told), 1); self.assertNotIn('focusTree', told[0])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    """The sample-suite test `misses/focus-within-menu` (a Tab walk at the corpus walk's pace through a page whose sub-menu is shown only while it has the focus), recorded with AE_RECORD."""
    RECORDING = 'misses/devtools-focus-within-menu'
    SUBMENU = ['Reading judgments', 'Advanced search', 'Glossary', 'Contact us']

    def test_no_tree_of_the_recording_holds_a_sub_menu_link(self):
        import gzip
        with gzip.open(HERE + f'/fixtures/{self.RECORDING}.jsonl.gz', 'rt') as rows:
            trees = [row['body'] for row in map(json.loads, rows) if row['k'] == 'snap']
        self.assertTrue(trees)
        held = {n.get('name') for tree in trees for n in tree['nodes']} & set(self.SUBMENU)
        self.assertEqual(held, set(), 'the recording does not reproduce the fault: a tree holds the links')

    def test_each_sub_menu_stop_is_told_with_the_words_the_fleet_records_and_none_is_lost(self):
        out = replay(self.RECORDING, '--no-sweeps', '--report-focus')
        stops = {r['node']['name']: r for r in out['records'] if r['kind'] == 'speech' and r['cause'] == 'focus'}
        for name in self.SUBMENU: self.assertEqual(stops[name]['repeatFocus'], f'{name}, link, focused, linked')
        self.assertEqual([r for r in out['records'] if r['kind'] == 'lost' and r['event'] == 'focusin'], [])

    def test_the_list_is_said_where_the_focus_enters_it_from_the_browsers_own_subtree(self):
        out = replay(self.RECORDING, '--no-sweeps', '--report-focus')
        said = {r['node']['name']: r['text'] for r in out['records'] if r['kind'] == 'speech' and r['cause'] == 'focus'}
        self.assertIn('with 4 items', said['Reading judgments']); self.assertNotIn('with 4 items', said['Advanced search'])


if __name__ == '__main__': unittest.main()
