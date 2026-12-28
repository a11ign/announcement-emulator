"""A11-1093: a stop NVDA reached by its own Tab is told as `setFocus()` leaves the element, not as the browser's later Tab does.

After Control+Home NVDA's Tab focuses the node after its caret itself (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2), and Chromium's focus action is `element->Focus(FocusParams(kUserGesture))`
(ax_node_object.cc `OnNativeFocusAction`, 159.0.8154.6): the selection is restored (`kRestore`), where a Tab resets it and so selects a field's text (html_input_element.cc `UpdateSelectionOnFocus`). The test's
browser is not moved, so the stop can be answered from a tree read after the browser's own next Tab reached the element: that arrival lends the stop nothing.

`fixtures/a11-1093/first-stop/nvda.json` is what the fleet's NVDA 2026.3.2 said of the Tab stops of `sample-suite/pages/a11-1093/first-stop/` (jobs fj-20261228T185704Z-142fe3 and fj-20261228T191014Z-01b512, two boxes, both
passes alike). The trees here are of the test's own, shaped like those pages. Real NVDA runs (ADR 0021)."""
import json, os, unittest

from predictor.tabs import before_the_browser_reaches
from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import URL, focusin, node, page, run, tab

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-1093', 'first-stop', 'nvda.json'), encoding='utf-8') as f: NVDA = json.load(f)

DESCRIBED = {'description': 'opens the handbook', 'descriptionFrom': 'ariaDescribedBy'}


def top_link(): return node(1, 'link', 'Top of the page', focusable=True)


def field(**extra): return node(2, 'textField', 'Crate', focusable=True, value='parser', state={'editable': True}, **extra)


def handbook(**extra): return node(2, 'link', 'Handbook', focusable=True, url=URL + '#handbook', **extra)


def first_stop(records): return [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['node']['uid'] == 102]


def answered_late(body, arrived):
    """What NVDA+Tab says at the first stop of a page whose first Tab the browser takes to its top link, where no tree answers that move until the browser's second Tab has reached the element: `arrived` is `body` as
    that tree has it."""
    return first_stop(run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('page', tab(300)), ('page', focusin(2, 301)), ('snap', page(*arrived, focus=2, t=350)), reportFocus=True))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheStopNvdasTabReached(unittest.TestCase):
    def test_a_fields_text_is_not_selected_by_it(self):
        """18151: `parser`, where a Tab of the browser's says `selected parser`."""
        said = answered_late((top_link(), field()), (top_link(), field(textSelStart=0, textSelEnd=6)))
        self.assertEqual(said, NVDA['field'][:1])

    def test_a_description_the_browsers_tab_brought_is_not_said(self):
        """18180: the page describes the element only where it heard the Tab, which NVDA does not send on."""
        self.assertEqual(answered_late((top_link(), handbook()), (top_link(), handbook(**DESCRIBED))), NVDA['keyed'][:1])

    def test_where_the_tests_focus_follows_nvdas_the_description_of_any_focus_is_said(self):
        """`followNvdaFocus`: the browser's focus goes where NVDA's does, so what the page gives at that focus is there to read."""
        body = (top_link(), handbook())
        arrival = dict(focusin(2, 201), axName='Handbook', axDescription='opens the handbook', axDescriptionFrom='ariaDescribedBy')
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', arrival), ('snap', page(top_link(), handbook(**DESCRIBED), focus=2, t=250)), reportFocus=True)
        self.assertEqual(first_stop(records), NVDA['described'][:1])


def tree(t, focus, *uids, mark=''):
    """A tree read at `t` that holds the nodes `uids`, the browser's focus on `focus`."""
    return {'t': t, 'focusIx': focus, 'mark': mark, 'nodes': [{'ix': uid, 'uid': uid} for uid in (0, *uids)]}


class TheTreeThatTellsIt(unittest.TestCase):
    def test_the_answering_tree_where_the_browser_has_not_reached_the_element(self):
        trees = [tree(1, 0, 2), tree(2, 1, 1, 2)]
        self.assertIs(before_the_browser_reaches(trees, trees[1], 2), trees[1])

    def test_the_newest_earlier_tree_that_has_the_element_without_the_focus(self):
        trees = [tree(1, 0, 2), tree(2, 1, 1, 2), tree(3, 0, 1), tree(4, 2, 2), tree(5, 2, 2)]
        self.assertIs(before_the_browser_reaches(trees, trees[4], 2), trees[1])

    def test_no_tree_read_after_the_answering_one(self):
        trees = [tree(1, 0, 2), tree(2, 2, 2), tree(3, 0, 2)]
        self.assertIs(before_the_browser_reaches(trees, trees[1], 2), trees[0])

    def test_the_answering_tree_where_no_other_has_the_element_without_the_focus(self):
        trees = [tree(1, 0, 1), tree(2, 2, 2)]
        self.assertIs(before_the_browser_reaches(trees, trees[1], 2), trees[1])


if __name__ == '__main__': unittest.main()
