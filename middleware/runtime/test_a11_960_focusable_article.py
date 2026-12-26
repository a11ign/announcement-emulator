"""A11-960: a focusable `<article>` is a document to NVDA, which says nothing of its focus in browse mode (`virtualBuffers/gecko_ia2.py` `_shouldIgnoreFocus`). NVDA+Tab, which is what the fleet's focus probe records
for each Tab, reads "<name>, document, focused, read only, <the set position>, ￼". The move is a stop of the walk, with none said (`stop_if_silent`), as the fleet's walk has it: a list of course cards had 11 that
the walk lacked.

The recording is of sample-suite/tests/misses/focusable-articles.spec.ts: a feed of three `<article tabindex="0">`, each with a link, the third of which adds three more as it takes the focus. Recorded without
`--report-focus`, so that each replay says which it is. The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import unittest

from predictor.predictor import Predictor
from test_lost_events import Predicting, focus, page_tree
from test_node_loss import node
from test_replay import HAVE, replay

RECORDING = 'misses/focusable-articles'
CARDS = [('Drawing from life', '1 of 3', 'Drawing details'), ('Glazing pots', '2 of 3', 'Glazing details'), ('Carving spoons', '3 of 6', 'Carving details'), ('Binding books', '4 of 6', 'Binding details')]


def moves_and_lost(*flags):
    records = sorted(replay(RECORDING, '--no-sweeps', *flags)['records'], key=lambda r: r['t'])
    return [r for r in records if r['kind'] == 'speech' and r['cause'] == 'focus'], [r for r in records if r['kind'] == 'lost']


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.moves, cls.lost = moves_and_lost('--report-focus')

    def test_each_card_is_one_stop_and_its_link_the_next(self):
        self.assertEqual([r['repeatFocus'].split(', ')[:2] for r in self.moves], [stop for name, _, link in CARDS for stop in ([name, 'document'], [link, 'link'])])

    def test_the_cards_words_are_nvdas_with_the_set_as_the_page_had_it(self):
        self.assertEqual([r['repeatFocus'] for r in self.moves[::2]], [f'{name}, document, focused, read only, {position}, ￼' for name, position, _ in CARDS])

    def test_nothing_is_said_as_a_card_takes_the_focus(self):
        self.assertEqual([r['utterances'] for r in self.moves[::2]], [[], [], [], []])

    def test_no_move_is_lost(self):
        self.assertEqual(self.lost, [])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ReplayOutsideAgreementMode(unittest.TestCase):
    def test_no_card_is_a_stop(self):
        moves, lost = moves_and_lost()
        self.assertEqual([r['node']['role'] for r in moves], ['link'] * 4)
        self.assertEqual([(r['element']['name'], r['cause']) for r in lost], [(name, 'silent') for name, _, _ in CARDS])


class ACardTheTreeShowedFirst(Predicting):
    """No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`, and `speak` is one that says nothing and records a stop only where `stop_if_silent` asks for one, as `Predictor.speak` does of a move NVDA
    says nothing on. `tries` counts how often the card was given to `speak` as a focus move."""
    def told(self, role, report_focus=True):
        self.predictor = Predictor(self.records.append, report_focus=report_focus)
        stops = []; self.tries = 0

        def speak(cause, t, page, node, action, stop_if_silent=False, **kwargs):
            self.tries += cause == 'focus' and node['name'] == 'Glazing pots'
            if cause == 'focus' and stop_if_silent and report_focus: stops.append(node['name']); return True

        self.predictor.speak = speak

        def focused(t, ix):
            snap = page_tree(t)
            snap['nodes'].append(node(3, role, 'Glazing pots', backendId=3))
            snap['nodes'][0]['childrenIx'].append(3)
            return dict(snap, focusIx=ix)

        for t, ix in ((1, 0), (10, 1), (1000, 3)): self.predictor.on_snapshot(focused(t, ix))      # the link first: the document's first focus is held back for its event
        self.hear(focus(1005, tag=role, names=['Glazing pots'], backendNodeId=3, axName='Glazing pots', axRole=role))
        self.predictor.on_snapshot(focused(1010, 3))
        self.predictor.finish()
        return stops, [(r['event'], r['cause']) for r in self.lost()]

    def test_it_is_told_once_and_not_lost(self):
        self.assertEqual(self.told('article'), (['Glazing pots'], []))

    def test_an_authored_document_is_told_so_too(self):
        self.assertEqual(self.told('document'), (['Glazing pots'], []))

    def test_any_other_silent_move_stays_lost(self):
        self.assertEqual(self.told('group'), ([], [('focusin', 'silent')]))

    def test_outside_agreement_mode_it_stays_lost_and_is_not_told_again(self):
        self.assertEqual(self.told('article', report_focus=False), ([], [('focusin', 'silent')]))
        self.assertEqual(self.tries, 1)      # the tree's own, and none for the event


if __name__ == '__main__': unittest.main()
