"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_unexplained_split.py'   (from the repository root)"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unexplained_split as us

SEARCH_SHUT = 'Search, button, focused, collapsed'


def capture(changes=(), focus=(), transcript=()):
    return {'interaction': {'stateChanges': [{'control': c, 'after': a} for c, a in changes], 'focusOrder': list(focus)}, 'transcript': list(transcript)}


class TheNameOfAStop(unittest.TestCase):
    def test_it_is_what_stands_before_the_role_after_the_containers_said_on_the_way_in(self):
        self.assertEqual(us.name_of('main landmark, list, with 3 items, Show links, button, focused, collapsed'), 'showlinks')

    def test_a_name_cut_short_loses_its_dots(self):
        self.assertEqual(us.name_of('Mechanical Engi..., check box, focused, not checked'), 'mechanicalengi')


class WhatTheFleetOpened(unittest.TestCase):
    def test_a_control_its_probes_pressed_open_and_one_its_walk_says_open(self):
        fleet = capture(changes=[('Level, button, collapsed', 'Level, button, focused, expanded'), ('Menu, button, collapsed', 'Menu, button, focused, collapsed')],
                        focus=['Departments, button, focused, expanded', 'About, link, focused, linked', 'Level, button, focused, expanded'])
        self.assertEqual(us.opened_controls(fleet), ['Level', 'Departments'])

    def test_a_capture_with_no_interaction_opened_nothing(self):
        self.assertEqual(us.opened_controls({}), [])


class UnderADialog(unittest.TestCase):
    SAID = ['Privacy, dialog, focused', 'AGREE, button, focused']

    def test_a_dialog_the_fleet_never_names(self):
        self.assertTrue(us.under_a_dialog(self.SAID, capture(transcript=['Skip to content, link'])))

    def test_one_the_fleet_names_too_is_not_one(self):
        self.assertFalse(us.under_a_dialog(self.SAID, capture(focus=['Privacy, dialog, focused'])))

    def test_a_walk_with_no_dialog_is_under_none(self):
        self.assertFalse(us.under_a_dialog(['Skip to content, link, focused'], capture()))


class WhyAUnitIsPageState(unittest.TestCase):
    def why(self, expected, said=(SEARCH_SHUT,), dialog=False, shown=()): return us.why(expected, list(said), dialog, set(shown))

    def test_under_the_dialog_every_unit_is(self):
        self.assertEqual(self.why('Home, link, focused', dialog=True), us.DIALOG)

    def test_the_control_the_fleet_had_open_is(self):
        self.assertEqual(self.why('Search, button, focused, expanded'), us.HAD_OPEN)

    def test_one_both_walks_say_open_is_not(self):
        self.assertIsNone(self.why('Search, button, focused, expanded', said=['Search, button, focused, expanded']))

    def test_what_only_pressing_shows_is_behind_it(self):
        self.assertEqual(self.why('Physics, check box, focused, not checked', shown=['physics']), us.BEHIND)

    def test_what_nothing_proves_is_ours(self):
        self.assertIsNone(self.why('Physics, check box, focused, not checked'))
        self.assertIsNone(self.why('document, focused, read only, blank', shown=['physics']))


if __name__ == '__main__': unittest.main()
