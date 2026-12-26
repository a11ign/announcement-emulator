"""A11-791 (P3b): where the fleet's read-through ends decides whether the first item of a backward sweep says the landmark it leaves.

A sweep of the fleet's presses Control+End and walks backwards (`q3/sweep.py` `walk_sweep`). NVDA speaks the container a move enters, and the container it was in is the one where the caret stood. On 18513, 18140 and 18105 the
fleet's buffer ends in lines outside the footer (`clickable`, `blank`), so the first element back from the end is announced with its footer (`content info landmark, Information for..., heading, level 2`). Foresay's tree for
those pages has no node after the footer, the caret stands inside it, and the first item is said bare. The sweep is NVDA's own code and is right in both cases: this pins what it does with a page of our own, so that a fix
on the tree side (a node after the footer) is known to turn the first item into the fleet's, and a change to the sweep does not turn it the other way.

`fixtures/a11-791/footer-last.html` is a made-up page: a banner with a navigation list of three links, a main, and a footer (content info) of three links, the last thing on it. `block-after-footer.html` is the same with one
empty block, which the page's script listens for a click on, after the footer. Each `.snap.json.gz` is the tree of its page as the middleware keeps it (`axtree.Converter` over the DevTools tree; the block's node is added by hand,
as the page has no browser here to make it).
"""
import json, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

FIXTURES = os.path.join(HERE, 'fixtures', 'a11-791')

SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import sweeper
from predictor import nvda
snap = json.load(gzip.open(sys.argv[1], 'rt'))
found = sweeper.sweep_snapshot(snap, nvda.boot_nvda())
print(json.dumps({'links': found['lists']['links'], 'walks': found['walks']}))"""


def sweep_of(page):
    out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(FIXTURES, page + '.snap.json.gz')], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.splitlines()[-1])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheFirstItemBackFromTheEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.footer_last, cls.block_after = sweep_of('footer-last'), sweep_of('block-after-footer')

    def test_a_footer_that_is_the_last_thing_on_the_page_says_its_last_link_without_the_footer(self):
        self.assertEqual(self.footer_last['links'][0], 'Privacy, link')

    def test_a_block_after_the_footer_puts_the_caret_outside_it_and_the_last_link_is_said_with_the_footer(self):
        self.assertEqual(self.block_after['links'][0], 'content info landmark, Accessibility, link')

    def test_the_last_link_moves_from_the_end_of_the_list_to_its_start_and_no_other_link_changes(self):
        """Without the block the last link is the one the tail step reaches, so it ends the list; with it the backward walk reaches it first."""
        bare = self.footer_last['links']
        self.assertEqual(bare[-1], 'Accessibility, link')
        self.assertEqual(self.block_after['links'][1:], bare[:-1])

    def test_both_walks_go_back_to_the_top_and_end_where_the_fleet_ends_a_sweep_that_reached_it(self):
        for found in (self.footer_last, self.block_after):
            link = found['walks']['link']
            self.assertEqual((link['forward'], link['anchored'], link['prevStop']), ('tail', True, 'exhausted'))


if __name__ == '__main__': unittest.main()
