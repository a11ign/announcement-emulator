"""A11-1254: Tabs closer together than a tree read takes say the same words in whatever order the trees come.

A page's events are heard in the order the page made them (cdp.py `_deliver`). A tree is heard when its read ends, which is as late as the computer makes it: before or after the next Tab, or not at all where one read covers two moves.
Half way a node is added above the links, so that a tree from before and one from after give the nodes other indexes. Run through real NVDA over pages made here (ADR 0021), at the predictor, where the order can be set."""
import json, unittest
from unittest import mock

from test_cdp import reader
from test_a11_797_tab_from_the_caret import URL, focusin, run, stops, tab
from test_aria_hidden import HAVE

MOVES = 6
ADDED_AFTER = 3      # the moves made before the node is added
PRESS = 100      # ms from one Tab to the next
NAMES = ['Tides', 'Wind', 'Swell', 'Moon', 'Ferry', 'Pier'][:MOVES]


def node(uid, role, name='', *kids, **more):
    return dict(uid=uid, role=role, name=name, kids=list(kids), state=more.pop('state', {}), backendId=uid, **more)


def words_of(uid, words): return node(uid, 'staticText', words, htmlTag='#text')


def link(i, focused):
    state = {'focusable': True, 'linked': True, **({'focused': True} if focused else {})}
    return node(10 + i, 'link', NAMES[i], words_of(50 + i, NAMES[i]), state=state, htmlTag='a', url='http://other.test/' + NAMES[i], defaultActionVerb='jump')


def tree(focus, added, t):
    """The page with the focus on link `focus` (None: on the document), with the added paragraph where `added`."""
    above = [node(90, 'paragraph', '', words_of(91, 'New tide tables'), htmlTag='p')] if added else []
    welcome = node(93, 'paragraph', '', words_of(94, 'Welcome'), htmlTag='p')
    root = node(1, 'rootWebArea', 'Test page', welcome, *above, node(2, 'main', '', words_of(92, 'Tide tables'), *(link(i, i == focus) for i in range(MOVES)), htmlTag='main'), htmlTag='#document', url=URL, docUrl=URL, docTitle='Test page', docLoaded=True)
    nodes = []
    def walk(n, depth, at):
        ix = len(nodes)
        made = dict({k: v for k, v in n.items() if k != 'kids'}, ix=ix, depth=depth, indexInParent=at, value='', hasPopup='', standardActions=['doDefault'], location={'left': 0, 'top': 20 * ix, 'width': 100, 'height': 18})
        nodes.append(made)
        made['childrenIx'] = [walk(kid, depth + 1, i) for i, kid in enumerate(n['kids'])]
        return ix
    walk(root, 0, 0)
    focused = next((n['ix'] for n in nodes if n['state'].get('focused')), 0)
    return {'nodes': nodes, 'focusIx': focused, 'sel': None, 'url': URL, 'title': 'Test page', 't': t, 'ms': 5, 'page': 1, 'viewport': {'pageX': 0, 'pageY': 0, 'clientWidth': 900, 'clientHeight': 600}}


def move(i):
    """The events of Tab number `i`, and the tree read 50 ms after it."""
    at = 200 + PRESS * i
    return [('page', tab(at)), ('page', dict(focusin(0, at + 1), backendNodeId=10 + i))], ('snap', tree(i, i >= ADDED_AFTER, at + 50))


def feed(order):
    """The events and trees of all the moves, as a computer that reads the tree at this speed gives them."""
    moves = [move(i) for i in range(MOVES)]
    made = [('snap', tree(None, False, 100))]
    if order == 'each tree before the next Tab':
        for events, read in moves: made += [*events, read]
    elif order == 'each tree after the next Tab':
        waiting = []
        for events, read in moves: made += [*events, *waiting]; waiting = [read]
        made += waiting
    elif order == 'one read for two moves':
        for i, (events, read) in enumerate(moves): made += [*events, *([read] if i % 2 else [])]
    elif order == 'the added node is read before the move after it':
        for i, (events, read) in enumerate(moves):
            made += [*events, read]
            if i == ADDED_AFTER - 1: made.append(('snap', tree(i, True, read[1]['t'] + 10)))
    elif order == 'one read after all the moves':
        for events, _ in moves: made += events
        made.append(moves[-1][1])
    return made


ORDERS = ('each tree before the next Tab', 'each tree after the next Tab', 'one read for two moves', 'the added node is read before the move after it', 'one read after all the moves')


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class FastFocusMoves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = {order: run(*feed(order), ('settle', 10_000)) for order in ORDERS}

    def test_each_move_is_said_once_and_the_landmark_said_at_load_is_not_said_again(self):
        said = stops(self.said[ORDERS[0]])
        self.assertEqual(len(said), MOVES)
        for name, words in zip(NAMES, said): self.assertIn(name, words)
        self.assertEqual([words.count('main landmark') for words in said], [0] * MOVES, said)

    def test_the_words_are_the_same_in_every_order_of_the_trees(self):
        words = {order: [(r['cause'], r['text']) for r in records if r['kind'] == 'speech'] for order, records in self.said.items()}
        for order in ORDERS[1:]:
            with self.subTest(order=order):
                self.assertEqual(words[order], words[ORDERS[0]])


class TheTreeOfAMoveOnAHeldPage(unittest.TestCase):
    """The browser names the element at another page time in each run (queryAXTree waits for a drawn frame), so on a held page the move's tree is asked for at the move."""
    def setUp(self):
        self.now = 100.0
        clock = mock.patch('time.time', lambda: self.now); clock.start(); self.addCleanup(clock.stop)
        self.cdp = reader(); self.cdp.on_tree = lambda snap: None; self.cdp.target_of = {'s': 't'}; self.cdp.url_of = {'t': URL}; self.told = []; self.cdp.on_event = self.told.append

    def move_answered(self, later, held):
        """The reads wanted as the move is heard, and then as the browser answers `later` seconds of the page's time after it."""
        if held: self.cdp.changes_every = 250
        self.cdp._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'executionContextId': 7, 'payload': json.dumps({'e': 'focusin', 'seq': 3, 'tag': 'a', 'names': ['Tides']})}})
        at_the_move = self.cdp.wanted.pop('s', set())      # the page's reader has taken what was wanted
        self.now += later
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'x'}, 'chromeRole': {'value': 110}}]})
        self.assertEqual([event['e'] for event in self.told], ['focusin'])
        self.assertEqual(self.told[0].get('readAtMove', False), held)
        return at_the_move, self.cdp.wanted.get('s', set())

    def answer(self, method, result):
        sent = next(m for m in self.cdp.ws.sent if m['method'] == method)
        self.cdp._handle({'id': sent['id'], 'result': result})

    def test_a_held_page_is_read_at_the_move_however_late_the_browser_answers(self):
        for later in (0.05, 0.15):
            with self.subTest(later=later):
                self.setUp()
                self.assertEqual(self.move_answered(later, held=True), ({'focusin'}, set()))

    def test_an_answer_in_the_moves_own_time_reads_again_for_what_the_focus_was_on(self):
        self.assertEqual(self.move_answered(0, held=True), ({'focusin'}, {'focusin'}))

    def test_a_page_by_the_computers_clock_is_read_once_the_move_is_told(self):
        self.assertEqual(self.move_answered(0.15, held=False), (set(), {'focusin'}))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheTreeAheadOfItsMove(unittest.TestCase):
    def test_a_move_whose_tree_was_read_at_the_move_is_said_as_it_is_heard(self):
        """On a held page the tree can reach the predictor before the move it was read for, and no other tree need follow."""
        (pressed, focused), _ = move(0)
        heard = ('page', dict(focused[1], readAtMove=True))
        records = run(('snap', tree(None, False, 100)), pressed, ('snap', tree(0, False, 200 + 1)), heard)
        self.assertEqual(stops(records[:records.index({'kind': 'finishing'})]), ['Tides, link'])


if __name__ == '__main__': unittest.main()
