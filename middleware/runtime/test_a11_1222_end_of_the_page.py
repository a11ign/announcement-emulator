"""A11-1222. Where NVDA's Control+End lands. It goes to the last line of the buffer as it stands, and scrolls after that (cursorManager.py `script_bottomOfDocument`). The graphics' walk presses it with the page at its top, where a
control the page shows only once it is scrolled is not there: the walk starts in the footer, and says the first graphic without the footer's own words (18513, 18634). The trees are the tests' own."""
import sys, types, unittest
from unittest import mock

import axtree, frame_tree, node_facts, sweeper
from page_raw import STYLES
from predictor.predictor import Predictor
from predictor.scrolling import last_that_says_something, holder_of_a_blank_line, shown_after_the_end, shown_only_by_a_scroll, with_what_scrolling_shows
from predictor.trees import with_a_blank_last_line
from test_replay import ROOT
from test_a11_1004_from_the_top import BAR_LINK, DEPTH, FAR, MENU, TITLE, element, page
from test_node_loss import StandInNvda

sys.path.insert(0, str(ROOT / 'emu'))
import standin      # noqa: E402

TO_THE_TOP = element(20, 'button', 700, window=True)      # drawn only while the page is scrolled, after everything
EMPTY_BOX = dict(element(21, 'image', 2100), role='genericContainer', name=' ')      # says nothing


def marked(tree, uid, **keys):
    """`tree` with `keys` on its node `uid`."""
    return dict(tree, nodes=[dict(node, **keys) if node['uid'] == uid else node for node in tree['nodes']])


def after_the_end(top, low):
    top, low = page(0, *top), page(DEPTH, *low)
    walked = with_what_scrolling_shows(top, low)
    return shown_after_the_end(top, walked, shown_only_by_a_scroll(top, low, walked))


class WhatControlEndDoesNotMeet(unittest.TestCase):
    def test_a_button_the_page_shows_only_while_it_is_scrolled(self):
        self.assertEqual(after_the_end((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP)), [20])

    def test_nothing_where_the_scroll_shows_nothing(self):
        self.assertEqual(after_the_end((TITLE, MENU, FAR), (TITLE, MENU, FAR)), [])

    def test_nothing_where_the_first_element_is_fixed_in_the_window(self):
        """Control+Home scrolls nothing then, and the page stays as the walk before had it."""
        banner = element(7, 'paragraph', 100, window=True)
        self.assertEqual(after_the_end((banner, TITLE, FAR), (banner, TITLE, FAR, TO_THE_TOP)), [])

    def test_nothing_where_the_walk_of_the_frames_scrolled_the_page_again(self):
        near, far, unplaced = element(22, 'iframe', 60), element(22, 'iframe', 2050), element(22, 'iframe', None)
        self.assertEqual(after_the_end((TITLE, near, FAR), (TITLE, near, FAR, TO_THE_TOP)), [20])
        self.assertEqual(after_the_end((TITLE, FAR, far), (TITLE, FAR, far, TO_THE_TOP)), [])
        self.assertEqual(after_the_end((TITLE, FAR, unplaced), (TITLE, FAR, unplaced, TO_THE_TOP)), [])


class TheTreeThatIsWalked(StandInNvda):
    def walked(self, top, low, **of_the_button):
        predictor = Predictor(lambda record: None)
        for t, (depth, elements) in enumerate(((0, top), (DEPTH // 2, low), (DEPTH, low), (0, top)), 1): predictor.on_snapshot(dict(marked(page(depth, *elements), 20, **of_the_button), t=t * 1000))
        held = predictor.pages[1]
        return predictor.walked_for(held, held.state['snap'], 'load')

    def test_names_what_control_end_does_not_meet(self):
        self.assertEqual(self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP))['shownAfterTheEnd'], [20])

    def test_has_no_such_key_where_there_is_nothing(self):
        self.assertNotIn('shownAfterTheEnd', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR)))

    def test_says_the_last_line_is_blank_where_a_child_of_the_body_was_shown_and_hidden(self):
        """The made page `aria.html` of fleet job fj-20270101T035156Z-28be0c: NVDA says "blank"."""
        self.assertIs(self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP), heldByBody=True)['blankLastLine'], 0)

    def test_says_no_such_thing_of_a_control_in_a_wrapper(self):
        """`wrapped.html` and `ignored.html`: the walk starts in the footer."""
        self.assertNotIn('blankLastLine', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR, TO_THE_TOP)))

    def test_says_no_such_thing_of_a_control_no_scroll_showed(self):
        """`never.html`, and one that is there at the top: nothing is left out of the walk, so nothing was hidden again."""
        self.assertNotIn('blankLastLine', self.walked((TITLE, MENU, FAR), (TITLE, MENU, FAR)))
        self.assertNotIn('blankLastLine', self.walked((TITLE, MENU, FAR, TO_THE_TOP), (TITLE, MENU, FAR, TO_THE_TOP), heldByBody=True))
        self.assertIsNone(holder_of_a_blank_line(page(0, TITLE), []))

    def test_says_it_of_one_the_walk_meets_in_its_place(self):
        """`before.html`: the control is before the footer, and NVDA's last line is blank all the same. The walk back meets it where it is, so nothing is left out."""
        top, low = (TITLE, MENU, FAR), (TITLE, TO_THE_TOP, MENU, FAR)
        held = marked(page(0, *low), 20, heldByBody=True)
        button = next(node for node in held['nodes'] if node['uid'] == 20)
        self.assertEqual(holder_of_a_blank_line(held, [button]), 0)
        self.assertEqual(shown_after_the_end(page(0, *top), held, [button]), [])

    def test_says_nothing_of_a_control_of_a_frame(self):
        held = marked(page(0, TO_THE_TOP), 20, heldByBody=True)
        of_a_frame = [dict(next(node for node in held['nodes'] if node['uid'] == 20), uid=frame_tree.FRAME_BASE + 20)]
        self.assertIsNone(holder_of_a_blank_line(held, of_a_frame))


class WhichControlsTheBodyHolds(unittest.TestCase):
    """The trees are converted from what the DevTools protocol would give of a made page: a body that holds one element, or a wrapper the accessibility tree ignores that does (18129's `div`)."""
    def converted(self, tag='a', role='link', position='fixed', wrapped=False):
        strings, number = [], {name: n for n, name in node_facts.ROLES.items()}

        def s(word):
            if word not in strings: strings.append(word)
            return strings.index(word)

        rows = [(-1, 'rootWebArea', '#document'), (0, None, 'body')]      # (parent, the role, None where the tree ignores the element, tag)
        if wrapped: rows.append((1, None, 'div'))
        rows.append((len(rows) - 1, role, tag))
        ax = [{'nodeId': str(i), 'ignored': kind is None, 'chromeRole': {'value': number.get(kind, 0)}, 'backendDOMNodeId': i, 'name': {'value': 'Back to top' if kind == role else ''},
               'childIds': [str(j) for j, row in enumerate(rows) if row[0] == i], **({'parentId': str(parent)} if i else {})} for i, (parent, kind, _) in enumerate(rows)]
        nodes = {'parentIndex': [row[0] for row in rows], 'nodeName': [s(row[2]) for row in rows], 'nodeType': [9] + [1] * (len(rows) - 1), 'nodeValue': [-1] * len(rows), 'backendNodeId': list(range(len(rows))), 'attributes': [[] for _ in rows]}
        style = {'display': 'block', 'position': position}
        layout = {'nodeIndex': list(range(len(rows))), 'styles': [[s(style.get(name, '')) for name in STYLES] for _ in rows], 'bounds': [[0, 20 * i, 100, 20] for i in range(len(rows))], 'text': [-1] * len(rows)}
        raw = {'ax': ax, 'dom': {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': layout}]}, 'viewport': {}, 'page': {'url': 'http://a11-1222.test/', 'title': 'Page', 'readyState': 'complete', 'lang': 'en'}}
        return [n for n in axtree.Converter().convert(raw)['nodes'] if n.get('heldByBody')]

    def test_a_link_or_button_the_body_holds(self):
        self.assertEqual([n['role'] for n in self.converted()], ['link'])
        self.assertEqual([n['role'] for n in self.converted('button', 'button')], ['button'])

    def test_not_one_in_a_wrapper_the_tree_ignores(self):
        self.assertEqual(self.converted(wrapped=True), [])

    def test_one_that_is_not_fixed_too(self):
        """`static.html`, fleet job fj-20270101T041427Z-088285."""
        self.assertEqual([n['role'] for n in self.converted(position='static')], ['link'])

    def test_not_a_box(self):
        self.assertEqual(self.converted('div', 'genericContainer'), [])


class TheBlankLine(unittest.TestCase):
    def test_is_in_the_body_that_held_the_control(self):
        """18153: the body takes a click, and a line outside it would have the walk enter it and say "clickable"."""
        tree = page(0, TITLE, FAR)
        held_by = next(node for node in tree['nodes'] if node['uid'] == 1)
        nodes = with_a_blank_last_line(tree, 1)['nodes']
        parent = next(node for node in nodes if any(nodes[child]['uid'] == -1 for child in node.get('childrenIx', ())))
        self.assertEqual(parent['uid'], held_by['uid'])

    def test_is_the_last_line_of_nvdas_buffer_and_is_in_no_container(self):
        nodes = with_a_blank_last_line(page(0, TITLE, FAR), 0)['nodes']
        buffer = standin.Builder(standin.build_platform_tree(nodes)).build()
        self.assertEqual(buffer.text(buffer.root.length - 1, buffer.root.length, False), ' ')
        self.assertIs(buffer.control_at(buffer.root.length - 1), buffer.root)


class TheGraphicsWalk(unittest.TestCase):
    """The walks are stand-ins: each lists the graphics of the tree it is given, the first with the footer's words where the walk starts after the footer, at the button."""
    def graphics(self, forward, **keys):
        def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
            names = [n['name'] for n in walker.snap['nodes'] if n['role'] == 'image']
            if any(n['uid'] == 20 or n.get('name') == ' ' and n['role'] == 'staticText' for n in walker.snap['nodes']): names[0] = f'content info landmark, {names[0]}'
            return {'graphics': names}, [{'type': 'graphic', 'forward': forward, 'prevStop': 'exhausted', 'nextStop': 'exhausted'}]
        modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                                        sweep=types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[]), structure_sweep=structure_sweep,
                                                                    anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'end')))
        tree = page(0, TITLE, element(23, 'image', 2000, 'Seal'), element(24, 'image', 2020, 'Crest'), TO_THE_TOP)
        with mock.patch.object(sweeper, 'SweepSession', lambda snap: types.SimpleNamespace(snap=snap, refused=[])):
            return sweeper.sweep_snapshot({**tree, **keys}, modules)['lists']['graphics']

    def test_starts_in_the_footer_where_the_button_is_not_there_yet(self):
        self.assertEqual(self.graphics('tail', shownAfterTheEnd=[20]), ['Seal', 'Crest'])

    def test_starts_from_a_blank_line_where_the_button_left_one(self):
        """The stand-in walk says the footer's words where the walk starts outside it, as it does from the blank line."""
        self.assertEqual(self.graphics('tail', shownAfterTheEnd=[20], blankLastLine=0), ['content info landmark, Seal', 'Crest'])

    def test_starts_from_a_blank_line_where_nothing_is_left_out(self):
        self.assertEqual(self.graphics('tail', blankLastLine=0), ['content info landmark, Seal', 'Crest'])

    def test_starts_at_the_button_where_it_is(self):
        self.assertEqual(self.graphics('tail'), ['content info landmark, Seal', 'Crest'])

    def test_of_another_mark_is_left_as_it_was(self):
        self.assertEqual(self.graphics('fromHere', shownAfterTheEnd=[20]), ['content info landmark, Seal', 'Crest'])


class AfterEverything(unittest.TestCase):
    def test_an_empty_box_that_takes_a_click_says_something(self):
        """18513, and `click.html`: NVDA gives it a line (gecko_ia2.cpp:1308-1326). A plain one it does not."""
        tree = page(0, TITLE, FAR, EMPTY_BOX)
        box = next(node for node in tree['nodes'] if node['uid'] == 21)
        before, plain = box['ix'] - 1, last_that_says_something(tree['nodes'])
        self.assertLessEqual(plain, before)
        for said in ({'defaultActionVerb': 'click'}, {'state': {'focusable': True}}, {'description': 'Opens the menu'}):
            self.assertEqual(last_that_says_something(marked(tree, 21, **said)['nodes']), box['ix'], said)
        self.assertEqual(last_that_says_something(marked(tree, 21, defaultActionVerb='clickAncestor')['nodes']), plain)

    def test_a_part_before_a_box_that_says_nothing_is_after_everything(self):
        """18129: the page's last box is empty, and its link to the top is drawn before it."""
        merged = with_what_scrolling_shows(page(0, TITLE, FAR, EMPTY_BOX), page(DEPTH, TITLE, FAR, element(8, 'link', 2080), EMPTY_BOX))
        self.assertIn(8, [n['uid'] for n in merged['nodes']])

    def test_a_part_before_something_that_speaks_is_not(self):
        top = page(0, TITLE, FAR, MENU)
        self.assertIs(with_what_scrolling_shows(top, page(DEPTH, TITLE, FAR, element(8, 'link', 2080), MENU)), top)

    def test_a_part_in_a_box_that_says_nothing_is(self):
        """As 18129 has it: the box is there at the top of the page, and the link in it is not."""
        top, low = page(0, TITLE, FAR, EMPTY_BOX), page(DEPTH, TITLE, FAR, EMPTY_BOX, element(8, 'link', 2080))
        low['nodes'][0]['childrenIx'].remove(10); low['nodes'][7]['childrenIx'].append(10)
        self.assertIn(8, [n['uid'] for n in with_what_scrolling_shows(top, low)['nodes']])

    def test_the_last_that_says_something_is_not_a_box_of_blanks(self):
        nodes = page(0, TITLE, FAR, EMPTY_BOX)['nodes']
        self.assertEqual(nodes[last_that_says_something(nodes)]['uid'], 803)      # the link's own line of text
        self.assertEqual(last_that_says_something([dict(node, role='genericContainer', name='') for node in nodes]), 0)


if __name__ == '__main__': unittest.main()
