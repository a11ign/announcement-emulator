"""A11-891: NVDA speaks an alert through its alert handler (`event_alert`) as well as through its live regions, and 2026.3.2 has it speak the headings, lists, list items and paragraphs inside.

Chromium raises the alert event for an alert that is new to its tree (`ui/accessibility/ax_event_generator.cc` at 153.0.8010.12, 156.0.8078.4, 159.0.8154.6 and 160.0.8195.19): one added (`OnAtomicUpdateFinished`),
one shown (`OnIgnoredChanged`), or a node that has become one (`OnRoleChanged`), and not for text put into one. `fixtures/a11-891` holds a recording of each case."""
import os, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame_tree
from predictor import trees
from predictor import page as predictor_page
from predictor.predictor import Predictor
from test_replay import HAVE, replay_file

FIXTURES = os.path.join(HERE, 'fixtures', 'a11-891')


def records(name): return replay_file(os.path.join(FIXTURES, f'{name}.jsonl.gz'), '--no-sweeps')['records']


def said(name, cause='alert'): return [r['utterances'] for r in records(name) if r['kind'] == 'speech' and r['cause'] == cause]


class TheAlertsOfATree(unittest.TestCase):
    def test_an_alert_the_page_hides_from_a_screen_reader_is_not_one(self):
        nodes = [{'ix': 0, 'uid': 0, 'role': 'rootWebArea', 'childrenIx': [1, 2]}, {'ix': 1, 'uid': 1, 'role': 'alert', 'ariaHidden': 1}, {'ix': 2, 'uid': 2, 'role': 'alert', 'backendId': 9}]
        self.assertEqual(list(trees.alerts_of({'nodes': nodes, 'focusIx': -1})), [9])

    def test_a_frames_nodes_are_told_from_the_pages(self):
        self.assertEqual(trees.frames_of({'nodes': [{'uid': 3}, {'uid': frame_tree.FRAME_BASE * 2 + 3}]}), {0, 2})


class StandInPage:
    """The predictor's bookkeeping of alerts, without NVDA: `say` stands for what it speaks."""
    def __init__(self):
        self.page = predictor_page.Page(0); self.spoken = []
        self.predictor = types.SimpleNamespace(pages={0: self.page}, speak=lambda cause, t, *rest: self.spoken.append(t), node_info=lambda node: None)

    def tree(self, t, ms, *alerts):
        nodes = [{'ix': 0, 'uid': 0, 'role': 'rootWebArea', 'childrenIx': list(range(1, len(alerts) + 1))}, *({'ix': i + 1, 'uid': uid, 'role': 'alert'} for i, uid in enumerate(alerts))]
        Predictor.alert_the_new(self.predictor, self.page, {'t': t, 'ms': ms, 'nodes': nodes, 'focusIx': -1}, t)

    def appears(self, t): Predictor.note_alert(self.predictor, {'page': 0, 't': t})


class AnAlertThatThePageSawAppear(unittest.TestCase):
    def test_a_tree_that_shows_it_answers_for_it_though_its_read_began_just_before(self):
        for told_first in (True, False):
            page = StandInPage()
            if told_first: page.appears(101)
            page.tree(100, 5, 7)
            if not told_first: page.appears(101)
            self.assertEqual((page.page.unseen_alerts, page.spoken), ([], [100]))

    def test_it_is_kept_where_the_tree_read_began_before_it_and_shows_no_new_alert(self):
        page = StandInPage(); page.appears(101); page.tree(100, 5)
        self.assertEqual([e['t'] for e in page.page.unseen_alerts], [101])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Alerts(unittest.TestCase):
    def test_an_added_alert_is_spoken_with_its_heading_its_list_and_each_item_in_order(self):
        (utterances,), = [said('added')]
        self.assertEqual(utterances, ['alert', 'Error List, heading, level 2', 'list', 'level 1, list item, 1 of 3', 'list item, 2 of 3, level 1', 'list item, 3 of 3, level 1'])

    def test_a_hidden_alert_that_is_shown_is_spoken_with_its_paragraph(self):
        self.assertEqual(said('shown'), [['alert, Your session has expired']])

    def test_text_put_into_an_alert_is_said_by_the_live_region_alone(self):
        self.assertEqual(said('text'), [])
        self.assertEqual(said('text', 'live'), [['Enter an email address']])

    def test_an_alert_with_a_description_speaks_only_its_focusable_parts(self):
        self.assertEqual(said('description'), [['alert, Your card was declined', 'Try again, button']])

    def test_an_alert_that_holds_the_focus_adds_nothing(self):
        self.assertEqual(said('focused'), [])
        self.assertEqual(said('focused', 'focus'), [['Try again, button']])

    def test_an_alert_that_ends_a_test_before_its_tree_is_read_is_still_heard(self):
        self.assertEqual(said('closing'), [['Enter an email address']])
        self.assertEqual([r['flag'] for r in records('closing') if r['kind'] == 'flag'], [])


if __name__ == '__main__': unittest.main()
