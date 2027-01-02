"""A11-1199: the walk of a live page (`readListsAsNvda`, rules.md `sweep-scroll`) gives the page every scroll of the read-through, in order, before its first quick-navigation key.

Each caret move of NVDA's ends in `obj.scrollIntoView()` (browseMode.py `_set_selection`, `:1973`), a jump's and each Down arrow's of the read-through (cursorManager.py `script_moveByLine_forward`, `:444`) alike,
so a page that disables, enables or draws something on a scroll has done it for every place the read-through passed. The last class reads generated pages (sample-suite/pages/a11-1199) with real NVDA through the package's
own `readListsAsNvda`; it skips as test_a11_1127_lists_as_scrolled.py does. The expected lists are written from that order, not from a run."""
import json, os, pathlib, subprocess, sys, unittest
from unittest import mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from lists_as_scrolled import LiveSession
from predictor.asked import Asked
from test_a11_1110_typed import driven
from test_a11_1127_lists_as_scrolled import DRIVE, HAVE, NODE, PYTHON
from test_replay import DOWNLOADS
from test_a11_1127_scrolls import AScrollFromARecording, node, tree
from test_a11_1155_held_reads import a_cdp, reads, said


class AWalkAskedForScrolls:
    """A walk of `page.example` that has asked for the nodes `uids` to be scrolled to."""
    def __init__(self, uids, fresh=False):
        self.lists = AScrollFromARecording(); self.lists.ask_page = mock.Mock(); self.lists.record_not_made = mock.Mock(); self.lists.pending_sweeps = []
        self.page = mock.Mock(uid=1, url='u', root_uid='a')
        self.page.asked = self.walk = Asked(self.page, 'call', 0, 0)
        self.walk.start = self.walk.tree = tree(node(0, 'a', children=[1, 2], backendId=1), node(1, 'b', backendId=2), node(2, 'c', backendId=3))
        self.walk.requests = [mock.Mock()]; self.walk.url = 'u'; self.walk.number = 0
        self.lists.walk_asks(self.walk, {'ask': 'scroll', 'uids': uids, 'fresh': fresh})

    def scrolled(self, moved=True, **event):
        self.lists.walk_scrolled(self.page, {'id': 'call', 'n': self.walk.question['n'], 'uid': self.walk.question['uid'], 'moved': moved, 't': 5, **event})

    def asked(self):
        """What the page was told of each scroll, with the DOM node handed over."""
        return [({key: value for key, value in call.args[1].items() if key != 'id'}, call.args[2]) for call in self.lists.ask_page.call_args_list if len(call.args) == 3]


class TheScrollsOfOneQuestion(unittest.TestCase):
    def test_they_go_to_the_page_in_order_and_the_sweeper_is_answered_once_after_the_last(self):
        walk = AWalkAskedForScrolls(['c', 'b'])
        walk.scrolled(moved=False)
        self.assertEqual(walk.lists.answers, [])
        walk.scrolled(moved=False)
        self.assertEqual(walk.asked(), [({'n': 1, 'uid': 'c', 'fresh': False, 'more': True}, 3), ({'n': 2, 'uid': 'b', 'fresh': False}, 2)])
        self.assertEqual((walk.lists.answers, walk.walk.reads), ([{'tree': None}], 0))

    def test_a_tree_is_waited_for_where_a_scroll_before_the_last_moved_the_page(self):
        walk = AWalkAskedForScrolls(['b', 'c'])
        walk.scrolled(moved=True)
        self.assertEqual(walk.asked()[-1][0], {'n': 2, 'uid': 'c', 'fresh': False, 'movedBefore': True})
        walk.scrolled(moved=False, t=9)
        self.assertEqual((walk.lists.answers, walk.walk.after, walk.walk.reads), ([], 9, 1))

    def test_fresh_goes_with_the_first_alone(self):
        walk = AWalkAskedForScrolls(['b', 'c'], fresh=True)
        walk.scrolled(moved=False)
        self.assertEqual([(told['fresh'], told.get('movedBefore', False)) for told, _ in walk.asked()], [(True, False), (False, True)])
        walk.scrolled(moved=False)
        self.assertIsNotNone(walk.walk.after)      # the page was put back: its tree is read whatever moved

    def test_a_node_that_has_gone_from_the_tree_is_passed_over(self):
        walk = AWalkAskedForScrolls(['gone', 'c'])
        walk.scrolled(moved=False)
        self.assertEqual([element for _, element in walk.asked()], [None, 3])

    def test_a_navigation_in_the_middle_of_them_ends_the_walk_with_its_reason(self):
        walk = AWalkAskedForScrolls(['b', 'c'])
        walk.scrolled(url='other')
        self.assertEqual((walk.lists.answers, walk.walk.stopped, len(walk.asked())), ([{'stop': 'the page navigated'}], 'the page navigated', 1))


class TheSessionsQuestion(unittest.TestCase):
    def session(self):
        asked = []
        session = LiveSession(tree(node(0, 'a', children=[1]), node(1, 'b')), ask=lambda question: asked.append(question) or {'tree': None})
        session.dump(); session.live = True
        return session, asked

    def test_it_names_each_node_and_counts_each_scroll(self):
        session, asked = self.session()
        session.scroll_through([1, 0])
        self.assertEqual((asked, session.asked), ([{'ask': 'scroll', 'uids': ['b', 'a'], 'fresh': False}], 2))

    def test_with_no_node_nothing_is_asked_and_the_next_question_is_still_the_fresh_one(self):
        session, asked = self.session()
        session.fresh = True
        self.assertFalse(session.scroll_through([]))
        self.assertEqual((asked, session.fresh), ([], True))


class TheTreeReads(unittest.TestCase):
    def wanted(self, **event):
        cdp = a_cdp(); cdp.held['s'] = 'call'
        said(cdp, e='asked-scrolled', id='call', n=1, **event)
        return reads(cdp)

    def test_no_tree_is_read_while_more_scrolls_follow(self):
        self.assertEqual(self.wanted(moved=True, more=True), [])
        self.assertEqual(self.wanted(moved=True, fresh=True, more=True), [])

    def test_the_tree_is_read_after_the_last(self):
        self.assertEqual(self.wanted(moved=True), [['asked-scrolled']])


PASSED_OVER = r"""
import json, sys, types
from predictor import nvda
modules = nvda.boot_nvda()

def a_node(ix, uid): return types.SimpleNamespace(ix=ix, uid=uid)

got = {}
doc = modules.livepage.LivePage.__new__(modules.livepage.LivePage)
doc.world = types.SimpleNamespace(by_ix={ix: a_node(ix, uid) for ix, uid in enumerate(['top', 'strip', 'below', 'never'])})
asked = []
doc.s = types.SimpleNamespace(scroll_through=lambda ixs: asked.append(list(ixs)) or False)
doc.scroll_browser = False; doc._scrolled = False
for ix in (0, 1, 1, 2, 1): doc._scroll_cb(ix)
del doc.world.by_ix[2]      # `below` has gone by the time the page is given the scrolls
doc.go_live()
doc.go_live()
print(json.dumps(asked))
"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheScrollsNvdaAskedFor(unittest.TestCase):
    def test_they_are_handed_on_in_order_once_each_in_a_row_without_the_nodes_that_have_gone(self):
        done = subprocess.run([str(PYTHON), '-c', PASSED_OVER], cwd=RUNTIME, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(done.returncode, 0, done.stderr[-3000:])
        self.assertEqual(json.loads(done.stdout.splitlines()[-1]), [[0, 1, 1], []])      # not `never`, which the read-through did not come to


PAGES = ('strip', 'passed', 'still-strip')
# what the fleet's NVDA 2026.3.2 listed, both passes alike (job fj-20261231T205950Z-20ddf2, Edge 156, two boxes)
BOXES = json.loads((RUNTIME / 'fixtures' / 'a11-1199' / 'nvda.json').read_text(encoding='utf-8'))


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheReadThroughsScrolls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = [{'name': name, 'page': f'../a11-1199/{name}', 'on': True} for name in PAGES]
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), json.dumps(cases), '')
        print(json.dumps(cls.got, indent=1), file=sys.stderr)      # the words, for the pull request

    def fields(self, name, which='asked'):
        got = self.got[name]
        self.assertEqual(got['errors'], [], name)
        self.assertIsNotNone(got[which], f'{name}: {got["skipped"]}')
        return got[which]['lists']['formFields']

    def lists(self, name): return {'headings': self.got[name]['asked']['lists']['headings'], 'formFields': self.fields(name)}

    def test_the_lists_of_the_page_whose_button_was_enabled_and_of_the_strip_that_never_changes_are_the_fleets(self):
        for name in ('passed', 'still-strip'): self.assertEqual(self.lists(name), BOXES[name], name)

    def test_the_lists_of_the_strip_are_the_fleets_but_for_the_arrow_before_it(self):
        """NVDA's jump to `Previous slide` came 150 ms after its jump to the first offer had scrolled the strip back, and was said from the buffer as it was before the page disabled the arrow. Foresay reads the tree after
        each jump's scroll, as it did before A11-1199, and says the arrow disabled (rules.md `sweep-scroll`)."""
        boxes = BOXES['strip']
        told = [{'Previous slide, button': 'Previous slide, button, unavailable'}.get(unit, unit) for unit in boxes['formFields']]
        self.assertNotEqual(told, boxes['formFields'])
        self.assertEqual(self.lists('strip'), {**boxes, 'formFields': told})

    def test_the_arrow_after_a_strip_the_read_through_scrolled_to_its_end_is_unavailable_at_the_first_jump(self):
        self.assertIn('Next slide, button', self.fields('strip', 'load'))
        self.assertIn('Next slide, button, unavailable', self.fields('strip'))
        self.assertNotIn('Next slide, button', self.fields('strip'))      # as the walk's first jump to it would have said it of a strip nothing had scrolled

    def test_a_button_the_page_enabled_as_the_read_through_passed_the_middle_is_listed_enabled(self):
        self.assertIn('Accept terms, button, unavailable', self.fields('passed', 'load'))
        self.assertIn('Accept terms, button', self.fields('passed'))

    def test_a_strip_whose_arrows_never_change_is_listed_as_without_the_option(self):
        self.assertEqual(self.fields('still-strip'), self.fields('still-strip', 'load'))


if __name__ == '__main__': unittest.main()
