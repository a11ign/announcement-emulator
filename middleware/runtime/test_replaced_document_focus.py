"""A11-680: a focus move of a document that a reload replaced is never answered against the new document. The page script and the tree each say which document they are of (`doc`), and the predictor tells a move
from the trees of its own document, or loses it as `replaced`. Where either side says nothing, it behaves as before.

No NVDA: the predictor runs on the stand-ins of `test_focus_trees.py`."""
import json, os, shutil, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import incremental
import page_script
from predictor import trees
from test_cdp import A_PAGE
from test_focus_trees import Moving
from test_incremental import Browser, load
from test_lost_events import focus, focused

BUTTON = ('Reject and reload', 7)
CLOSED = dict(tag='button', names=['Reject and reload'], resolution='closed')      # the document went before the browser could be asked: no `backendNodeId`


def reload_move(t, doc='a'): return focus(t, doc=doc, **CLOSED)


class AMoveOfAReplacedDocument(Moving):
    def old_document(self, **extra): self.see(1, BUTTON, root=0, doc='a', **extra)

    def test_a_move_heard_before_the_new_tree_is_told_from_the_old_one_before_the_new_load(self):
        self.old_document(); self.hear(focused(5, 'Reject and reload', 7, doc='a'))
        self.see(10, BUTTON, root=50, doc='b'); self.see(20, BUTTON, root=50, doc='b')
        moves, counts, lost = self.told()
        self.assertEqual((moves, lost), ([(5, 'Reject and reload', None)], []))

    def test_a_move_the_browser_never_named_is_told_from_the_old_tree_by_name_when_it_is_still_waiting_at_the_replacement(self):
        self.old_document(); self.hear(reload_move(5))
        self.see(10, BUTTON, root=50, doc='b')
        self.assertEqual(self.told()[0], [(5, 'Reject and reload', None)])

    def test_a_move_heard_after_the_new_tree_is_lost_as_replaced_and_is_no_focus_of_the_new_page(self):
        self.old_document(); self.see(10, BUTTON, root=50, doc='b')
        self.hear(reload_move(5)); self.see(20, BUTTON, root=50, doc='b'); self.see(30, BUTTON, root=50, doc='b')
        moves, counts, lost = self.told()
        self.assertEqual((moves, counts[0], lost), ([], 1, [('replaced', None)]))

    def test_a_move_of_the_new_document_heard_before_its_first_tree_is_told_on_it(self):
        self.old_document(); self.hear(reload_move(15, doc='b'))
        self.see(10, BUTTON, root=50, doc='b'); self.see(20, BUTTON, root=50, doc='b')
        moves, counts, lost = self.told()
        self.assertEqual(([m[1] for m in moves], lost), (['Reject and reload'], []))

    def test_a_move_of_the_old_document_is_not_left_waiting_after_the_new_document_comes(self):
        self.old_document(); self.hear(reload_move(5)); self.see(900, root=50, doc='b')
        self.predictor.finish()
        self.assertEqual(self.predictor.events, [])

    def test_a_move_the_old_trees_do_not_hold_is_lost_as_replaced_at_the_replacement(self):
        self.old_document(); self.hear(focus(5, doc='a', tag='button', names=['Other'], resolution='closed'))
        self.see(10, BUTTON, root=50, doc='b'); self.see(20, BUTTON, root=50, doc='b')
        moves, counts, lost = self.told()
        self.assertEqual((moves, counts[0], lost), ([], 1, [('replaced', None)]))


class WithoutEvidence(Moving):
    """A recording from before `doc`, a frame's event, a tree read without the probe: the move goes as it did."""
    def run_case(self, event_doc, first_doc, second_doc):
        self.see(1, BUTTON, root=0, **({'doc': first_doc} if first_doc else {}))
        self.see(10, BUTTON, root=50, **({'doc': second_doc} if second_doc else {}))
        self.hear(focus(15, **CLOSED) if event_doc is None else reload_move(15, doc=event_doc)); self.see(20, BUTTON, root=50, **({'doc': second_doc} if second_doc else {}))
        return self.told()

    def test_a_move_with_no_doc_is_told_by_name_on_the_new_tree(self):
        self.assertEqual(self.run_case(None, 'a', 'b')[0][0][1], 'Reject and reload')

    def test_trees_with_no_doc_do_not_refuse_a_move_that_has_one(self):
        self.assertEqual(self.run_case('a', None, None)[0][0][1], 'Reject and reload')

    def test_the_new_tree_with_no_doc_does_not_refuse_it_either(self):
        self.assertEqual(self.run_case('a', 'a', None)[0][0][1], 'Reject and reload')


class ADigest(unittest.TestCase):
    def test_two_trees_that_differ_only_in_the_document_they_were_read_of_are_one_tree_to_a_walk(self):
        from test_lost_events import page_tree
        self.assertEqual(trees.tree_digest(dict(page_tree(1), doc='a')), trees.tree_digest(dict(page_tree(1), doc='b')))


class TheReader(unittest.TestCase):
    def read(self, reader, browser): return reader.read(browser.call_many, browser.context_of)

    def test_a_tree_read_with_the_probe_says_which_document_it_is_of(self):
        browser = Browser(load()); reader = incremental.Reader()
        self.assertEqual(self.read(reader, browser)['doc'], 'd1')

    def test_a_read_made_without_the_probe_does_not(self):
        browser = Browser(load()); reader = incremental.Reader()
        self.read(reader, browser); reader.skip = 1
        self.assertNotIn('doc', self.read(reader, browser))

    def test_a_new_document_is_named_by_its_own_probe(self):
        browser = Browser(load()); reader = incremental.Reader(); self.read(reader, browser)
        browser.probe['doc'] = 'd2'
        self.assertEqual(self.read(reader, browser)['doc'], 'd2')


LISTENER_DOCS = A_PAGE + r"""
const top_ = process.argv[4] !== 'frame';
for (const k of ['scrollX', 'scrollY', 'innerWidth', 'innerHeight']) globalThis[k] = 0;
globalThis.top = top_ ? globalThis : {};
const link = element('a', {}, [text('Law')]);
for (const handler of handlers.focusin) handler({isTrusted: true, target: link, composedPath: () => [link]});
for (const handler of handlers.keydown) handler({isTrusted: true, key: 'a', code: 'KeyA', target: link, composedPath: () => [link]});
const probe = JSON.parse(globalThis.__aeProbe(true, -1));
console.log(JSON.stringify({events: told.filter(n => n.e === 'focusin' || n.e === 'keydown').map(n => [n.e, n.doc ?? null]), probe: probe.doc}));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class ThePageScript(unittest.TestCase):
    def heard(self, where):
        out = subprocess.run(['node', '-e', LISTENER_DOCS, page_script.LISTENER, '[]', 'html', where], capture_output=True, text=True, timeout=60)
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        return json.loads(out.stdout)

    def test_a_focus_and_a_key_of_the_top_window_carry_the_document_the_probe_names(self):
        got = self.heard('top')
        self.assertTrue(got['probe'])
        self.assertEqual(got['events'], [['focusin', got['probe']], ['keydown', got['probe']]])

    def test_an_event_of_a_frame_carries_none(self):
        self.assertEqual(self.heard('frame')['events'], [['focusin', None], ['keydown', None]])


if __name__ == '__main__': unittest.main()
