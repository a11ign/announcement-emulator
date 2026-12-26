"""A11-627: a frame with nothing in it that can take the focus (an embedded video, an advertisement) takes the focus itself on a Tab. No element of it gets a `focusin`, so the page's listener never heard it; the frame's own
window now tells it (cdp.py), as a move to the frame's document. NVDA says nothing as it gets there (its buffer holds no text for the frame's document), and NVDA+Tab, which is what the fleet's focus probe records for
each Tab, reads "<the frame's title>, document, focused, read only, ￼". The move is a stop of the walk, with none said (`stop_if_silent`), as the fleet's walk has it: gao.gov, nist.gov, energy.gov and census.gov each
had one that the walk lacked.

The recording is of sample-suite/tests/misses/frame-document-focus.spec.ts: a button, a frame with nothing to focus (the document `Intro video`, in an iframe titled `Video player`), a frame that holds a button, a button. The replay needs the
emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import unittest

from predictor.predictor import Predictor
from test_lost_events import Predicting, focus, page_tree
from test_node_loss import node
from test_replay import HAVE, replay

RECORDING = 'misses/frame-document-focus'


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = replay(RECORDING, '--no-sweeps', '--report-focus')
        cls.records = sorted(out['records'], key=lambda r: r['t'])
        cls.moves = [r for r in cls.records if r['kind'] == 'speech' and r['cause'] == 'focus']

    def test_the_frame_is_a_stop_and_the_one_that_holds_a_control_is_not_a_second_stop(self):
        self.assertEqual([r['repeatFocus'] for r in self.moves], ['Before the video, button, focused', 'Intro video, document, focused, read only, ￼', 'Sign up, button, focused', 'After the video, button, focused'])

    def test_nothing_is_said_as_the_frame_takes_the_focus(self):
        self.assertEqual([r['utterances'] for r in self.moves], [['Before the video, button'], [], ['Newsletter, frame, Sign up, button'], ['After the video, button']])

    def test_no_move_is_lost(self):
        self.assertEqual([r for r in self.records if r['kind'] == 'lost'], [])


class AFrameOutsideAgreementMode(Predicting):
    """No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`. A frame's document is told to a test's own report by no one: the move says nothing there."""
    def told(self, report_focus, **event):
        self.predictor = Predictor(self.records.append, report_focus=report_focus)
        self.predictor.speak = lambda *args, **kwargs: None
        snap = page_tree(1)
        snap['nodes'].append(node(7, 'rootWebArea', 'Intro video', htmlTag='#document', backendId=7))
        snap['nodes'][0]['childrenIx'].append(7)
        self.predictor.on_snapshot(snap)
        self.hear(focus(5, tag='html', names=['Intro video'], backendNodeId=7, axName='Intro video', axRole='rootWebArea', **event))
        for t in (10, 20): self.predictor.on_snapshot(page_tree(t))
        stats = self.predictor.finish()
        return stats['focusEvents'], [(r['event'], r['cause']) for r in self.lost()]

    def test_the_move_is_not_heard_at_all(self):
        self.assertEqual(self.told(False, frame=True), (0, []))

    def test_in_agreement_mode_it_is_heard(self):
        self.assertEqual(self.told(True, frame=True), (1, [('focusin', 'silent')]))      # the stand-in says nothing and has no NVDA+Tab words, as a move NVDA says nothing on and the browser has none for

    def test_any_other_move_is_heard_either_way(self):
        self.assertEqual(self.told(False), (1, [('focusin', 'silent')]))


if __name__ == '__main__': unittest.main()
