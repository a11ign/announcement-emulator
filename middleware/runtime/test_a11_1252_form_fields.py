"""python3 -m unittest test_a11_1252_form_fields      (from middleware/runtime)

A11-1252: the form-field walk of today's captures presses no `collapsed` control, so that a finished walk back ends in the tail check, as the fleet's does since A11-808 (screenreader-worker `forwardWalkAfter`).
The keys and the lists are written from that rule, over a stand-in for the walker."""
import pathlib, sys, types, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'q3'))
import sweep
from test_sweep_from_the_end import FAR, StandInWalker

# from the end: two controls back to the top; from the top, and so from the middle of the page, a `collapsed` button and one more
BACK, ON = ['Last, button', 'Menu, button, collapsed'], ['Menu, button, collapsed', 'Shown by it, button', 'Last, button']


def form_fields(leaf_walks=True, plan=None):
    """The keys of the form-field walk, and its list."""
    w = StandInWalker({'shift+f': BACK, 'f': ON})
    w.d = types.SimpleNamespace(census=lambda: {}, caret=lambda: (0, 0), b=types.SimpleNamespace())      # what the probe of a `collapsed` control asks of the caret: it stands on an empty line, which is not looked for
    w.driver = types.SimpleNamespace(line_at=lambda document, offset: (0, 0, ''))
    ahead = {}
    structure, _ = sweep.structure_sweep(w, FAR, leaf_walks=leaf_walks, plan=plan, before=lambda kind: ahead.setdefault(kind, len(w.pressed)))
    begun = ahead['formField']
    after = [at for at in ahead.values() if at > begun]
    return w.pressed[begun:min(after, default=len(w.pressed))], structure['formFields']


class TheFormFieldWalk(unittest.TestCase):
    def test_a_finished_walk_back_is_followed_by_the_tail_check_which_adds_no_row_from_the_middle(self):
        w_keys, found = form_fields()
        self.assertEqual(w_keys[:6], ['control+end', 'shift+f', 'shift+f', 'shift+f', 'control+end', 'shift+f'])      # the walk back, and the step back of the check
        self.assertNotIn('Shown by it, button', found[:len(BACK)])
        self.assertEqual(found[:len(BACK)], BACK)

    def test_no_collapsed_control_is_pressed(self):
        self.assertNotIn('enter', form_fields()[0])

    def test_a_walk_the_plan_cut_goes_on_as_the_plan_says(self):
        keys, found = form_fields(plan={'caps': {'formField': 1}, 'forward': {'formField': 'fromHere'}})
        self.assertEqual(keys, ['control+end', 'shift+f', 'f'])
        self.assertEqual(found, ['Last, button', 'Menu, button, collapsed'])

    def test_without_leaf_walks_the_keys_are_the_older_protocols(self):
        keys, _ = form_fields(leaf_walks=False)
        self.assertEqual(keys[0], 'shift+f')
        self.assertEqual([key for key in keys if key == 'control+end'], [])
        self.assertIn('enter', keys)


if __name__ == '__main__': unittest.main()
