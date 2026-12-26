"""A11-971: a skip link that its focus style slides into the window is not `off screen` (18602, 18663). At the `focusin` it is still outside, and the tree can be read before it arrives, so the page listener
looks at where the transitions under way will leave it (`onScreen`, cdp.py `LISTENER`). The listener is run in a real browser, and skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp, predict

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The argument is the case: the style of the link and what it does on focus. A transition of 5 s has moved next to nothing by the time of the `focusin`.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], CASE = process.argv[2];
const SLID = 'position:absolute;left:-10000px;transition:left 5s';
const CASES = {
  slides: {link: SLID, focus: 'left:0'},
  'slides on a transform': {link: 'position:fixed;top:0;transform:translateY(-200%);transition:transform 5s', focus: 'transform:none'},
  'slides with its box': {box: 'position:absolute;left:-10000px;transition:left 5s', boxFocus: 'left:0'},
  'stops outside': {link: SLID, focus: 'left:-5000px'},
  'stays outside': {link: 'position:absolute;left:-10000px', focus: 'color:red'},
  clipped: {box: 'width:100px;overflow:hidden', link: 'position:relative;left:50px;transition:left 5s', focus: 'left:300px'},
  'no size': {link: 'position:absolute;width:0;height:0;overflow:hidden', focus: 'color:red'},
  framed: {link: SLID, focus: 'left:0'},
  'shown already': {link: 'color:blue', focus: 'color:red'},
  'slides with the body': {body: 'position:relative;left:-10000px;transition:left 5s', bodyFocus: 'left:0'},
  'slotted into a shut box': {link: 'position:relative;left:-10000px;transition:left 5s', focus: 'left:0', slot: true},
};
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  const {link = '', focus = '', box = '', boxFocus = '', body = '', bodyFocus = '', slot = false} = CASES[CASE];
  const html = `<style>a{${link}} a:focus{${focus}} div{${box}} div:focus-within{${boxFocus}} body{${body}} body:focus-within{${bodyFocus}}</style><div><a href="#main">Skip to content</a></div>`;
  const framed = CASE === 'framed';
  await page.goto('data:text/html,' + encodeURIComponent(framed ? `<iframe srcdoc="${html.replace(/"/g, '&quot;')}"></iframe>` : html));
  if (framed) await page.frameLocator('iframe').locator('a').waitFor();
  const inside = framed ? page.frames()[1] : page;
  if (slot) await inside.evaluate(() => { document.querySelector('div').attachShadow({mode: 'open'}).innerHTML = '<p style="height:0;overflow:hidden;margin:0"><slot></slot></p>'; });
  await inside.evaluate(() => { window.ran = []; for (const type of ['transitionstart', 'transitionend']) addEventListener(type, () => window.ran.push(type), true); });
  await page.keyboard.press('Tab');
  await page.waitForTimeout(300);
  const after = await inside.evaluate(() => ({ran: window.ran, left: document.querySelector('a').getBoundingClientRect().left}));
  const answer = told.some(n => n.e === 'onScreen' && n.seq === told.filter(m => m.e === 'focusin').pop().seq);
  await browser.close();
  console.log(JSON.stringify({onScreen: answer, heard: told.filter(n => n.e === 'focusin').length, ...after}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class ALinkItsFocusStyleBrings(unittest.TestCase):
    def focused(self, case):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, cdp.LISTENER, case], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        self.assertEqual(got['heard'], 1, 'the link is heard as it takes the focus')
        return got

    def test_a_link_its_focus_style_slides_into_the_window_is_on_the_screen(self):
        for case in ('slides', 'slides on a transform', 'slides with its box', 'slides with the body'):
            with self.subTest(case): self.assertTrue(self.focused(case)['onScreen'])

    def test_a_link_left_outside_the_window_or_its_box_or_of_no_size_is_not_said_to_be(self):
        for case in ('stops outside', 'stays outside', 'clipped', 'no size'):
            with self.subTest(case): self.assertFalse(self.focused(case)['onScreen'])

    def test_a_link_shown_already_is_left_to_the_trees(self):
        self.assertFalse(self.focused('shown already')['onScreen'])

    def test_a_link_slotted_into_a_shut_box_of_a_component_is_not_said_to_be(self):
        self.assertFalse(self.focused('slotted into a shut box')['onScreen'])

    def test_a_frame_says_nothing(self):
        self.assertFalse(self.focused('framed')['onScreen'])

    def test_the_look_leaves_the_transition_under_way_and_tells_the_page_of_no_event(self):
        got = self.focused('slides')
        self.assertLess(got['left'], -5000)
        self.assertNotIn('transitionend', got['ran'])


class OnScreen(unittest.TestCase):
    def off_in_both_trees(self):
        node = {'uid': 1, 'ix': 0, 'role': 'link', 'state': {'offscreen': True}, 'location': {'left': -10000, 'top': 0, 'width': 200, 'height': 40}}
        return [{'t': t, 'nodes': [node]} for t in (0, 1000)], node

    def test_it_is_on_the_screen_whatever_a_later_tree_shows(self):
        trees, node = self.off_in_both_trees()
        self.assertTrue(predict.stays_off_screen(trees, node, {'t': 500}))
        self.assertFalse(predict.stays_off_screen(trees, node, {'t': 500, 'onScreen': True}))

    def test_a_link_the_page_carried_away_stays_off_the_screen(self):
        self.assertTrue(predict.stays_off_screen([], {'uid': 1}, {'t': 0, 'carriedAway': True, 'onScreen': True}))

    def test_the_listeners_note_is_put_on_the_focus_that_waits_for_the_browser(self):
        told = []; c = cdp.Cdp.__new__(cdp.Cdp); c.outbox = []; c.out = threading.Lock(); c.on_event = told.append
        waiting = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); waiting['session'] = 's'
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'onScreen', 'seq': 2})}})
        c._release(waiting)
        self.assertEqual([(event['e'], event.get('onScreen')) for event in told], [('focusin', True)])


if __name__ == '__main__': unittest.main()
