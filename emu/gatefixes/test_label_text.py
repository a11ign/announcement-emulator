"""A11-832: a visible label with no accessible text does not name its control (NVDA 2026.2, #19409): the control's own name is then always reported. The rules for "text" are NVDA's textFromIAccessible.cpp."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import standin

TEXT = {'role': 'staticText', 'name': 'Email'}


def always_reports_its_name(*label_content, **label):
    """Whether NVDA is told to always report the name of a text field named by `aria-label`, whose <label> holds `label_content`."""
    children = [{**node, 'ix': ix, 'depth': node.get('depth', 2)} for ix, node in enumerate(label_content, start=3)]
    tree = [{'ix': 0, 'depth': 0, 'role': 'rootWebArea', 'name': 'page'},
            {'ix': 1, 'depth': 1, 'role': 'textField', 'name': 'Your address', 'nameFrom': 'attribute', 'state': {'focusable': True}, 'labelledByIx': [2]},
            {'ix': 2, 'depth': 1, 'role': 'labelText', **label}, *children]
    builder = standin.Builder(standin.build_platform_tree(tree)); builder.build()
    return builder.buf.by_id[(1, 1)].attrs.get('alwaysReportName') == 'true'


class ALabelNamesItsControl(unittest.TestCase):
    def test_when_it_has_text(self):
        self.assertFalse(always_reports_its_name(TEXT))

    def test_when_the_text_is_deeper_in_it(self):
        self.assertFalse(always_reports_its_name({'role': 'genericContainer'}, {**TEXT, 'depth': 3}))

    def test_when_it_holds_only_a_named_image(self):
        self.assertFalse(always_reports_its_name({'role': 'image', 'name': 'Envelope'}))

    def test_when_it_is_empty_and_has_a_name_or_a_description_of_its_own(self):
        self.assertFalse(always_reports_its_name(name='Email'))
        self.assertFalse(always_reports_its_name(description='Where we write to you'))


class ALabelDoesNotNameItsControl(unittest.TestCase):
    def test_when_all_it_held_is_aria_hidden(self):      # what is `aria-hidden` is not in the tree
        self.assertTrue(always_reports_its_name())

    def test_when_it_holds_only_white_space(self):
        self.assertTrue(always_reports_its_name({'role': 'staticText', 'name': ' \u00a0\n'}))

    def test_when_it_holds_only_an_image_with_no_name(self):
        self.assertTrue(always_reports_its_name({'role': 'image'}))

    def test_when_its_text_is_in_a_part_with_live_off(self):
        self.assertTrue(always_reports_its_name({'role': 'genericContainer', 'liveStatus': 'off'}, {**TEXT, 'depth': 3}))

    def test_when_it_is_invisible(self):
        self.assertTrue(always_reports_its_name(TEXT, state={'invisible': True}))


if __name__ == '__main__': unittest.main()
