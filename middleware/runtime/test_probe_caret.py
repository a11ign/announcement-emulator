"""A11-765: the form-field probe (Enter on a control announced `collapsed`, NVDA+Tab, Escape) leaves the caret where it was.

18439's backward walk stopped after 6 of its 33 form fields: the probe's Enter was refused (a sweep is made from a tree, with no browser), NVDA's fall-through took the caret to the tree's own focus, a button near the top of the
page, and the next `shift+f` said "no previous form field". The fleet's browser focuses the control and leaves the caret on it, so its walk went on backwards. Stand-ins for the buffer: nothing of NVDA runs."""
import os, pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / 'q3'))
import sweep

LINES = [(0, 10, 'Skip, button\n'), (10, 40, 'Select country, combo box, collapsed\n'), (40, 60, 'Refund policy, button\n')]


class Doc:
    def __init__(self, caret): self.sel = [caret, caret]; self.b = self
    def caret(self): return tuple(self.sel)
    def place_caret(self, text):
        for start, end, line in LINES:
            if text in line: self.sel = [start, start]; return
        raise RuntimeError('marker not found')


class Driver:
    def __init__(self): self.set_to = []
    @staticmethod
    def line_at(b, offset): return next(line for line in LINES if line[0] <= offset < line[1])
    def set_caret(self, b, offset): self.set_to.append(offset); b.sel = [offset, offset]


class Walker:
    """A walker whose Enter, with no browser to take it, puts the caret on the tree's own focus (offset 0)."""
    def __init__(self, caret, moved_by=('enter',)):
        self.d = Doc(caret); self.driver = Driver(); self.keys = []; self.moved_by = moved_by
    def perform(self, key):
        self.keys.append(key)
        if key in self.moved_by: self.d.sel = [0, 0]
        return ''


class Probe(unittest.TestCase):
    def test_the_caret_is_where_it_was_after_the_probe(self):
        w = Walker(caret=10)
        self.assertTrue(sweep.disclosure_probe(w, 'Select country, combo box, collapsed, US'))
        self.assertEqual(w.keys, ['enter', 'nvda+tab', 'escape'])
        self.assertEqual(w.d.caret(), (10, 10))

    def test_a_caret_the_probe_did_not_move_is_not_set_again(self):
        w = Walker(caret=10, moved_by=())
        sweep.disclosure_probe(w, 'Select country, combo box, collapsed, US')
        self.assertEqual((w.d.caret(), w.driver.set_to), ((10, 10), []))

    def test_a_control_that_is_not_collapsed_is_not_probed_and_the_caret_stays(self):
        w = Walker(caret=40)
        self.assertIsNone(sweep.disclosure_probe(w, 'Refund policy, button'))
        self.assertEqual((w.keys, w.d.caret()), ([], (40, 40)))

    def test_a_caret_with_no_line_text_is_left_alone(self):
        w = Walker(caret=10); w.d.sel = [10, 10]
        sweep.put_caret_back(w, (10, ''))
        self.assertEqual((w.d.caret(), w.driver.set_to), ((10, 10), []))

    def test_the_same_offset_on_another_line_is_looked_for_by_its_text(self):
        w = Walker(caret=10, moved_by=())
        sweep.put_caret_back(w, (10, 'Refund policy, button\n'))
        self.assertEqual(w.d.caret(), (40, 40))


if __name__ == '__main__': unittest.main()
