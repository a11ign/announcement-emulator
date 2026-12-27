"""A11-931: Chromium does not call a focusable box of no size off screen where a box that clips what it holds gives it a side (`predictor/off_screen.py` `widened_by_clipper`; 18116's links, 18659's radios). The page and its
snapshot (fixtures/a11-931, taken in Chromium 160.0.8195.19, window 1280x720) hold each such box beside the ones that stay off screen.

And a page that moves its track as a link takes the focus carries it out of the box that clips it before NVDA reads it (`carriedAway`, page_script.py `LISTENER`; 18633's carousel). The listener is run in a real browser,
and skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import gzip, json, os, pathlib, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree, cdp
import page_script
from predictor import off_screen

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-931', 'point-boxes.snap.json.gz')


class PointBoxes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(SNAPSHOT, 'rt') as f: cls.tree = axtree.Converter().convert(json.load(f))

    def node(self, name):
        node = next(n for n in self.tree['nodes'] if n.get('name') == name and n['state'].get('focusable'))
        self.assertTrue(off_screen.is_point(node), f'{name} is not a point')
        return node

    def is_off(self, name): return bool(self.node(name)['state'].get('offscreen'))

    def test_a_link_flush_with_the_top_of_a_clipping_box_is_on_the_screen(self):
        for name in ('Block link at the top', 'Inline link at the top'):
            with self.subTest(name): self.assertFalse(self.is_off(name))

    def test_a_radio_past_the_height_of_its_clipping_section_is_on_the_screen(self):
        self.assertFalse(self.is_off('Past the height of its section'))

    def test_a_button_that_nothing_clips_stays_off_the_screen(self):
        self.assertTrue(self.is_off('Nothing clips it'))

    def test_a_button_in_the_middle_of_a_clipping_box_stays_off_the_screen(self):
        self.assertTrue(self.is_off('In the middle of a clipping box'))

    def test_a_button_past_two_edges_of_its_clipping_box_stays_off_the_screen(self):
        self.assertTrue(self.is_off('Past two edges'))

    def test_a_link_at_the_edge_of_the_document_stays_off_the_screen(self):
        self.assertTrue(self.is_off('At the right edge of the document'))


NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The argument is the case: what the page does to the track as its second link takes the focus. A link is 200px wide, the box that clips them 400px, at the left of the window.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], CASE = process.argv[2];
const MOVES = {carried: -700, glides: -700, 'partly shown': -300, still: 0, scrolled: 0, 'no box': -1, 'other axis': -1, escapes: -700, framed: -700};
const PAGE = `<body style="margin:0"><div id="box" style="width:400px;overflow:hidden"><div id="track" style="display:flex;width:2000px">
  <a href="#a" style="flex:0 0 200px">one</a><a href="#b" id="two" style="flex:0 0 200px">two</a></div></div>`;
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  const framed = CASE === 'framed';
  await page.goto('data:text/html,' + encodeURIComponent(framed ? `<iframe srcdoc="${PAGE.replace(/"/g, '&quot;')}"></iframe>` : PAGE));
  if (framed) await page.frameLocator('iframe').locator('#two').waitFor();
  await (framed ? page.frames()[1] : page).evaluate(([how, by]) => {
    const track = document.getElementById('track'), two = document.getElementById('two');
    if (how === 'glides') track.style.transition = 'transform 2s';
    if (how === 'scrolled') { two.style.marginLeft = '600px'; return; }      // the browser scrolls the box to it, and no transform changes
    const box = document.getElementById('box');
    const wrap = css => { const each = document.createElement('div'); each.style.cssText = css; track.before(each); each.appendChild(track); };
    if (how === 'no box') { box.style.marginLeft = '100px'; wrap('display:contents;overflow:hidden'); }
    if (how === 'other axis') { box.style.cssText = 'width:400px;height:0;overflow-x:clip;overflow-y:visible'; }      // the links are below the box, and shown
    if (how === 'escapes') {      // the transform is outside the clipping box, which an absolute link with nothing positioned between them is not clipped by
      box.style.overflow = 'visible'; wrap('width:400px;height:20px;overflow:hidden'); two.style.cssText += ';position:absolute;left:900px;top:100px';
      two.addEventListener('focus', () => { box.style.transform = 'translateX(10px)'; }); return;
    }
    two.addEventListener('focus', () => { if (by) track.style.transform = `translateX(${by}px)`; });
  }, [CASE, MOVES[CASE]]);
  await page.keyboard.press('Tab'); await page.keyboard.press('Tab');
  await page.waitForTimeout(100);
  const answer = told.some(n => n.e === 'carried' && n.seq === told.filter(m => m.e === 'focusin').pop().seq);
  await browser.close();
  console.log(JSON.stringify({carried: answer, heard: told.filter(n => n.e === 'focusin').length}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class ATrackThePageMoves(unittest.TestCase):
    def carried(self, case):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER, case], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        self.assertEqual(got['heard'], 2, 'both links heard as they take the focus')
        return got['carried']

    def test_a_link_the_page_moves_out_of_its_box_at_once_is_carried_away(self):
        self.assertTrue(self.carried('carried'))

    def test_a_link_left_partly_shown_or_not_moved_is_not(self):
        for case in ('partly shown', 'still'):
            with self.subTest(case): self.assertFalse(self.carried(case))

    def test_a_link_in_a_frame_is_heard_and_looked_at_too(self):
        self.assertTrue(self.carried('framed'))

    def test_a_box_that_does_not_cut_the_link_off_is_not_counted(self):
        for case in ('no box', 'other axis', 'escapes'):
            with self.subTest(case): self.assertFalse(self.carried(case))

    def test_a_link_on_a_track_that_glides_or_that_the_browser_scrolls_to_is_not(self):
        for case in ('glides', 'scrolled'):
            with self.subTest(case): self.assertFalse(self.carried(case))


class CarriedAway(unittest.TestCase):
    def test_a_move_that_carried_the_element_away_is_off_the_screen_whatever_the_trees_show(self):
        self.assertTrue(off_screen.stays_off_screen([], {'uid': 1}, {'t': 0, 'carriedAway': True}))

    def test_without_it_the_trees_say_as_before(self):
        self.assertFalse(off_screen.stays_off_screen([], {'uid': 1}, {'t': 0}))

    def test_the_listeners_note_is_put_on_the_focus_that_waits_for_the_browser_and_is_not_told_on(self):
        told = []; c = cdp.Cdp.__new__(cdp.Cdp); c.outbox = []; c.out = threading.Lock(); c.on_event = told.append
        waiting = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); waiting['session'] = 's'
        other = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); other['session'] = 'another page'
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'carried', 'seq': 2})}})
        c._release(waiting); c._release(other)
        self.assertEqual([event.get('carriedAway') for event in told], [True, None])
        self.assertEqual([event['e'] for event in told], ['focusin', 'focusin'])


if __name__ == '__main__': unittest.main()
