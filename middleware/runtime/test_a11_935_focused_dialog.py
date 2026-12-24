"""A11-935: a dialog that holds the focus is what is read, modal or not. 18515's age window is a `role="dialog"` with no `aria-modal` that takes the focus: Chromium keeps the page in the tree, and NVDA gives the dialog a
buffer of its own as the focus enters it (`WebDialog`), so the fleet's sweeps read the dialog alone. The trees are the tests' own."""
import os, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import predict
from test_empty_load_sweep import root, snapshot
from test_modal_at_load import deepened, read_for_a_sweep
from test_node_loss import StandInNvda, node

QUIET = 2e12


def window(t, focus=3, extra='Offers', dialog=True, **over):
    """A page with a heading and a link, and beside them a window with two buttons, the focus on the first."""
    nodes = [root([1, 2, 6] if dialog else [1, 2]), node(1, 'heading', 'Shop'), node(2, 'link', extra)]
    if dialog: nodes += [node(6, 'dialog', 'Your age', childrenIx=[3, 4]), node(3, 'button', 'Enter'), node(4, 'genericContainer', childrenIx=[5]), node(5, 'link', 'Leave')]
    for n in nodes[1:]: n['uid'] = 100 + n['ix']      # the browser's number of a node is not its place in the tree
    return deepened(dict(snapshot(nodes, t), focusIx=focus, **over))


class TheDialogWithTheFocus(unittest.TestCase):
    def test_it_is_the_one_the_focus_is_in_though_it_is_not_modal(self):
        self.assertEqual(predict.dialog_with_the_focus(window(1))['name'], 'Your age')
        self.assertEqual(predict.dialog_with_the_focus(window(1, focus=6))['name'], 'Your age')

    def test_the_same_dialog_without_the_focus_is_none(self):
        self.assertIsNone(predict.dialog_with_the_focus(window(1, focus=2)))

    def test_a_focus_that_a_key_of_the_test_put_there_does_not_count(self):
        self.assertIsNone(predict.dialog_with_the_focus(window(1, why=['keydown'])))

    def test_nor_one_in_a_read_that_the_load_was_merged_into(self):
        self.assertIsNone(predict.dialog_with_the_focus(window(1, why=['keydown', 'loadComplete'])))

    def test_the_buffer_holds_the_dialog_and_what_is_in_it_alone(self):
        nodes = read_for_a_sweep(dict(window(1), rootedAt=106))
        self.assertEqual([(n['name'], n['depth']) for n in nodes], [('Your age', 0), ('Enter', 1), ('', 1), ('Leave', 2)])
        self.assertEqual(nodes[0]['url'], 'http://x/')


class TheSweepOfAPageWithAFocusedDialog(StandInNvda):
    def setUp(self):
        super().setUp()
        sys.modules['livepage'].LivePage = lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap={'nodes': session.dump()[0]})      # what is walked is the sweep's buffer of the tree, and not the tree
        self.records = []
        self.predictor = predict.Predictor(self.records.append)

    def read(self, *trees):
        for tree in trees: self.predictor.on_snapshot(tree)
        self.predictor.finish()
        return [r['lists']['links'] for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def test_the_load_is_swept_from_the_dialog(self):
        self.assertEqual(self.read(window(1)), [['Leave']])

    def test_it_is_not_told_to_be_nearly_empty(self):
        self.read(window(1))
        (load,) = [r for r in self.records if r['kind'] == 'sweep']
        self.assertTrue(load['tree']['dialogOnly'])
        self.assertNotIn('nearlyEmpty', load)

    def test_the_page_of_a_dialog_without_the_focus_is_swept_whole(self):
        self.assertEqual(self.read(window(1, focus=0)), [['Offers', 'Leave']])

    def test_the_focus_taken_out_before_the_first_key_leaves_the_dialog_as_what_was_read(self):
        self.assertEqual(self.read(window(1), window(2, focus=0)), [['Leave']])

    def test_nor_does_a_page_that_changes_behind_it_after_the_quiet(self):
        self.predictor.on_snapshot(window(1)); self.predictor.settle_states(QUIET)
        self.assertEqual(self.read(window(2000, focus=0, extra='New offers'), window(3000, focus=0, extra='New offers', why=['keydown'])), [['Leave']])

    def test_a_focus_the_page_put_elsewhere_leaves_the_page_to_be_read(self):
        self.assertEqual(self.read(window(1), window(2, focus=2)), [['Offers', 'Leave']])

    def test_a_second_dialog_after_the_first_closed_is_held_to_the_same_limit(self):
        self.predictor.on_snapshot(window(1)); self.predictor.settle_states(QUIET)
        self.predictor.on_snapshot(window(2, focus=0, dialog=False)); self.predictor.settle_states(QUIET)
        second = window(1 + predict.NOTICE_BEFORE_THE_READ_MS + 1, extra='Newsletter'); second['nodes'][3]['uid'] = 160
        self.assertEqual(self.read(second), [['Leave'], ['Offers']])

    def test_a_dialog_closed_again_leaves_the_page(self):
        self.assertEqual(self.read(window(1), window(2, focus=0, dialog=False)), [['Offers']])

    def test_a_dialog_that_took_the_focus_after_the_fleet_reads_is_not_the_page_s_reading(self):
        later = 1 + predict.NOTICE_BEFORE_THE_READ_MS + 1
        self.assertEqual(self.read(window(1, focus=0, dialog=False), window(later)), [['Offers']])

    def test_nor_one_that_took_it_after_the_page_went_quiet(self):
        self.predictor.on_snapshot(window(1, focus=0, dialog=False)); self.predictor.settle_states(QUIET)
        self.assertEqual(self.read(window(1 + predict.NOTICE_BEFORE_THE_READ_MS + 1)), [['Offers']])


if __name__ == '__main__': unittest.main()
