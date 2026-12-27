"""A11-1027: the page says whether the focused element stood wholly outside the window once the browser had scrolled to it (`outsideWindow`, page_script.py `LISTENER`). The trees are read after the focus has moved
on, so a link left of the page (18146) beside a block that slides on, and one in a header fixed above the window while the page scrolls (18705), looked as if something had brought them in. The listener is run in a
real browser, and skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp, page_script
from predictor import off_screen
from test_round3_tab_stops import button, tree_of

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The second argument is the case. The page is taller than the window, and the second Tab reaches `#two`.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], CASE = process.argv[2];
const AT = {left: 'position:absolute;left:-300px;top:10px', above: 'position:fixed;left:10px;top:-60px', right: 'position:fixed;left:5000px;top:10px', below: 'position:fixed;left:10px;top:5000px',
  inside: '', partly: 'position:absolute;left:-30px;top:10px', scrolled: 'position:absolute;left:10px;top:3000px', skip: 'position:absolute;left:-300px;top:10px', left_again: 'position:absolute;left:-300px;top:10px',
  no_size: 'position:absolute;left:-300px;top:10px;width:0;height:0;overflow:hidden', faked: 'position:absolute;left:-300px;top:10px', no_frames: 'position:absolute;left:-300px;top:10px', smooth_box: 'position:absolute;left:10px;top:3000px', smooth: 'position:absolute;left:10px;top:3000px', framed: 'position:absolute;left:-300px;top:10px'};
const PAGE = `<body style="margin:0;height:4000px"><style>${CASE === 'smooth' ? 'html{scroll-behavior:smooth}' : CASE === 'smooth_box' ? '#box{height:100px;overflow:auto;position:relative;scroll-behavior:smooth}' : ''}#two{display:block;width:200px;height:20px}${CASE === 'skip' ? '#two:focus{left:10px!important}' : ''}</style>
  <a href="#a">one</a><div id="box"><a href="#b" id="two" style="${AT[CASE]}">two</a></div></body>`;
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  if (CASE === 'no_frames') await session.send('Page.addScriptToEvaluateOnNewDocument', {source: 'window.requestAnimationFrame = false'});
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  const framed = CASE === 'framed';
  await page.goto('data:text/html,' + encodeURIComponent(framed ? `<iframe srcdoc="${PAGE.replace(/"/g, '&quot;')}"></iframe>` : PAGE));
  if (framed) await page.frameLocator('iframe').locator('#two').waitFor();
  if (CASE === 'left_again') await page.evaluate(() => { document.addEventListener('focusin', e => { if (e.target.id === 'two') e.target.blur(); }); });
  if (CASE === 'faked') await page.evaluate(() => { window.requestAnimationFrame = () => 0; });
  await page.keyboard.press('Tab'); await page.keyboard.press('Tab');
  await page.waitForTimeout(200);
  const moves = told.filter(n => n.e === 'focusin');
  const outside = told.some(n => n.e === 'outside' && n.seq === moves[moves.length - 1].seq);
  await browser.close();
  console.log(JSON.stringify({outside, heard: moves.length}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class WhereTheFocusedElementStood(unittest.TestCase):
    def outside(self, case):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER, case], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        self.assertEqual(got['heard'], 2, 'both links heard as they take the focus')
        return got['outside']

    def test_a_link_past_any_edge_of_the_window_is_told_as_outside_it(self):
        for case in ('left', 'above', 'right', 'below'):
            with self.subTest(case): self.assertTrue(self.outside(case))

    def test_a_link_in_the_window_or_partly_in_it_is_not(self):
        for case in ('inside', 'partly'):
            with self.subTest(case): self.assertFalse(self.outside(case))

    def test_a_skip_link_its_focus_style_shows_and_a_link_the_browser_scrolls_to_are_not(self):
        for case in ('skip', 'scrolled'):
            with self.subTest(case): self.assertFalse(self.outside(case))

    def test_nothing_is_told_of_one_the_focus_has_left_of_one_of_no_size_or_of_one_in_a_frame(self):
        for case in ('left_again', 'no_size', 'framed'):
            with self.subTest(case): self.assertFalse(self.outside(case))

    def test_a_link_the_browser_is_still_scrolling_to_smoothly_is_not(self):
        for case in ('smooth', 'smooth_box'):
            with self.subTest(case): self.assertFalse(self.outside(case))

    def test_a_page_with_no_requestAnimationFrame_is_still_heard(self):
        self.assertFalse(self.outside('no_frames'))

    def test_a_page_that_replaces_requestAnimationFrame_changes_nothing(self):
        self.assertTrue(self.outside('faked'))


class TheNote(unittest.TestCase):
    def test_it_is_put_on_the_focus_that_waits_for_the_browser_and_is_not_told_on(self):
        told = []; c = cdp.Cdp.__new__(cdp.Cdp); c.outbox = []; c.out = threading.Lock(); c.on_event = told.append
        waiting = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); waiting['session'] = 's'
        other = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); other['session'] = 'another page'
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'outside', 'seq': 2})}})
        c._release(waiting); c._release(other)
        self.assertEqual([event.get('outsideWindow') for event in told], [True, None])
        self.assertEqual([event['e'] for event in told], ['focusin', 'focusin'])


def stop(off=True, top=0, **other):
    """The link the focus is on (1), off the screen where `off`, beside a block (2) that is off it unless `other` says it is on, in a window scrolled to `top`."""
    link = button(1, 'Arts', state={'offscreen': True} if off else {}, location={'left': -270, 'top': 10, 'width': 100, 'height': 20})
    block = button(2, 'Slides', state={} if other.get('slid') else {'offscreen': True})
    return dict(tree_of(link, block, t=other.get('t', 1)), viewport={'pageX': 0, 'pageY': top, 'clientWidth': 1920, 'clientHeight': 1080})


def told(*trees, note=True):
    return off_screen.stays_off_screen(list(trees), trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1, **({'outsideWindow': True} if note else {})})


class TheRule(unittest.TestCase):
    def test_a_link_that_a_block_slid_on_beside_is_off_the_screen(self):
        trees = stop(), stop(slid=True, t=200)
        self.assertTrue(told(*trees))
        self.assertFalse(told(*trees, note=False), 'without the note, as before')

    def test_one_in_a_header_while_a_tree_was_read_in_the_middle_of_a_scroll_is_off_the_screen(self):
        trees = stop(top=336), stop(top=0, slid=True, t=200)
        self.assertTrue(told(*trees))
        self.assertFalse(told(*trees, note=False))

    def test_one_with_no_tree_after_the_move_is_off_the_screen(self):
        self.assertTrue(told(stop()))
        self.assertFalse(told(stop(), note=False))

    def test_one_a_tree_of_the_move_has_on_the_screen_is_left_to_the_trees(self):
        self.assertFalse(told(stop(), stop(off=False, t=200)))
        self.assertFalse(told(stop(off=False), stop(slid=True, t=200)))
        self.assertFalse(told(stop(off=False)))

    def test_one_the_tree_after_no_longer_has_is_left_to_the_trees(self):
        self.assertFalse(told(stop(), dict(stop(t=200), nodes=stop()['nodes'][:1])))

    def test_no_tree_before_the_move_says_nothing(self):
        self.assertFalse(off_screen.stays_off_screen([stop(t=200)], stop()['nodes'][1], {'t': 10, 'outsideWindow': True}))


if __name__ == '__main__': unittest.main()
