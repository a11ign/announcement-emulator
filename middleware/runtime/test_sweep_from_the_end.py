"""A11-738: the fleet's leaf sweeps (headings, form fields, graphics, links) press Control+End, walk backwards once, and then walk forward as `forwardWalkAfter` says (screenreader-worker `src/sweep-walk-plan.ts`,
`src/capture-probes.ts` `walkSweep`, capture protocol 30 and after), where Foresay's went back from wherever the read-through ended and then forward over the whole page. The middleware's sweep walks as the fleet's does;
the q3 tools, which read the captures of older protocols, keep the old walk.

The walk's decisions are tested as data, its presses with a stand-in for the walker, and what NVDA says walking backwards from the end of a page with NVDA's own code, where it is installed (`setup.sh`, or the bundle)."""
import gzip, json, os, subprocess, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'q3'))
import sweep
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

FIXTURES = os.path.join(HERE, 'fixtures')
FAR = 1e12      # a deadline that does not come


class TheWalkThatFollowsTheBackwardOne(unittest.TestCase):
    def test_a_leaf_sweep_that_reached_the_top_checks_the_tail_and_one_that_hit_its_cap_goes_on_from_the_top(self):
        for kind in sweep.LEAF_SWEEP_TYPES:
            self.assertEqual(sweep.forward_walk_after(kind, 'exhausted', True), 'tail', kind)
            self.assertEqual(sweep.forward_walk_after(kind, 'cap', True), 'fromTop', kind)

    def test_anything_else_goes_on_from_where_the_caret_is(self):
        for stop in ('deadline', 'error', 'silent', 'repeat', 'focusModeStuck', 'channelReset', None): self.assertEqual(sweep.forward_walk_after('link', stop, True), 'fromHere', stop)

    def test_a_sweep_that_did_not_start_at_the_end_or_that_is_a_container_goes_on_from_where_the_caret_is(self):
        self.assertEqual(sweep.forward_walk_after('link', 'exhausted', False), 'fromHere')
        for kind in ('landmark', 'list', 'frame'): self.assertEqual(sweep.forward_walk_after(kind, 'exhausted', True), 'fromHere', kind)

    def test_the_leaf_types_are_the_workers(self):
        self.assertEqual(sweep.LEAF_SWEEP_TYPES, ('heading', 'formField', 'graphic', 'link'))

    def test_a_silent_first_step_with_nothing_found_is_tried_again_and_no_other_is(self):
        self.assertTrue(sweep.should_recover_silence('silent', 0, 0))
        self.assertTrue(sweep.should_recover_silence('silent', None, 0))
        for stop, steps, found in (('silent', 1, 0), ('silent', 0, 1), ('exhausted', 0, 0), ('deadline', 0, 0)): self.assertFalse(sweep.should_recover_silence(stop, steps, found), (stop, steps, found))


class StandInWalker:
    """What `Walker` is to the sweep: a key is pressed, and what it made NVDA say is in `log`. `says[key]` is what the presses of that key say, in order, and what it says past them is the end of the page."""
    def __init__(self, says):
        self.says = {k: list(v) for k, v in says.items()}; self.log = []; self.pressed = []

    def perform(self, key):
        self.pressed.append(key)
        said = self.says.get(key)
        self.log.append(said.pop(0) if said else ('no previous ' if key.startswith('shift+') else 'no next ') + 'link')
        return self.log[-1]


def walk(says, label='link', on_item=None):
    w = StandInWalker(says); out = []
    prev, nxt, extra = sweep.walk_sweep(w, label, 'shift+k', 'k', out, set(), on_item, FAR)
    return w.pressed, out, prev, nxt, extra


class TheOnlyElementOfItsTypeUnderTheCaret(unittest.TestCase):
    """A11-819 in the worker: a link that ends the page is where Control+End puts the caret, and a walk back skips what holds the caret."""
    def walk_a_page_that_counts(self, links, says):
        w = StandInWalker(says); w.d = types.SimpleNamespace(census=lambda: {'link': links}); out = []
        _, _, extra = sweep.walk_sweep(w, 'link', 'shift+k', 'k', out, set(), None, FAR)
        return extra['forward'], out

    def test_a_walk_back_that_recorded_nothing_on_a_page_that_counts_one_goes_on_from_the_top(self):
        self.assertEqual(self.walk_a_page_that_counts(1, {'k': ['Only, link'] * 2}), ('fromTop', ['Only, link']))      # the first `k` is the step off the top, recorded nowhere

    def test_a_page_that_counts_none_keeps_the_tail(self):
        self.assertEqual(self.walk_a_page_that_counts(0, {})[0], 'tail')

    def test_a_walk_back_that_recorded_one_keeps_the_tail(self):
        self.assertEqual(self.walk_a_page_that_counts(2, {'shift+k': ['One, link']})[0], 'tail')
        self.assertEqual(sweep.forward_walk_after('link', 'exhausted', True, found=1, census=2), 'tail')


class ThePressesOfALeafSweep(unittest.TestCase):
    def test_it_goes_to_the_end_walks_back_to_the_top_steps_to_the_last_element_once_unrecorded_and_goes_on(self):
        pressed, found, prev, nxt, extra = walk({'shift+k': ['Two, link', 'One, link'], 'k': ['Three, link']})
        self.assertEqual(pressed, ['control+end', 'shift+k', 'shift+k', 'shift+k', 'control+end', 'shift+k', 'k', 'k'])
        self.assertEqual(found, ['Two, link', 'One, link', 'Three, link'])
        self.assertEqual((prev['stop'], nxt['stop'], extra['forward'], extra['anchored'], extra['prevCount']), ('exhausted', 'exhausted', 'tail', True, 2))

    def test_a_walk_that_hit_its_cap_goes_on_from_the_top_of_the_page(self):
        many = [f'Link {i}, link' for i in range(sweep.MAX_SWEEP_STEPS + 1)]
        pressed, found, prev, nxt, extra = walk({'shift+k': many, 'k': ['Link 0, link']})
        self.assertEqual((prev['stop'], extra['forward']), ('cap', 'fromTop'))
        self.assertEqual(pressed[:2], ['control+end', 'shift+k'])
        self.assertEqual(pressed[sweep.MAX_SWEEP_STEPS + 1:sweep.MAX_SWEEP_STEPS + 3], ['escape', 'control+home'])
        self.assertEqual(found[0], 'Link 0, link')

    def test_a_walk_that_stopped_for_any_other_reason_goes_on_from_where_it_is_with_no_key_between(self):
        w = StandInWalker({'shift+k': ['One, link', '', 'Two, link']})
        out = []
        prev, nxt, extra = sweep.walk_sweep(w, 'link', 'shift+k', 'k', out, set(), None, FAR)
        self.assertEqual((prev['stop'], extra['forward']), ('silent', 'fromHere'))
        self.assertEqual(w.pressed, ['control+end', 'shift+k', 'shift+k', 'k'])

    def test_a_silent_first_step_is_tried_again_after_escape_and_the_end(self):
        w = StandInWalker({'shift+k': ['', 'Two, link', 'One, link']}); out = []
        prev, nxt, extra = sweep.walk_sweep(w, 'link', 'shift+k', 'k', out, set(), None, FAR)
        self.assertEqual(w.pressed[:6], ['control+end', 'shift+k', 'escape', 'control+end', 'shift+k', 'shift+k'])
        self.assertEqual(out[:2], ['Two, link', 'One, link'])
        self.assertEqual(extra['silentRecovery'], {'tried': True, 'recovered': True})

    def test_a_sweep_that_acts_on_what_it_reads_goes_on_from_where_it_is_and_not_from_the_tail(self):
        pressed, found, prev, nxt, extra = walk({'shift+k': ['Two, link', 'One, link'], 'k': ['Two, link', 'Three, link']}, label='formField', on_item=lambda phrase: None)
        self.assertEqual((extra['forward'], extra['anchored']), ('fromHere', True))
        self.assertEqual(pressed, ['control+end', 'shift+k', 'shift+k', 'shift+k', 'k', 'k', 'k'])

    def test_a_container_sweep_is_not_anchored_and_walks_as_it_did(self):
        w = StandInWalker({'shift+l': ['Two, list', 'One, list'], 'l': ['One, list', 'Two, list']})
        collected, mark = sweep.collect_by_type(w, 'shift+l', 'l', 'list', FAR, leaf_walk=True)
        self.assertEqual(w.pressed, ['shift+l', 'shift+l', 'shift+l', 'l', 'l', 'l'])
        self.assertEqual((mark['forward'], mark['anchored']), ('fromHere', False))
        self.assertEqual(collected, ['Two, list', 'One, list'])


class TheOldWalkIsTheDefault(unittest.TestCase):
    def test_it_goes_back_from_where_the_caret_is_and_then_forward_over_the_page_with_no_key_between(self):
        w = StandInWalker({'shift+k': ['Two, link', 'One, link'], 'k': ['One, link', 'Two, link', 'Three, link']})
        collected, mark = sweep.collect_by_type(w, 'shift+k', 'k', 'link', FAR)
        self.assertEqual(w.pressed, ['shift+k', 'shift+k', 'shift+k', 'k', 'k', 'k', 'k'])
        self.assertEqual(collected, ['Two, link', 'One, link', 'Three, link'])
        self.assertEqual((mark['prevCount'], mark['prevStop'], mark['nextStop']), (2, 'exhausted', 'exhausted'))
        self.assertNotIn('forward', mark)

    def test_the_structure_sweep_takes_the_old_walk_unless_asked_for_the_new(self):
        for leaf_walks, first in ((False, ['shift+h']), (True, ['control+end', 'shift+h'])):
            w = StandInWalker({}); sweep.structure_sweep(w, FAR, leaf_walks=leaf_walks)
            self.assertEqual(w.pressed[:len(first)], first, leaf_walks)


SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import axtree, sweeper
from predictor import nvda
tree = axtree.Converter().convert(json.load(gzip.open(sys.argv[1], 'rt')))
found = sweeper.sweep_snapshot(dict({k: v for k, v in tree.items() if k != 'topLinks'}, sel=None, t=0), nvda.boot_nvda())
print(json.dumps({'links': found['lists']['links'], 'walks': found['walks'], 'stops': found['stops']}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    """`fixtures/scrolled-top-link/tree.json.gz`: a banner with a navigation list of three links, a main, and a footer (content info) of three links."""
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(FIXTURES, 'scrolled-top-link', 'tree.json.gz')], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_the_links_are_in_reverse_document_order_and_the_last_of_the_page_is_the_tail_that_ends_the_list(self):
        self.assertEqual(self.found['links'], ['Privacy, link', 'About the station, link', 'banner landmark, Main, navigation landmark, Charts, link', 'Storms, link', 'Tides, link', 'Accessibility, link'])

    def test_a_footer_link_is_said_as_NVDA_says_it_walking_back_from_the_end_without_the_footer_it_is_already_in(self):
        self.assertNotIn('content info landmark, About the station, link', self.found['links'])
        self.assertTrue(all('content info' not in phrase for phrase in self.found['links']))

    def test_the_walks_carry_what_the_captures_sweep_marks_carry(self):
        link = self.found['walks']['link']
        self.assertEqual((link['forward'], link['anchored'], link['prevStop'], link['nextStop']), ('tail', True, 'exhausted', 'exhausted'))
        self.assertEqual((link['prevStopPhrase'], link['nextStopPhrase']), ('Tides, link', 'Accessibility, link'))
        self.assertEqual(self.found['walks']['landmark']['forward'], 'fromHere')
        self.assertFalse(self.found['walks']['landmark']['anchored'])
        self.assertEqual(self.found['stops']['link'], ['exhausted', 'exhausted'])


if __name__ == '__main__': unittest.main()
