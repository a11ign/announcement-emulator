"""A11-946: a notice that is `aria-modal` and holds the focus gives the same lists whenever the load is read. 18662's country notice opens by a timer and takes the focus; the load was swept from the notice where
the page went quiet before the walk's first Tab, and from the page where a key came first. Since the fleet's worker holds its Escape for such a notice (A11-1042), both are the notice. The trees are the tests' own."""
import os, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import modals
from predictor.predictor import Predictor
from test_a11_935_focused_dialog import QUIET, window
from test_modal_at_load import deepened, read_for_a_sweep
from test_node_loss import StandInNvda

PAGE = ['Offers', 'Leave']


def report(t, modal=True, inside=True):
    """What the page script tells of its dialogs (cdp.py): `shared` holds the open ones that are `aria-modal`, and none of a window that is not."""
    opened = [{'id': 0, 'role': 'dialog', 'name': 'div', 'modal': True, 'focusInside': inside, 'trigger': 'timer'}] if modal else []
    return {'e': 'observe', 't': t, 'url': 'http://x/', 'pageUrl': 'http://x/', 'page': 1, 'dialogs': [], 'errors': [], 'shared': {'open': opened, 'closed': []}}


def key(t, name='Tab'): return {'e': 'keydown', 't': t, 'key': name, 'url': 'http://x/', 'pageUrl': 'http://x/', 'page': 1}


def typing_in(snap):
    """The same tree with the control that has the focus made a field that takes typing."""
    next(n for n in snap['nodes'] if n['ix'] == snap['focusIx'])['state'] = {'editable': True}
    return snap


def alone(t):
    """What is left of the page once a `showModal()` dialog is open: the dialog, with the focus in it."""
    snap = window(t)
    nodes = [dict(snap['nodes'][0], childrenIx=[6]), *[n for n in snap['nodes'] if n['ix'] in (3, 4, 5, 6)]]
    return dict(snap, nodes=nodes)


class APageWithAFocusedModal(StandInNvda):
    def setUp(self):
        super().setUp()
        sys.modules['livepage'].LivePage = lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap={'nodes': session.dump()[0]})
        self.records = []
        self.predictor = Predictor(self.records.append)

    def see(self, *told):
        """Each of `told` in turn: a tree, a report of the page, or `QUIET` for a page that has stopped changing."""
        for item in told:
            if item == QUIET: self.predictor.settle_states(QUIET)
            elif 'nodes' in item: self.predictor.on_snapshot(item)
            else: self.predictor.on_page_event(item)

    def loads(self):
        self.predictor.finish()
        return [r['lists']['links'] for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']


class TheLoadOfAPageWithAFocusedModal(APageWithAFocusedModal):
    def test_quiet_before_the_first_key_lists_the_notice(self):
        self.see(window(1, focus=0, dialog=False), report(2), window(3), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_key_before_the_quiet_lists_the_same(self):
        self.see(window(1, focus=0, dialog=False), report(2), window(3), key(4), window(5, why=['keydown']), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_the_report_may_come_after_its_tree(self):
        self.see(window(1), report(2), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_notice_reported_closed_that_the_tree_still_shows_is_listed(self):
        self.see(report(1), window(2), report(3, modal=False), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_window_opened_after_the_notice_closed_is_listed(self):
        second = window(5, extra='New offers'); second['nodes'][3]['uid'] = 160
        self.see(report(1), window(2), report(3, modal=False), window(4, focus=0, dialog=False), second)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_modal_that_the_focus_never_went_into_says_nothing_of_the_window_that_has_it(self):
        self.see(report(1, inside=False), window(2), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_notice_without_the_report_is_read_as_a_window_is(self):
        self.see(window(1), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_new_document_does_not_keep_the_notice_of_the_one_before(self):
        reloaded = window(5, extra='New offers'); reloaded['nodes'][0]['uid'] = 500
        self.see(report(1), typing_in(window(2)), QUIET, report(3, modal=False), typing_in(reloaded), QUIET)
        self.assertEqual(self.loads(), [PAGE, ['Leave']])      # the second has no report: its window is listed

    def test_a_report_of_the_document_before_says_nothing_of_the_next(self):
        reloaded = window(5, extra='New offers'); reloaded['nodes'][0]['uid'] = 500
        self.see(report(1), typing_in(window(2)), QUIET, typing_in(reloaded), QUIET)
        self.assertEqual(self.loads(), [PAGE, ['Leave']])

    def test_a_notice_that_comes_after_the_fleet_reads_is_not_listed(self):
        later = 1 + modals.NOTICE_BEFORE_THE_READ_MS + 1
        self.see(window(1, focus=0, dialog=False), report(later), window(later), QUIET)
        self.assertEqual(self.loads(), [['Offers']])

    def test_nor_is_a_window_that_comes_that_late_after_a_key(self):
        later = 1 + modals.NOTICE_BEFORE_THE_READ_MS + 1
        self.see(window(1, focus=0, dialog=False), key(2), window(3, focus=0, dialog=False, why=['keydown']), QUIET, window(later), QUIET)
        self.assertEqual(self.loads(), [['Offers']])

    def test_a_key_still_counts_after_many_more_moves(self):
        self.see(window(1, focus=0, dialog=False), key(2))
        for t in range(3, 90): self.predictor.on_page_event(dict(key(t), page=2))
        self.see(window(100), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_key_pressed_on_the_blank_page_before_the_document_counts(self):
        blank = window(1, focus=0, dialog=False); blank['nodes'] = [dict(blank['nodes'][0], uid=900, childrenIx=[])]
        self.see(blank, key(2), window(5), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_key_of_the_document_before_does_not_count(self):
        reloaded = window(5, extra='New offers'); reloaded['nodes'][0]['uid'] = 500
        self.see(window(1, focus=0, dialog=False), key(2, 'Enter'), reloaded, QUIET)
        self.assertEqual(self.loads()[-1], ['Leave'])

    def test_a_keyup_with_no_key_heard_leaves_a_window_as_what_is_listed(self):
        self.see(window(1, why=['keyup']), QUIET)
        self.assertEqual(self.loads(), [['Leave']])

    def test_a_tree_that_is_a_modal_dialog_alone_is_listed(self):
        self.see(report(1), alone(2), QUIET)
        self.predictor.finish()
        (load,) = [r for r in self.records if r['kind'] == 'sweep']
        self.assertEqual((load['lists']['links'], load['tree']['dialogOnly']), (['Leave'], True))

    def test_the_sweep_of_a_dialog_alone_is_of_the_dialog(self):
        self.assertEqual([n['role'] for n in read_for_a_sweep(deepened(alone(1)))][0], 'dialog')


if __name__ == '__main__': unittest.main()
