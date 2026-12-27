"""A11-1042: an `aria-modal` dialog that holds the focus as the page loads is what is read. The fleet's worker holds its Escape for a dialog that was open when the capture began, unless the focus is in a field that takes
typing, so NVDA reads that dialog's buffer alone, and a key the test pressed before the page went quiet changes nothing. The trees are the tests' own."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import modals
from test_a11_935_focused_dialog import QUIET, window
from test_a11_946_focused_modal import PAGE, APageWithAFocusedModal, key, report

DIALOG = ['Leave']


def on_a_field(t, extra='Offers', **field):
    """The window with the focus on its first control, made to be `field`."""
    snap = window(t, extra=extra)
    next(n for n in snap['nodes'] if n['ix'] == 3).update(field)
    return snap


class TheStartDialog(APageWithAFocusedModal):

    def test_a_focused_modal_at_the_load_is_what_is_read(self):
        self.see(window(1, focus=0, dialog=False), report(2), window(3), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_key_before_the_quiet_does_not_change_it(self):
        self.see(window(1, focus=0, dialog=False), report(2), window(3), key(4), window(5, why=['keydown']), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_modal_closed_before_the_swept_tree_leaves_the_page(self):
        self.see(report(1), window(2), report(3, modal=False), window(4, focus=0, dialog=False), QUIET)
        self.assertEqual(self.loads(), [['Offers']])

    def test_a_focus_that_came_into_the_modal_after_a_key_leaves_the_page(self):
        self.see(window(1, focus=0, dialog=False), key(2), report(3), window(4, why=['keydown']), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_new_document_does_not_keep_the_dialog_of_the_one_before(self):
        reloaded = window(3, focus=0, dialog=False, extra='New offers'); reloaded['nodes'][0]['uid'] = 500
        then = window(5, why=['keydown'], extra='New offers'); then['nodes'][0]['uid'] = 500
        self.see(report(1), window(2), QUIET, reloaded, key(4), then, QUIET)
        self.assertEqual(self.loads(), [DIALOG, ['New offers', 'Leave']])

    def test_a_modal_the_focus_never_entered_leaves_the_page(self):
        self.see(report(1, inside=False), window(2, focus=0), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_modal_that_opens_after_the_fleet_reads_leaves_the_page(self):
        later = 1 + modals.NOTICE_BEFORE_THE_READ_MS + 1
        self.see(window(1, focus=0, dialog=False), report(later), window(later), QUIET)
        self.assertEqual(self.loads(), [['Offers']])

    def test_a_key_that_opens_a_second_dialog_keeps_the_first(self):
        second = window(5, why=['keydown'])
        second['nodes'] = [dict(n, childrenIx=[1, 2, 6, 7]) if n['ix'] == 0 else n for n in second['nodes']] + [{'ix': 7, 'uid': 107, 'role': 'dialog', 'name': 'More', 'depth': 1, 'childrenIx': [], 'state': {}}]
        second['focusIx'] = 7
        self.see(report(1), window(2), key(4, 'Enter'), second, QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_tab_out_of_a_dialog_keeps_it(self):
        self.see(window(2), key(4), window(5, focus=2, why=['keydown']), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_dialog_the_key_closed_leaves_the_page(self):
        closed = window(5, focus=0, dialog=False, why=['keydown'])
        closed['nodes'][0]['childrenIx'] = [1, 2, 7, 8, 9, 10, 11, 12]      # what the page shows in the dialog's place: a tree with less than the one before is not the load's (A11-740)
        closed['nodes'] += [{'ix': ix, 'uid': 200 + ix, 'role': 'link', 'name': f'Deal {ix}', 'depth': 1, 'childrenIx': [], 'state': {}} for ix in range(7, 13)]
        self.see(window(2), key(4, 'Enter'), closed, QUIET)
        self.assertEqual(self.loads(), [['Offers', *[f'Deal {ix}' for ix in range(7, 13)]]])

    def test_a_focus_in_a_field_that_takes_typing_leaves_the_page(self):
        fields = {'text input': {'role': 'textField', 'htmlTag': 'input', 'inputType': 'text', 'state': {'editable': True}},
                  'number input': {'role': 'spinButton', 'htmlTag': 'input', 'inputType': 'number'},
                  'editing host': {'role': 'genericContainer', 'htmlTag': 'div', 'state': {'editable': True}},
                  'select shown as a list': {'role': 'listBox', 'htmlTag': 'select'},
                  'textarea with a role of its own': {'role': 'log', 'htmlTag': 'textarea'},
                  'password input with a role of its own': {'role': 'group', 'htmlTag': 'input', 'inputType': 'password'},
                  'application': {'role': 'application', 'htmlTag': 'div'},
                  'authored slider': {'role': 'slider', 'htmlTag': 'div'}}
        for name, field in fields.items():
            with self.subTest(name):
                self.setUp()
                self.see(report(1), on_a_field(2, **field), QUIET)
                self.assertEqual(self.loads(), [PAGE])

    def test_a_focus_on_a_control_that_takes_no_typing_is_the_dialog_s(self):
        controls = {'checkbox': {'role': 'checkBox', 'htmlTag': 'input', 'inputType': 'checkbox'},
                    'range input': {'role': 'slider', 'htmlTag': 'input', 'inputType': 'range'},
                    'a part of a date field': {'role': 'spinButton'}}
        for name, control in controls.items():
            with self.subTest(name):
                self.setUp()
                self.see(report(1), on_a_field(2, **control), QUIET)
                self.assertEqual(self.loads(), [DIALOG])

    def test_a_dialog_that_is_not_modal_is_read_with_the_focus_in_a_field(self):
        self.see(on_a_field(1, role='textField', htmlTag='input', inputType='text', state={'editable': True}), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_key_does_not_bring_back_a_modal_whose_field_had_the_focus(self):
        self.see(report(1), window(2), on_a_field(3, role='textField', state={'editable': True}), key(4), window(5, why=['keydown']), QUIET)
        self.assertEqual(self.loads(), [PAGE])


if __name__ == '__main__': unittest.main()
