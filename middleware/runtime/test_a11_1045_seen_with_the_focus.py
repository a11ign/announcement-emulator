"""A11-1045: Chromium scrolls a focused element into view, and NVDA is told its state as the page then is. A tree may be read only before the Tab and after the next one has scrolled back, so the page says at the frame
after the focus that the window scrolled the element in (`scrolledTo`, page_script.py `LISTENER`). The listener is run in a real browser, and skips where node, playwright (`pnpm --dir middleware install`) or a
Chromium is missing."""
import json, os, pathlib, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp, page_script
from predictor import off_screen
from test_round3_tab_stops import button, tree_of

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The second argument is the case. A first Tab reaches `#one`, in the window; a second reaches `#two`, below it unless the case says otherwise.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], CASE = process.argv[2];
const BELOW = 'position:absolute;left:10px;top:3000px';
const TWO = {inside: '', past_the_right: 'position:absolute;left:5000px;top:10px', fixed_below: 'position:fixed;left:10px;top:3000px', no_size: BELOW + ';width:0;height:0;overflow:hidden',
  cut: 'display:block;margin-top:50px', cut_in_a_shadow_tree: 'display:block;margin-top:50px'};
const STYLE = {smooth: 'html{scroll-behavior:smooth}', glides: '@keyframes on{to{color:red}} #two{animation:on 60s}', cut: '#box{position:absolute;top:3000px;height:30px;width:200px;overflow:clip}'};
const PAGE = `<body style="margin:0;height:6000px;width:6000px"><style>${STYLE[CASE] || ''}</style>
  <a href="#a" id="one">one</a><div id="box"><a href="#b" id="two" style="${CASE in TWO ? TWO[CASE] : BELOW}">two</a></div><a href="#c" id="three" style="position:absolute;left:10px;top:20px">three</a></body>`;
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.route('http://site.test/', route => route.fulfill({contentType: 'text/html', body: PAGE}));
  await page.goto('http://site.test/');
  // the page's own handler scrolls a little as `#two` takes the focus, which leaves it where it was: in the window, or out of it
  if (CASE === 'nudged_inside') await page.evaluate(() => { const two = document.getElementById('two'); two.style.cssText = 'position:absolute;left:10px;top:500px'; two.addEventListener('focus', () => scrollBy(0, 10)); });
  if (CASE === 'left_outside') await page.evaluate(() => document.getElementById('two').addEventListener('focus', () => scrollTo(0, 10)));
  // `#two` is slotted into a box of its host's shadow tree, which cuts it off
  if (CASE === 'cut_in_a_shadow_tree') await page.evaluate(() => { const host = document.getElementById('box'); host.style.cssText = 'position:absolute;top:3000px';
    host.attachShadow({mode: 'open'}).innerHTML = '<div style="display:flow-root;height:30px;width:200px;overflow:clip"><slot></slot></div>'; });
  await page.keyboard.press('Tab'); await page.waitForTimeout(100);
  if (CASE === 'clicked') { await page.waitForTimeout(400); await page.click('#two'); }      // the click scrolls to it first, well after the Tab
  else if (CASE === 'backward') { await page.locator('#three').focus(); await page.evaluate(() => scrollTo(0, 5000)); await page.keyboard.press('Shift+Tab'); }      // back to `#two`, above the window
  else await page.keyboard.press('Tab');
  await page.waitForTimeout(200);
  const move = told.filter(n => n.e === 'focusin').pop();
  const at = await page.evaluate(() => document.activeElement.id);
  await browser.close();
  console.log(JSON.stringify({at, scrolled: told.some(n => n.e === 'scrolled' && n.seq === move.seq)}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class WhatTheWindowScrolledIn(unittest.TestCase):
    def note(self, case):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER, case], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        self.assertEqual(got['at'], 'two', 'the case is of `#two`')
        return got['scrolled']

    def told(self, *cases):
        for case in cases:
            with self.subTest(case): self.assertTrue(self.note(case))

    def not_told(self, *cases):
        for case in cases:
            with self.subTest(case): self.assertFalse(self.note(case))

    def test_a_link_the_tab_scrolled_to_is_told_of(self):
        self.told('below', 'past_the_right', 'backward')

    def test_one_that_was_in_the_window_at_the_tab_is_not(self):
        self.not_told('inside', 'nudged_inside')

    def test_one_that_is_still_outside_the_window_is_not(self):
        self.not_told('fixed_below', 'left_outside')

    def test_one_of_no_size_or_cut_off_by_a_box_is_not(self):
        self.not_told('no_size', 'cut', 'cut_in_a_shadow_tree')

    def test_nothing_is_told_under_smooth_scroll_or_of_one_that_glides(self):
        self.not_told('smooth', 'glides')

    def test_nothing_is_told_after_a_click(self):
        self.not_told('clicked')


class TheNote(unittest.TestCase):
    def test_it_marks_the_focus_that_waits_for_the_browser(self):
        told = []; c = cdp.Cdp.__new__(cdp.Cdp); c.outbox = []; c.out = threading.Lock(); c.on_event = told.append
        waiting = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); waiting['session'] = 's'
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'scrolled', 'seq': 2})}})
        c._release(waiting)
        self.assertEqual([event.get('scrolledTo') for event in told], [True])


def below_the_fold(t, clipped):
    """A link below the window, as a tree read before the Tab has it, and one read after the next Tab scrolled back."""
    return tree_of(button(1, 'Join', state={'focusable': True, 'offscreen': True}, location={'left': 300, 'top': 1207, 'width': 199, 'height': 20}, **clipped), t=t)


def told(clipped=None, **note):
    trees = [below_the_fold(1, clipped or {}), below_the_fold(200, clipped or {})]
    return off_screen.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1, **note})


class TheRule(unittest.TestCase):
    def test_one_the_window_scrolled_in_is_on_the_screen_though_no_tree_shows_it(self):
        self.assertFalse(told(scrolledTo=True))
        self.assertTrue(told(), 'without the note, the trees say as before')

    def test_one_a_shut_box_clips_stays_off_the_screen_though_the_window_scrolled_to_it(self):
        self.assertTrue(told(clipped={'clippedBy': 9, 'clippedShut': True}, scrolledTo=True))

    def test_one_an_open_box_clipped_before_the_scroll_is_on_the_screen(self):
        self.assertFalse(told(clipped={'clippedBy': 9, 'clippedShut': False}, scrolledTo=True), 'a list scrolls to it')

    def test_one_carried_out_of_its_box_stays_off_the_screen(self):
        self.assertTrue(told(scrolledTo=True, carriedAway=True))


if __name__ == '__main__': unittest.main()
