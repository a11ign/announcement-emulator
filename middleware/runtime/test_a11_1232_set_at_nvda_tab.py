"""A11-1232: NVDA+Tab asks the element live (`source/core.py:1036` empties the cache after every pump), so a set that grew before it was pressed is said with its new size there, while the focus announcement keeps the size at the focus
(A11-991, predictor/as_at_focus.py). NVDA+Tab's moment is the page's `reading`, and what the set held then is what the tree in force at it shows.

The run through the predictor needs the emulator's virtualenv and NVDA's source (`setup.sh`, or the bundle)."""
import json, os, subprocess, unittest

from predictor import as_at_focus
from test_a11_991_set_at_focus import feed
from test_replay import DOWNLOADS, HAVE, HERE, PYTHON

SAY = """import json, sys
sys.path[:0] = [sys.argv[1], sys.argv[1] + '/../../emu']
from predictor.predictor import Predictor
from test_a11_991_set_at_focus import feed

def tree(t, items, focused):
    snap = feed(t, items, items)
    for node in snap['nodes']:
        node.setdefault('state', {}); node['depth'] = min(node['ix'], 2)
        if node['role'] == 'listItem': node['state']['focusable'] = True; node.update(role='radioButton', checked='false', name=f'Card {node["ix"] - 1}', nameFrom='attribute')
    if focused: snap['nodes'][focused]['state']['focused'] = True
    return dict(snap, focusIx=focused, url='http://x/', title='Feed', page=1, sel=None)

said = []
for read_at, counted in ((1050, None), (1200, None), (1200, 6)):      # the tree with the second batch has been read before NVDA+Tab's moment (1150), or only after it; with the page's count at that moment, or without
    records = []
    predictor = Predictor(records.append, sweeps=False, report_focus=True)
    predictor.on_snapshot(tree(0, 3, 0))
    predictor.on_page_event({'e': 'focusin', 't': 1000, 'page': 1, 'url': 'http://x/', 'pageUrl': 'http://x/', 'backendNodeId': 4, 'tag': 'li', 'ofKind': 3, 'reading': {'e': 'reading', 't': 1150, 'ended': 'still', **({} if counted is None else {'ofKind': counted})}})
    predictor.on_snapshot(tree(read_at, 6, 4))
    predictor.finish()
    said.append([(r['text'], r['repeatFocus']) for r in records if r.get('cause') == 'focus' and r.get('kind') == 'speech'])
print(json.dumps(said))"""


def asked(trees, reading_at, counted=None):
    """Whether the third card, which `trees[-1]` has in a set of 6, is in that set at the question. `counted`: how many cards the page counted with the reading; at the focus it counted 3."""
    reading = {'t': reading_at, **({} if counted is None else {'ofKind': counted})}
    event = {'t': 100, 'ofKind': 3, **({} if reading_at is None else {'reading': reading})}
    return as_at_focus.set_grown_by_the_question(trees, trees[-1]['nodes'][4], event)


class TheSetAtTheQuestion(unittest.TestCase):
    TREES = [feed(50, 3, 3), feed(120, 6, 6)]

    def test_a_set_read_as_grown_before_the_reading_is_grown_at_the_question(self):
        self.assertTrue(asked(self.TREES, 200))

    def test_a_set_not_read_as_grown_by_then_is_not(self):
        self.assertFalse(asked(self.TREES, 125))      # the read that shows it ends at 130

    def test_the_page_s_count_at_the_reading_tells_a_growth_no_tree_had_by_then(self):
        self.assertTrue(asked(self.TREES, 125, counted=6))

    def test_and_one_that_came_after_the_question_though_a_tree_read_by_then_has_it(self):
        self.assertFalse(asked(self.TREES, 200, counted=3))

    def test_cards_too_few_for_the_growth_do_not_account_for_it(self):
        self.assertFalse(asked(self.TREES, 125, counted=5))

    def test_with_no_reading_the_question_is_taken_at_the_focus(self):
        self.assertFalse(asked(self.TREES, None))

    def test_with_no_tree_read_by_the_reading_it_is_not(self):
        self.assertFalse(asked(self.TREES, 55))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Spoken(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SAY, str(HERE)], capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.before_the_question, cls.after_the_question, cls.counted = json.loads(out.stdout.splitlines()[-1])

    def test_the_announcement_keeps_the_size_at_the_focus_and_nvda_tab_says_the_grown_one(self):
        [(announced, repeated)] = self.before_the_question
        self.assertIn('3 of 3', announced)
        self.assertIn('3 of 6', repeated)

    def test_nvda_tab_says_the_grown_size_where_only_the_page_s_count_had_it_by_then(self):
        [(announced, repeated)] = self.counted
        self.assertIn('3 of 3', announced)
        self.assertIn('3 of 6', repeated)

    def test_a_set_that_grew_after_the_question_is_the_old_one_in_both(self):
        [(announced, repeated)] = self.after_the_question
        self.assertIn('3 of 3', announced)
        self.assertIn('3 of 3', repeated)


if __name__ == '__main__': unittest.main()
