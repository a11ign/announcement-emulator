"""A11-844: of the targets of `aria-labelledby`, NVDA asks for one and takes the first (getLabelInfo, gecko_ia2.cpp:274-301 at release-2026.3.2). Chromium lists them in the order the page wrote, and leaves out
the control itself and what is not in the accessibility tree, which the tree reader (middleware/runtime/axtree.py) keeps, the second as -1."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import standin

NOT_IN_TREE = -1
DROPPED = 99      # a place no node of the page has
TEXT_LABEL, BARE_LABEL, CONTROL = 1, 3, 4      # the places of the nodes in `buffer_of`'s page: a label with text, one whose content is all `aria-hidden`, and the control they stand before


def buffer_of(targets, control, *inside):
    """The builder of a page whose `control` is labelled by `targets`, with both lists of the relation as the tree reader writes them."""
    nodes = [{'depth': 0, 'role': 'rootWebArea', 'name': 'page'},
             {'depth': 1, 'role': 'labelText'}, {'depth': 2, 'role': 'staticText', 'name': 'Email'},
             {'depth': 1, 'role': 'labelText'},
             {'depth': 1, 'nameFrom': 'relatedElement', 'labelledByIx': targets, **control}, *inside]
    tree = [{**node, 'ix': ix} for ix, node in enumerate(nodes)]
    for target in targets:
        if target not in (NOT_IN_TREE, DROPPED): tree[target].setdefault('labelForIx', []).append(CONTROL)
    builder = standin.Builder(standin.build_platform_tree(tree)); builder.build()
    return builder


def control_attrs(builder): return builder.buf.by_id[(1, CONTROL)].attrs


def always_reports_its_name(*targets):
    field = {'role': 'textField', 'name': 'Your address', 'state': {'focusable': True}}
    return control_attrs(buffer_of(list(targets), field)).get('alwaysReportName') == 'true'


class TheFirstTargetIsTheLabel(unittest.TestCase):
    def test_a_label_with_text_before_one_without(self):
        self.assertFalse(always_reports_its_name(TEXT_LABEL, BARE_LABEL))

    def test_a_label_without_text_before_one_with(self):
        self.assertTrue(always_reports_its_name(BARE_LABEL, TEXT_LABEL))


class WhatChromiumLeavesOutIsPassedOver(unittest.TestCase):
    def test_a_target_not_in_the_tree_after_the_label(self):
        self.assertFalse(always_reports_its_name(TEXT_LABEL, NOT_IN_TREE))

    def test_a_target_not_in_the_tree_before_the_label(self):
        self.assertFalse(always_reports_its_name(NOT_IN_TREE, TEXT_LABEL))

    def test_a_target_dropped_from_the_tree_the_emulator_was_given(self):      # the sweep drops `aria-hidden` nodes and renumbers nothing (predictor/trees.py `without_aria_hidden`)
        self.assertFalse(always_reports_its_name(DROPPED, TEXT_LABEL))

    def test_the_control_itself_before_its_labels(self):
        self.assertTrue(always_reports_its_name(CONTROL, BARE_LABEL, TEXT_LABEL))

    def test_the_control_itself_and_no_other(self):
        self.assertTrue(always_reports_its_name(CONTROL))


class TheLabelInsideItsControl(unittest.TestCase):
    INNER = CONTROL + 1

    def labelled_by_content(self, *targets):
        group = {'role': 'group', 'name': 'Delivery'}
        builder = buffer_of(list(targets), group, {'depth': 2, 'role': 'heading'}, {'depth': 3, 'role': 'staticText', 'name': 'Delivery'})
        return control_attrs(builder).get('labelledByContent') == 'true'

    def test_counts_when_it_is_the_first_target(self):
        self.assertTrue(self.labelled_by_content(self.INNER, TEXT_LABEL))

    def test_does_not_count_when_it_is_a_later_one(self):
        self.assertFalse(self.labelled_by_content(TEXT_LABEL, self.INNER))


class ATablesSummary(unittest.TestCase):
    def summary_written(self, *targets):
        table = {'role': 'table', 'name': 'Opening hours'}
        builder = buffer_of(list(targets), table)
        return any(getattr(kid, 'text', None) == 'Opening hours' for kid in builder.buf.by_id[(1, CONTROL)].kids)

    def test_is_left_out_when_the_first_target_is_a_label_with_text(self):
        self.assertFalse(self.summary_written(TEXT_LABEL, BARE_LABEL))

    def test_is_written_when_the_first_target_has_no_text(self):
        self.assertTrue(self.summary_written(BARE_LABEL, TEXT_LABEL))


if __name__ == '__main__': unittest.main()
