"""A11-1064: a tree is dated by the start of its read, and its focus is of a later moment. 18654's load was read while the walk's first Tab came: the Tab put the focus in a cookie dialog, no key had been pressed when
the read began, and the page was swept as that dialog. The keys are now compared with the time of the move the tree shows, and the record of a load swept from a dialog says what it left out. The trees are the tests' own."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor.trees import tree_digest
from test_a11_935_focused_dialog import QUIET, window
from test_a11_946_focused_modal import PAGE, APageWithAFocusedModal, alone, key

DIALOG = ['Leave']
ENTER = 103      # the browser's number of the button in the dialog that the focus goes to


def numbered(snap):
    """The tree with the browser's numbers of the DOM nodes, which a focus move names."""
    for n in snap['nodes']: n['backendId'] = n['uid']
    return snap


def read(t, ms=0, **over):
    """A tree whose read began at `t` and took `ms`."""
    return numbered(dict(window(t, **over), ms=ms))


def moved(t, to=ENTER):
    return {'e': 'focusin', 't': t, 'url': 'http://x/', 'pageUrl': 'http://x/', 'page': 1, 'backendNodeId': to}


def loaded(): return read(1, focus=0, dialog=False)


class TheFocusOfATreeIsOfTheMoveItShows(APageWithAFocusedModal):
    def rooted(self):
        """What the record of the load says of the dialog it was swept from, else None."""
        (load,) = [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']
        return load['tree'].get('rooted')

    def test_a_tab_during_the_read_that_put_the_focus_in_the_dialog_leaves_the_page(self):
        self.see(loaded(), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [PAGE])
        self.assertIsNone(self.rooted())

    def test_a_focus_the_page_moved_before_the_key_of_the_same_read_is_the_dialog_s(self):
        self.see(loaded(), moved(460), key(472), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_focus_the_page_moved_in_before_the_key_stays_the_dialog_s_as_it_moves_to_the_same_element_again(self):
        self.see(loaded(), moved(450), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_move_to_another_element_does_not_date_the_focus(self):
        self.see(loaded(), key(472), moved(473, to=102), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_move_of_another_page_does_not_date_the_focus(self):
        self.see(loaded(), key(472), dict(moved(473), page=2), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_dialog_that_held_the_focus_in_an_earlier_tree_is_swept(self):
        self.see(read(100, ms=50), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])
        self.assertTrue(self.rooted()['seenBeforeKeys'])

    def test_a_dialog_with_no_key_at_all_is_swept(self):
        self.see(loaded(), moved(460), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])
        self.assertEqual(self.rooted(), {'seenBeforeKeys': True, 'outside': {'headings': 1, 'landmarks': 0, 'links': 1, 'formFields': 0, 'lists': 0, 'graphics': 0}})

    def test_the_key_and_the_move_in_one_millisecond_leave_the_page(self):
        self.see(loaded(), key(472), moved(472), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_focus_the_page_moved_in_before_the_key_stays_the_dialog_s_as_the_key_moves_it_on(self):
        self.see(loaded(), moved(460, to=105), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_a_move_outside_the_dialog_before_the_key_does_not_vouch_for_it(self):
        self.see(loaded(), moved(460, to=102), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_move_into_the_dialog_in_an_earlier_read_does_not_vouch_for_it(self):
        self.see(loaded(), moved(400, to=105), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_a_move_of_another_page_into_the_dialog_does_not_vouch_for_it(self):
        self.see(loaded(), dict(moved(460, to=105), page=2), key(472), moved(473), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_the_move_kept_of_several_is_the_last(self):
        self.see(loaded(), moved(450), key(472), moved(473), read(446, ms=247))
        self.assertEqual(self.predictor.pages[1].moved_during_read, {446: 473})

    def test_a_dialog_of_an_earlier_tree_is_swept_where_the_moves_are_told_after_the_tree(self):
        self.see(read(100, ms=50), read(446, ms=247), key(472), moved(473), QUIET)
        self.assertEqual(self.loads(), [DIALOG])

    def test_what_the_dialog_drew_by_the_key_s_read_is_listed(self):
        later = read(446, ms=247)
        next(n for n in later['nodes'] if n['ix'] == 5)['name'] = 'Stay'
        self.see(read(100, ms=50), key(472), moved(473), later, QUIET)
        self.assertEqual(self.loads(), [['Stay']])

    def test_a_move_told_after_its_tree_is_not_lost_to_the_moves_of_other_pages(self):
        self.see(loaded(), read(446, ms=247), key(472), moved(473))
        for t in range(700, 770): self.predictor.on_page_event(dict(key(t), page=2))
        self.see(QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_the_answer_is_the_same_once_the_move_is_no_longer_held(self):
        self.see(loaded(), key(472), moved(473), read(446, ms=247))
        for t in range(700, 770): self.predictor.on_page_event(dict(key(t), page=2))
        self.see(QUIET)
        self.assertEqual(self.loads(), [PAGE])

    def test_the_move_is_kept_as_it_is_heard_after_its_tree_and_as_the_tree_arrives(self):
        self.see(loaded(), read(446, ms=247), key(472), moved(473))
        self.assertEqual(self.predictor.pages[1].moved_during_read, {446: 473})
        self.setUp()
        self.see(loaded(), key(472), moved(473), read(446, ms=247))
        self.assertEqual(self.predictor.pages[1].moved_during_read, {446: 473})

    def test_a_new_document_keeps_nothing_of_the_one_before(self):
        reloaded = read(900, focus=0, dialog=False); reloaded['nodes'][0]['uid'] = 500
        self.see(read(100), key(472), moved(473), read(446, ms=247), reloaded)
        page = self.predictor.pages[1]
        self.assertEqual((page.moved_during_read, page.focused_dialogs), ({}, {}))


class WhatTheRecordOfADialogSSweepSays(APageWithAFocusedModal):
    rooted = TheFocusOfATreeIsOfTheMoveItShows.rooted

    def test_a_dialog_first_seen_after_the_first_key_is_told(self):
        """The record is worked out from the trees: here no move is heard, so the rule sweeps the dialog, and the record says no tree before the key vouches for it."""
        self.see(loaded(), key(472), read(446, ms=247), QUIET)
        self.assertEqual(self.loads(), [DIALOG])
        self.assertFalse(self.rooted()['seenBeforeKeys'])

    def test_a_read_that_ended_in_the_key_s_millisecond_does_not_vouch(self):
        self.see(read(400, ms=72), key(472), QUIET)
        self.assertEqual(self.loads(), [DIALOG])
        self.assertFalse(self.rooted()['seenBeforeKeys'])

    def test_each_kind_outside_the_dialog_is_counted_and_nothing_inside_it(self):
        snap = read(100)
        def add(ix, role): return {'ix': ix, 'uid': 200 + ix, 'role': role, 'name': role, 'depth': 1, 'childrenIx': [], 'state': {}}
        inside = [add(7, 'list'), add(8, 'image')]
        outside = [add(9 + n, role) for n, role in enumerate(('navigation', 'list', 'image', 'textField', 'heading'))]
        nodes = {n['ix']: n for n in snap['nodes']}
        nodes[0]['childrenIx'] = [1, 2, 6, *[n['ix'] for n in outside]]
        nodes[6]['childrenIx'] = [3, 4, *[n['ix'] for n in inside]]
        snap['nodes'] = [*[nodes[ix] for ix in (0, 1, 2, 6, 3, 4, 5)], *inside, *outside]      # depth first
        self.see(snap, QUIET)
        self.loads()
        self.assertEqual(self.rooted()['outside'], {'headings': 2, 'landmarks': 1, 'links': 1, 'formFields': 1, 'lists': 1, 'graphics': 1})

    def test_what_the_record_says_does_not_make_it_another_tree_to_walk(self):
        snap = dict(read(1), rootedAt=106)
        self.assertEqual(tree_digest(dict(snap, rooted={'seenBeforeKeys': False})), tree_digest(snap))

    def test_a_page_swept_whole_says_nothing_of_a_dialog(self):
        self.see(read(1, focus=0), QUIET)
        self.loads()
        self.assertIsNone(self.rooted())

    def test_a_tree_that_is_a_modal_dialog_alone_says_nothing_of_it(self):
        self.see(numbered(alone(2)), QUIET)
        self.loads()
        self.assertIsNone(self.rooted())


if __name__ == '__main__': unittest.main()
