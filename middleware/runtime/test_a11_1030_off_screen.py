"""A11-1030: NVDA moves some Tabs itself, to the link after the one the browser focuses (the first Tab of a page with skip links), and that link has no `focusin` of its own. So the page's reading of the focused element
says where the next one stands too (`reading.next`, page_script.py `LISTENER`), where it is wholly outside the window and no style for the focus can move it. The listener is run in a real browser, and skips where
node, playwright (`pnpm --dir middleware install`) or a Chromium is missing.

A11-1058: `off screen` is asked at the moment NVDA+Tab asks it. The page reads the boxes once the focused element has been still for 100 ms, and the predictor runs Chromium's walk (`predictor/off_screen.py`) over that
reading. Here: the reading of real walks, the walk beside what Chromium itself says of generated pages, and the predictor's wait for the reading.
"""
import json, os, pathlib, re, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree, cdp, page_raw, page_script
from predictor import matching, off_screen, tabs
from predictor import page as predictor_page
from test_focus_geometry import Geometry
from test_lost_events import key
from test_round3_tab_stops import button, node, tree_of

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent
# Where the browser is taken from: a folder whose `@playwright/test` installs another Chromium build than this one's, as each of a dev_loop.sh home's `projects/<build>` does.
PLAYWRIGHT_FROM = os.environ.get('PLAYWRIGHT_FROM') or MIDDLEWARE

# The second argument is the case. One Tab reaches `#one`, and `#two`, the next, is fixed above the window unless the case says otherwise. The page scrolls both ways.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], CASE = process.argv[2];
const ABOVE = 'position:fixed;left:10px;top:-60px';
const STYLE = {fixed: '', outline: '#two:focus{outline:2px solid;color:red}', other: '#three:focus{top:0}', moving: '#two:focus{top:0!important}', visible: '#two:focus-visible{transform:translateY(90px)}',
  parent: '#box:focus-within{position:static}', media: '@media (min-width:1px){#two:focus{top:0!important}}', supports: '@supports (display:block){#two:focus{left:0}}', layer: '@layer a{#two:focus{margin-top:90px}}',
  nested: '#box{& a:focus{top:0!important}}', nested_media: '#two{&:focus{@media (min-width:1px){top:0!important}}}', not_focused: '#two:not(:focus){clip-path:inset(50%)}', variable: '#two:focus{--shift:0}',
  animated: '#two:focus{animation:slide 1s forwards}', escaped: '.a\\:focus{top:-60px}', imported: '@import url("data:text/css,%23two:focus%7Btop:0%7D");',
  smooth: 'html{scroll-behavior:smooth}', right_to_left: 'html{direction:rtl}', scrolling_box: '#box{position:fixed;left:0;top:0;height:50px;width:200px;overflow:auto}', held: '#box{transform:translateX(0)}',
  listed: '#box{position:absolute;top:-100px;height:30px;overflow:hidden}',
  sideways: '#box{position:absolute;left:-600px;width:100px;overflow:hidden}'};
const TWO = {before_the_start: 'position:absolute;left:10px;top:-60px', left_of_the_start: 'position:absolute;left:-300px;top:10px', right_to_left: 'position:absolute;left:-3000px;top:10px',
  below_the_fold: 'position:absolute;left:10px;top:3000px', past_the_right: 'position:absolute;left:5000px;top:10px', scrolling_box: 'display:block;margin-top:2000px', held: 'position:fixed;left:10px;top:3000px',
  listed: 'display:block;margin-top:50px', sideways: 'display:block;width:50px;margin-left:200px', fixed_below: 'position:fixed;left:10px;top:3000px', inside: '', no_size: ABOVE + ';width:0;height:0;overflow:hidden', hidden: ABOVE + ';visibility:hidden', disabled_between: ABOVE, inert_between: ABOVE, unfocusable_between: ABOVE};
const BETWEEN = {disabled_between: '<button disabled>no</button>', inert_between: '<div inert><a href="#i">no</a></div>', unfocusable_between: '<a href="#i" tabindex="-1">no</a>'};
const HOST = CASE === 'shadow' ? '<div id="host"></div>' : '<a href="#a" id="one">one</a>';
const PAGE = `<body style="margin:0;height:5000px"><style>${STYLE[CASE] || ''}</style>${CASE === 'unreadable' ? '<link rel="stylesheet" href="http://other.test/a.css">' : ''}
  ${HOST}${BETWEEN[CASE] || ''}<div id="box"><a href="#b" id="two" class="a:focus" title="Second" style="${CASE in TWO ? TWO[CASE] : ABOVE}">two</a></div><a href="#c" id="three">three</a></body>`;
(async () => {
  if (process.argv[3] === 'page') { console.log(JSON.stringify({page: PAGE})); return; }
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.route('http://site.test/', route => route.fulfill({contentType: 'text/html', body: PAGE}));
  await page.route('http://other.test/a.css', route => route.fulfill({contentType: 'text/css', body: 'p{color:red}'}));
  await page.goto('http://site.test/');
  if (CASE === 'shadow') await page.evaluate(() => { document.getElementById('host').attachShadow({mode: 'open'}).innerHTML = '<a href="#a">one</a>'; });
  if (CASE === 'adopted') await page.evaluate(() => { const sheet = new CSSStyleSheet(); sheet.replaceSync('#two:focus{top:0!important}'); document.adoptedStyleSheets = [sheet]; });
  if (CASE === 'clicked') await page.click('#one');
  else if (CASE === 'backward') { await page.locator('#two').focus(); told.length = 0; await page.keyboard.press('Shift+Tab'); }      // lands on `#one`, with `#two` next
  else if (CASE === 'other_key') {      // a key that moves the focus, hard upon a Tab
    await page.evaluate(() => addEventListener('keydown', e => { if (e.key === 'x') { document.activeElement.blur(); document.getElementById('one').focus(); } }));
    await page.keyboard.press('Tab'); told.length = 0; await page.keyboard.press('x');
  } else await page.keyboard.press('Tab');
  await page.waitForTimeout(400);
  const move = told.filter(n => n.e === 'focusin').pop(), reading = told.find(n => n.e === 'reading' && n.stop === move.stop);
  await browser.close();
  console.log(JSON.stringify({names: reading && reading.next ? reading.next.names : null, reading: reading || null}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class WhereTheNextElementStands(unittest.TestCase):
    def names(self, case): return self.driven(case)['names']

    def driven(self, case, *ask):
        """What the walk of `case` answers, or with `page` the case's page itself."""
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER, case, *ask], capture_output=True, text=True, timeout=120, cwd=PLAYWRIGHT_FROM)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        return got

    def told(self, *cases):
        for case in cases:
            with self.subTest(case): self.assertEqual(self.names(case), ['Second', 'two'])

    def not_told(self, *cases):
        for case in cases:
            with self.subTest(case): self.assertIsNone(self.names(case))

    def test_the_next_link_above_the_window_is_told_of_with_its_names(self):
        self.told('fixed', 'unfocusable_between', 'disabled_between', 'inert_between')

    def test_a_focus_style_that_moves_nothing_of_it_does_not_stop_the_note(self):
        self.told('outline', 'other', 'escaped')

    def test_one_a_focus_style_can_move_is_not_told_of(self):
        self.not_told('moving', 'visible', 'parent', 'not_focused', 'variable', 'animated')

    def test_a_focus_style_is_found_inside_the_rules_that_hold_it(self):
        self.not_told('media', 'supports', 'layer', 'nested', 'nested_media', 'imported', 'adopted')

    def test_nothing_is_told_where_a_sheet_cannot_be_read_or_the_scroll_is_smooth(self):
        self.not_told('unreadable', 'smooth')

    def test_one_in_the_window_of_no_size_or_not_shown_is_not_told_of(self):
        self.not_told('inside', 'no_size', 'hidden')

    def test_one_before_the_documents_start_or_fixed_outside_the_window_is_told_of(self):
        self.told('before_the_start', 'left_of_the_start', 'fixed_below')

    def test_one_in_a_box_that_scrolls_and_that_no_scroll_brings_in_is_told_of(self):
        cases = ('listed', 'sideways')
        self.told(*cases)
        # beside Chromium's own answer with the focus on the link, in whichever build this run has (A11-1129)
        read = ask_chromium({case: (self.driven(case, 'page')['page'], 'two') for case in cases})
        if read is None: self.skipTest('no Chromium')
        for case in cases:
            with self.subTest(case):
                reading = self.driven(case)['reading']
                foresays = off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': {**reading, 'elements': reading['next']['elements'], 'frame': None}})
                self.assertEqual((read[case][0]['two'], foresays), (True, True))

    def test_one_a_scroll_could_bring_in_is_not(self):
        self.not_told('below_the_fold', 'past_the_right', 'right_to_left', 'scrolling_box', 'held')

    def test_nothing_is_told_for_a_focus_inside_a_shadow_tree(self):
        self.not_told('shadow')

    def test_nothing_is_told_after_a_click_another_key_or_a_backward_tab(self):
        self.not_told('clicked', 'backward', 'other_key')


def link(uid, name, off=False, focusable=True):
    return button(uid, name, state={**({'focusable': True} if focusable else {}), **({'offscreen': True} if off else {})}, location={'left': 10, 'top': -48 if off else 10, 'width': 100, 'height': 40})


def page(off=True, t=1, name='Home'):
    """The browser's link (1), a text (2) and the link NVDA's Tab focused (3), off the screen where `off`, then one more (4)."""
    return tree_of(link(1, 'Skip'), link(2, 'text', focusable=False), link(3, name, off=off), link(4, 'About'), t=t)


def target(snap): return next(n for n in snap['nodes'] if n['uid'] == 3)


AT = {'pageX': 0, 'pageY': 0, 'clientWidth': 800, 'clientHeight': 600}


def box(top, tag='a', **more): return {'tag': tag, 'attrs': {}, 'style': {'position': 'static'}, 'box': [10, top, 100, 40], 'up': None, 'children': [], 'main': True, **more}


def reading(top, viewport=AT, **more): return {'elements': [box(top)], 'viewport': viewport, **more}


class TheNextElementsReadingIsOfTheTargetOnly(unittest.TestCase):
    def note(self, names, wanted=3, snap=None):
        snap = snap or page()
        by = {n['uid']: n for n in snap['nodes']}
        event = {'reading': {**reading(10), 'next': {'names': names, 'elements': [box(-48)]} if names else None}}
        return tabs.seen_as_next(snap, by[1], by[wanted], event)

    def test_the_next_focusable_node_under_a_name_the_page_gave_has_its_own_boxes(self):
        self.assertEqual(self.note(['title', ' Home '])['reading']['elements'], [box(-48)])

    def test_where_the_page_read_nothing_outside_of_that_node_it_is_on_the_screen_whatever_a_tree_says(self):
        for got in (self.note(['About'], wanted=4), self.note(['Elsewhere']), self.note(None)):
            self.assertEqual(got, {'unreached': True})
        off = page(off=True)
        self.assertTrue(off_screen.off_screen_at_stop([off], target(off), {'t': 500}))
        self.assertFalse(off_screen.off_screen_at_stop([off], target(off), {'t': 500, 'unreached': True}))

    def test_with_no_reading_of_the_move_the_trees_are_left_to_say(self):
        self.assertEqual(tabs.seen_as_next(page(), page()['nodes'][1], target(page()), {}), {})

    def test_the_override_of_a_tab_tells_the_move_with_that_elements_boxes(self):
        snap, judged = page(), []
        part = tabs.Tabs()
        part.tab_target_of = lambda *_: target(snap)
        part.node_info = lambda node: {}
        part.emit = lambda record: None
        part.move_focus = lambda *_, judged_at, **__: judged.append(judged_at)
        part.tab_override(type('Page', (), {'uid': 1, 'url': 'http://pages.test/p', 'trees': []})(), snap, snap['nodes'][1], {'t': 10, 'reading': {**reading(10), 'next': {'names': ['Home'], 'elements': [box(-48)]}}})
        self.assertEqual(off_screen.off_screen_at_stop([page(off=False)], target(snap), judged[0]), True)


def told(*trees, **event): return off_screen.off_screen_at_stop(list(trees), target(trees[0]), {'t': 10, **event})


class WithNoReading(unittest.TestCase):
    def test_the_first_tree_read_a_tenth_of_a_second_after_the_move_answers(self):
        self.assertTrue(told(page(off=False), page(off=True, t=110), page(off=False, t=500)))
        self.assertFalse(told(page(off=True), page(off=False, t=110), page(off=True, t=500)))

    def test_a_tree_read_sooner_does_not(self):
        self.assertFalse(told(page(off=True, t=109), page(off=False, t=300)))

    def test_with_no_tree_that_late_the_newest_answers(self):
        self.assertTrue(told(page(off=False), page(off=True, t=50)))
        self.assertFalse(off_screen.off_screen_at_stop([], target(page()), {'t': 10}))

    def test_a_node_that_tree_no_longer_has_is_told_as_it_stood(self):
        self.assertTrue(told(page(off=True), dict(page(t=200), nodes=page()['nodes'][:1])))


class WithAReading(unittest.TestCase):
    def test_the_reading_answers_whatever_the_trees_show(self):
        self.assertTrue(told(page(off=False), page(off=False, t=200), reading=reading(-48)))
        self.assertFalse(told(page(off=True), page(off=True, t=200), reading=reading(10)))

    def test_above_and_left_of_the_window_is_off_it(self):
        scrolled = {**AT, 'pageY': 1000, 'pageX': 1000}
        for top, left in ((900, 1010), (1010, 800)):
            with self.subTest((top, left)):
                each = box(top); each['box'][0] = left
                self.assertTrue(told(page(off=False), reading={'elements': [each], 'viewport': scrolled}))

    def test_a_box_of_no_width_at_the_windows_edge_is_off_it_where_the_window_has_no_scroll_bar(self):
        """Chromium's root box holds the scroll bar: with none its edge is the page's (`ax_tree.cc:1066-1083`), and with one the box is short of it."""
        def with_window(width): return {'elements': [dict(box(100), box=[800, 100, 0, 30])], 'viewport': dict(AT, windowWidth=width, windowHeight=600)}
        self.assertTrue(told(page(off=False), reading=with_window(800)))
        self.assertFalse(told(page(off=False), reading=with_window(815)))

    def test_a_frame_of_another_site_is_composed_with_the_frame_element(self):
        def framed(left, off=False):
            frame = node(2, 'iframe', 'Frame', childrenIx=[3], location={'left': left, 'top': 10, 'width': 300, 'height': 100}, state={'offscreen': True} if off else {})
            snap = tree_of(frame, link(3, 'In it'), t=1); snap['nodes'][0]['childrenIx'] = [2]
            return snap
        def asked(snap, top=10): return off_screen.off_screen_at_stop([dict(snap, viewport=AT)], target(snap), {'t': 10, 'reading': reading(top, {**AT, 'pageY': 0}, frame='other')})
        self.assertFalse(asked(framed(10)))
        self.assertTrue(asked(framed(10), top=200), 'past the frame\'s own window')
        self.assertTrue(asked(framed(900)), 'the frame element is right of the page\'s window')
        self.assertTrue(asked(framed(10, off=True)), 'the frame element is off the screen')


# ------------------------------------------------------------------------------------------------ the rule, from every side (A11-1048)
# Small generated pages, and what each control should say is what Chromium's own tree says of it, never a value typed here. DevTools does not give the state, so it is read where Chromium writes it out: the "linux"
# dump of chrome://accessibility, which asks `BrowserAccessibility::IsOffscreen` (browser_accessibility.cc), as NVDA's MSAA state does. Not the "blink" dump: its `offscreen` is of unclipped bounds.
# Each control of a page is told by its name, which must be its own.

class TheReadingsStyles(unittest.TestCase):
    def test_each_is_one_a_snapshot_is_read_with(self):
        named = re.search(r'const READ_STYLES = \[(.*?)\];', page_script.LISTENER).group(1)
        self.assertLessEqual(set(re.findall(r"'([^']+)'", named)), set(page_raw.STYLES))


class AStopWaitsForItsReading(Geometry):
    """The tree has the link on the screen; its reading, below the window. Which was told says which was waited for."""
    def arrive(self, **extra):
        self.see(1, top=300, scrolled=0, offscreen=False)
        self.moved(stop='d:1', **extra)
        self.see(200, top=300, scrolled=0, offscreen=False)

    def reading_of(self, stop='d:1'): self.hear({'e': 'reading', 't': 210, 'url': 'http://x/', 'stop': stop, 'ended': 'still', **reading(3000)})

    def answers(self): return [told['diagnostics']['focusGeometry']['staysOffScreen'] for told in self.told]

    def test_it_is_told_at_its_reading_and_with_its_answer(self):
        self.arrive()
        self.assertEqual(self.told, [])
        self.reading_of()
        self.assertEqual(self.answers(), [True])      # with no tree read after the reading came

    def test_an_element_told_in_the_hosts_place_has_neither_its_reading_nor_a_wait_for_it(self):
        host = {'ix': 0, 'backendId': 7, 'state': {}, 'childrenIx': [1]}
        inner = {'ix': 1, 'backendId': 8, 'role': 'button', 'state': {'focused': True}, 'name': 'Chat'}
        told = matching.focused_within({'backendNodeId': 7, 'focusTree': {'nodes': [host, inner]}, 'stop': 'd:1', 'reading': reading(3000)})
        self.assertEqual((told['backendNodeId'], 'reading' in told, 'stop' in told), (8, False, False))

    def test_a_reading_of_another_stop_is_not_its_own(self):
        self.arrive(); self.reading_of('d:2'); self.see(300, top=300, scrolled=0, offscreen=False)
        self.assertEqual(self.told, [])
        self.predictor.finish()
        self.assertEqual(self.answers(), [False])

    def test_a_later_key_of_the_page_ends_the_wait(self):
        self.arrive(); self.hear(key(220)); self.see(300, top=300, scrolled=0, offscreen=False)
        self.assertEqual(self.answers(), [False])

    def test_it_is_kept_past_the_settle_and_not_past_the_latest_a_focus_is_told(self):
        self.arrive()
        self.predictor.settle_events((50 + predictor_page.SETTLE_MS + 100) / 1000)
        self.assertEqual(self.told, [])
        self.predictor.settle_events((50 + predictor_page.LATE_FOCUS_MS + 100) / 1000)
        self.assertEqual(self.answers(), [False])


class AUsersRunWaitsForNoReading(Geometry):
    report_focus = False

    def test_the_move_is_told_with_the_tree(self):
        self.see(1, top=300, scrolled=0, offscreen=False)
        self.moved(stop='d:1')
        self.see(200, top=300, scrolled=0, offscreen=False)
        self.assertEqual(len(self.told), 1)

    def test_a_reading_that_comes_first_does_not_end_the_wait_for_the_scroll(self):
        self.see(1, top=2155, scrolled=0, offscreen=True)
        self.moved(stop='d:1')
        self.hear({'e': 'reading', 't': 60, 'url': 'http://x/', 'stop': 'd:1', 'ended': 'next-key', **reading(100)})
        self.see(70, top=2155, scrolled=0, offscreen=True)
        self.assertEqual(self.told, [])


WINDOW = {'width': 800, 'height': 600}

# The argument is the pages: {name: [html, id of the element to focus or null]}. For each it answers with what a conversion needs (page_raw.fetch) and the lines of Chromium's own dump.
ASK = r"""
const {chromium} = require('@playwright/test');
const PAGES = JSON.parse(require('fs').readFileSync(0, 'utf8')), STYLES = JSON.parse(process.argv[1]), WINDOW = JSON.parse(process.argv[2]), PAGE_JS = process.argv[3], LISTENER = process.argv[4];
(async () => {
  let browser;
  try { browser = await chromium.launch({channel: 'chromium', args: ['--force-renderer-accessibility=complete']}); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const context = await browser.newContext({viewport: WINDOW}), internals = await context.newPage(), out = {}, pages = {}, readings = {};
  for (const [name, [html, focus]] of Object.entries(PAGES)) {
    const page = pages[name] = await context.newPage(), told = readings[name] = [];
    if (LISTENER) {
      const session = await context.newCDPSession(page);
      session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
      await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
      await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
    }
    await page.route('http://site.test/**', route => route.fulfill({contentType: 'text/html', body: route.request().url().endsWith('/frame') ? html.frame : (html.page ?? html)}));
    await page.goto('http://site.test/' + name);
    if (focus) await page.locator('#' + focus).focus();
    await page.waitForTimeout(LISTENER ? 500 : 100);
  }
  await internals.goto('chrome://accessibility'); await internals.waitForTimeout(1000);
  await internals.selectOption('#apiType', 'linux'); await internals.waitForTimeout(2000);
  for (const [name, page] of Object.entries(pages)) {
    const button = internals.locator(`button[id^=page_][id$=showOrRefreshTree][aria-label$=" for ${name}"]`);
    await button.click();
    const tree = internals.locator('pre', {hasText: '[document web]'}).filter({hasText: `name='${name}'`});
    await tree.first().waitFor({timeout: 20000});
    const session = await context.newCDPSession(page);
    const ax = await session.send('Accessibility.getFullAXTree'), dom = await session.send('DOMSnapshot.captureSnapshot', {computedStyles: STYLES}), metrics = await session.send('Page.getLayoutMetrics');
    const state = await session.send('Runtime.evaluate', {expression: PAGE_JS, returnByValue: true});
    const frames = {}, under = async each => { for (const child of each.childFrames || []) { frames[child.frame.id] = (await session.send('Accessibility.getFullAXTree', {frameId: child.frame.id})).nodes; await under(child); } };
    await under((await session.send('Page.getFrameTree')).frameTree);
    out[name] = {readings: readings[name].filter(n => n.e === 'reading'), frames, dump: await tree.first().textContent(), ax: ax.nodes, dom, viewport: metrics.cssVisualViewport, page: JSON.parse(state.result.value)};
  }
  await browser.close();
  console.log(JSON.stringify(out));
})();
"""


def ask_chromium(pages, listener='', trees=False):
    """{name: (what Chromium says, what Foresay says)} of `{name: (html, id to focus or None)}`: each a {control's name: whether it is off screen}. With a `listener`, the page's readings stand in Foresay's place, and with `trees` too each name has all three. None where there is no Chromium to ask."""
    out = subprocess.run([NODE, '-e', ASK, json.dumps(page_raw.STYLES), json.dumps(WINDOW), page_raw.PAGE_JS, listener], input=json.dumps({name: [f'<title>{name}</title>{html}', focus] for name, (html, focus) in pages.items()}),
                         capture_output=True, text=True, timeout=300, cwd=PLAYWRIGHT_FROM)
    if out.returncode: raise RuntimeError(out.stderr)
    got = json.loads(out.stdout)
    if 'skip' in got: return None
    if listener and trees: return {name: (chromiums(page['dump']), page['readings'], foresays(page)) for name, page in got.items()}      # both of the walk's inputs, of one page
    if listener: return {name: (chromiums(page['dump']), page['readings']) for name, page in got.items()}
    return {name: (chromiums(page['dump']), foresays(page)) for name, page in got.items()}


def beside_chromium(test, pages):
    """{name: (whether Chromium calls the control `target` of each of `pages` off screen, whether Foresay does over the page's reading)}, each page with `target` focused."""
    if not NODE: test.skipTest('node is not installed')
    if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): test.skipTest('playwright is not installed: pnpm --dir middleware install')
    read = ask_chromium({name: (html, 'target') for name, html in pages.items()}, page_script.LISTENER)
    if read is None: test.skipTest('no Chromium')
    return {name: (chromiums.get('target'), off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': readings[-1]})) for name, (chromiums, readings) in read.items()}



def chromiums(dump):
    """AT-SPI's `showing` is left off a control that `BrowserAccessibility::IsOffscreen` says is off screen (ax_platform_node_auralinux.cc), which is what MSAA's STATE_SYSTEM_OFFSCREEN is made from too."""
    found = {}
    for node in re.split(r"[+]*(?=\[[a-z ]+\] )", dump):      # the dump's page element gives no line breaks
        match = re.match(r"\[(?:link|push button|button)\] name='([^']*)'(.*?) actions=", node)
        if match: found[match[1]] = 'showing' not in match[2].split()
    return found


def foresays(page):
    tree = axtree.Converter().convert({'ax': page['ax'], 'dom': page['dom'], 'viewport': page['viewport'], 'page': page['page'], 'frames': page['frames'], 'listeners': []})
    return {n['name']: bool(n['state'].get('offscreen')) for n in tree['nodes'] if n['role'] in ('link', 'button') and n.get('name')}


BARE = '<body style="margin:0">'
SIZED = 'display:block;width:40px;height:20px;'
BOX = 'position:relative;width:100px;height:50px;'


def anchor(name, style='', inner=None): return f'<a href="#{name}" id="{name}" style="{style}" aria-label="{name}">{name if inner is None else inner}</a>'
def placed(position, names): return ''.join(anchor(name, f'{SIZED}position:{position};{style}') for name, style in names)
def div(style, inner): return f'<div style="{style}">{inner}</div>'
def held_in(name, style, box_style=BOX + 'overflow:hidden'): return div(box_style, anchor(name, 'display:block;position:absolute;width:40px;height:20px;' + style))
def dot(name, style): return f'<button aria-label="{name}" style="width:0;height:0;padding:0;border:0;position:absolute;overflow:hidden;{style}"></button>'


SLIDES = div('position:relative;overflow:hidden;width:800px;height:200px', div('position:absolute;left:0;top:0;width:3240px;transform:translate3d(-1080px,0,0)', ''.join(
    div('float:left;width:1080px;height:200px;position:relative', anchor(f'slide{i}', 'display:block;width:1080px;height:20px') + anchor(f'flat{i}', 'display:block;width:1080px;height:0')) for i in range(3))))
IMAGE = '<img style="display:block;width:30px;height:30px">'

RULE_PAGES = {
    'edges': BARE + placed('absolute', [('above', 'top:-40px;left:10px'), ('below', 'top:900px;left:10px'), ('left', 'left:-60px;top:10px'), ('right', 'left:900px;top:30px'), ('inside', 'left:10px;top:60px'),
                                        ('parttop', 'top:-10px;left:100px'), ('partright', 'left:780px;top:90px'), ('touchtop', 'top:-20px;left:200px'), ('touchright', 'left:800px;top:120px'),
                                        ('touchbottom', 'top:600px;left:10px'), ('touchleft', 'left:-40px;top:150px')]),
    'fixed': BARE + placed('fixed', [('fabove', 'top:-40px;left:10px'), ('fin', 'top:10px;left:10px'), ('fbelow', 'top:900px;left:10px'), ('ftouch', 'top:-20px;left:100px'), ('fright', 'left:801px;top:40px')])
             + '<div style="height:3000px"></div>',
    'clipped': BARE + div('overflow:hidden;width:100px;height:0', anchor('shut', 'display:block')) + div(BOX + 'overflow:hidden', anchor('open', 'display:block'))
               + held_in('cright', 'left:200px;top:0') + held_in('ctouch', 'left:100px;top:0') + held_in('cpart', 'left:90px;top:0') + held_in('cleft', 'left:-60px;top:0') + held_in('cbelow', 'left:0;top:60px')
               + held_in('cabove', 'left:0;top:-30px') + held_in('scrolled', 'left:0;top:200px', BOX + 'overflow:scroll') + held_in('oneway', 'left:200px;top:0', BOX + 'overflow:clip')
               + div('position:absolute;left:-1px;top:-1px;width:1px;height:1px;overflow:hidden', anchor('onepixel', SIZED))
               + div('position:absolute;left:-600px;top:300px;width:100px;height:20px;overflow:hidden', anchor('boxoutside', 'display:block;width:40px')),
    'carousel': BARE + SLIDES,
    'nosize': BARE + anchor('none', 'display:block;width:0;height:0;overflow:hidden') + anchor('emptyinline', inner='') + anchor('flat', 'display:block;width:100px;height:0') + anchor('thin', 'display:block;width:0;height:20px')
              + anchor('around', 'display:block;width:0;height:0', IMAGE) + anchor('aroundout', 'display:block;width:0;height:0;position:absolute;left:-500px;top:10px', IMAGE)
              + anchor('contentswrap', 'display:block;width:0;height:0;margin-left:100px', f'<span style="display:contents">{IMAGE}</span>') + anchor('picturewrap', 'display:block;width:0;height:0;margin-left:100px', f'<picture>{IMAGE}</picture>')
              + anchor('hiddenchild', 'display:block;width:0;height:0;margin-left:100px', '<img style="visibility:hidden;width:30px;height:30px">') + anchor('ariachild', 'display:block;width:0;height:0;margin-left:100px', '<span aria-hidden="true" style="display:block;width:30px;height:30px">x</span>')
              + '<svg tabindex="0" role="button" aria-label="shapesonly" width="0" height="0" style="position:absolute;left:200px;top:400px"><rect width="100" height="100"/></svg>'
              + div(BOX + 'overflow:hidden', anchor('thinatedge', 'display:block;position:absolute;left:100px;top:10px;width:0;height:20px', ''))
              + held_in('flatpast', 'left:200px;top:0;height:0') + held_in('flattop', 'left:10px;top:0;height:0') + held_in('flatmiddle', 'left:10px;top:10px;height:0'),
    'points': '<body style="margin:0;height:3000px">' + ''.join(dot(name, style) for name, style in [('leftedge', 'left:0;top:100px'), ('pointinside', 'left:10px;top:100px'), ('topedge', 'left:100px;top:0'),
                                                                                                       ('corner', 'left:0;top:0'), ('pointbelow', 'left:10px;top:900px')])
              + div('position:relative;height:0;top:200px', dot('inrow', 'position:static')),
    'floats': '<body style="margin:0;height:3000px">' + div('position:absolute;top:2000px;left:0;width:800px',
              '<a href="#f" aria-label="roundfloats"><div><figure style="float:right;width:200px;height:100px;margin:0"></figure><h2 style="float:left;margin:0">x</h2></div></a>'),
    'frames': '<body style="margin:0;height:3000px">' + ''.join(f'<iframe style="position:absolute;border:0;width:300px;height:100px;{style}" srcdoc="<body style=\'margin:0;height:600px\'>'
              f'<a href=#a style=\'display:block;height:20px\' aria-label={name}>x</a><a href=#b style=\'position:absolute;top:300px\' aria-label={name}-below>y</a>"></iframe>'
              for name, style in [('framein', 'top:10px;left:10px'), ('frameoutside', 'top:2000px;left:10px'), ('frameleft', 'top:200px;left:-400px')]),
    'framedslide': BARE + '<iframe style="border:0;width:600px;height:200px" srcdoc="<body style=\'margin:0\'><div style=\'overflow:hidden;width:300px;height:100px\'><a href=#s style=\'display:block;width:300px;height:0\' aria-label=framedflat></a></div>"></iframe>',
    'toplayer': BARE + div('position:relative;overflow:hidden;width:100px;height:40px', '<div popover id="layer" style="margin:0;position:absolute;inset:auto;left:300px;top:300px">' + anchor('inlayer', 'display:block') + '</div>')
                + div('overflow:hidden;width:100px;height:0', anchor('notinlayer', 'display:block')) + '<script>document.getElementById("layer").showPopover()</script>',
    'smooth': '<body style="margin:0;height:3000px"><style>html{scroll-behavior:smooth}</style>' + placed('absolute', [('smoothin', 'top:10px;left:10px'), ('smoothbelow', 'top:2000px;left:10px')]),
    'nested': BARE + div('position:relative;overflow:hidden;width:200px;height:100px', div('position:absolute;left:300px;top:0;width:100px;height:50px;overflow:hidden', anchor('nestout', 'display:block')))
              + div('position:relative;overflow:hidden;width:200px;height:100px', div('position:absolute;left:100px;top:0;width:300px;height:50px',
                    anchor('nestpast', SIZED + 'position:absolute;left:150px;top:0') + anchor('nestin', SIZED + 'position:absolute;left:0;top:0')))
              + div('overflow:hidden;width:100px;height:40px', anchor('escapes', SIZED + 'position:absolute;left:200px;top:300px')),
}


# Where Foresay's walk of one tree is not yet Chromium's, by page: each control's name. None of these is a number typed for Chromium, which is asked every run.
NOT_YET_THE_RULE = {}


class BesideWhatChromiumSays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not NODE: raise unittest.SkipTest('node is not installed')
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): raise unittest.SkipTest('playwright is not installed: pnpm --dir middleware install')
        cls.read = ask_chromium({name: (html, None) for name, html in RULE_PAGES.items()})
        if cls.read is None: raise unittest.SkipTest('no Chromium')

    def held(self, page):
        chromiums, foresays = self.read[page]
        self.assertTrue(chromiums, 'no control of the page was read')
        self.assertEqual({name for name, off in chromiums.items() if foresays.get(name) != off}, set(NOT_YET_THE_RULE.get(page, ())))

    def test_outside_each_edge_partly_inside_and_only_touching_it(self): self.held('edges')
    def test_a_fixed_box(self): self.held('fixed')
    def test_a_clipping_box_shut_open_scrolled_or_off_the_window(self): self.held('clipped')
    def test_the_slides_of_a_carousel(self): self.held('carousel'); self.held('framedslide')
    def test_a_box_with_no_width_or_height(self): self.held('nosize')
    def test_a_point_at_and_off_the_edges(self): self.held('points')
    def test_a_link_round_floats(self): self.held('floats')
    def test_a_frame_in_the_window_and_outside_it(self): self.held('frames')
    def test_a_page_that_scrolls_smoothly(self): self.held('smooth')
    def test_a_popover_is_in_no_box(self): self.held('toplayer')
    def test_boxes_in_boxes(self): self.held('nested')


# ------------------------------------------------------------------------------------------------ the reading, at NVDA's moment (A11-1058)
# A page moves things, or does not, between the Tab and NVDA+Tab. In each, one control `target` comes after one `start`.

START = '<a href="#start" id="start" aria-label="start" style="position:absolute;left:10px;top:10px">start</a>'


def moving(style='', script='', target='position:absolute;left:10px;top:60px', around='{}', body='', css=''):
    link = f'<a href="#t" id="target" aria-label="target" style="display:block;width:60px;height:20px;{target}">x</a>'
    return f'<body style="margin:0;{body}"><style>{css}</style>{START}{around.format(link)}<script>const t = document.getElementById("target"); {script}</script>'


def frames_later(n, what): return f'const later = k => k ? requestAnimationFrame(() => later(k - 1)) : {what}; t.addEventListener("focus", () => later({n}));'


CLIPPED = '<div style="position:relative;left:0;width:400px;height:40px;overflow:clip"><div id="track" style="width:2000px;height:40px">{}</div></div>'

# name: (the page, whether NVDA+Tab finds the target off the screen once all is still)
MOVING_PAGES = {
    'still': (moving(), False),
    'skiplink': (moving(target='position:absolute;left:-999px;top:60px', css='#target:focus{left:10px!important}'), False),
    'topagain': (moving(body='height:3000px', target='position:absolute;left:10px;top:2000px', script='t.addEventListener("focus", () => setTimeout(() => scrollTo(0, 0), 50));'), True),
    'smooth': (moving(body='height:3000px', css='html{scroll-behavior:smooth}', target='position:absolute;left:10px;top:2500px'), False),
    'slidesout': (moving(around=CLIPPED, target='margin-left:10px', script=frames_later(4, 'document.getElementById("track").style.transform = "translateX(-500px)"')), True),
    'slidesin': (moving(around=CLIPPED, target='margin-left:600px', script=frames_later(4, 'document.getElementById("track").style.transform = "translateX(-500px)"')), False),
    'onepixel': (moving(body='height:3000px', around='<div style="position:absolute;left:-1px;top:-1px;width:1px;height:1px;overflow:hidden">{}</div>', target='width:60px;height:92px',
                        script='scrollTo(0, 500);'), True),
    'framed': (moving(around='<iframe style="position:absolute;left:10px;top:900px;border:0;width:300px;height:100px" srcdoc="<a href=#i>i</a>"></iframe>{}'), False),
    'held': (moving(target='position:absolute;left:10px;top:60px;width:0;height:0', script='t.innerHTML = "<img style=\'display:block;width:30px;height:30px\'>";'), False),
}
NO_FRAMES = 'window.requestAnimationFrame = () => 0;\n'      # ahead of the listener: a window that paints none
NEVER_STILL = moving(script='let at = 10; setInterval(() => { t.style.left = `${at = 110 - at}px`; }, 30);')

# The arguments: the listener, the page, and the pause after each of two Tabs. It answers with what the page told.
WALK = r'''
const {chromium} = require('@playwright/test');
const [LISTENER, PAGE, PAUSE] = [process.argv[1], process.argv[2], Number(process.argv[3])];
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage({viewport: {width: 800, height: 600}}), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.route('http://site.test/', route => route.fulfill({contentType: 'text/html', body: PAGE}));
  await page.goto('http://site.test/');
  await page.keyboard.press('Tab'); await page.waitForTimeout(PAUSE);
  await page.keyboard.press('Tab'); await page.waitForTimeout(PAUSE);
  await page.keyboard.press('a');
  await page.waitForTimeout(1500);
  await browser.close();
  console.log(JSON.stringify(told.filter(n => ['focusin', 'keydown', 'reading'].includes(n.e))));
})();
'''


@unittest.skipUnless(NODE, 'node is not installed')
class TheReadingOfARealWalk(unittest.TestCase):
    def walk(self, html, pause, before=''):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', WALK, before + page_script.LISTENER, html, str(pause)], capture_output=True, text=True, timeout=120, cwd=PLAYWRIGHT_FROM)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if isinstance(got, dict): self.skipTest(got['skip'])
        return got

    def of_the_target(self, told):
        stop = [n for n in told if n['e'] == 'focusin'][1]['stop']
        return next((n for n in told if n['e'] == 'reading' and n['stop'] == stop), None)

    def off(self, reading): return off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': reading})

    def test_each_stop_has_one_reading_once_the_page_is_still(self):
        for name, (html, off) in MOVING_PAGES.items():
            with self.subTest(name):
                told = self.walk(html, 1600)
                reading = self.of_the_target(told)
                self.assertEqual((reading['ended'], self.off(reading)), ('still', off))
                self.assertGreaterEqual(reading['waitedMs'], 100)
                stops = [n['stop'] for n in told if n['e'] == 'focusin']
                self.assertEqual([n['stop'] for n in told if n['e'] == 'reading'], stops)

    def test_the_next_key_ends_the_wait_and_the_reading_comes_ahead_of_it(self):
        told = self.walk(MOVING_PAGES['topagain'][0], 0)
        order = [(n['e'], n.get('ended')) for n in told]
        self.assertEqual(order[:6], [('keydown', None), ('focusin', None), ('reading', 'next-key'), ('keydown', None), ('focusin', None), ('reading', 'next-key')])
        self.assertFalse(self.off(self.of_the_target(told)), 'the page had not gone back to its top yet')

    def test_a_page_that_is_never_still_is_read_at_the_guard(self):
        reading = self.of_the_target(self.walk(NEVER_STILL, 1600))
        self.assertEqual(reading['ended'], 'limit')
        self.assertGreaterEqual(reading['waitedMs'], 1000)

    def test_a_window_that_paints_no_frames_is_read_at_the_guard(self):
        reading = self.of_the_target(self.walk(MOVING_PAGES['still'][0], 1600, before=NO_FRAMES))
        self.assertEqual(reading['ended'], 'limit')

    def test_a_page_that_replaces_the_windows_frames_is_read_all_the_same(self):
        reading = self.of_the_target(self.walk(f'<script>{NO_FRAMES}</script>' + MOVING_PAGES['still'][0], 1600))
        self.assertEqual(reading['ended'], 'still', 'the listener took the window\'s own before the page replaced it')

    def test_a_focus_that_moves_on_without_a_key_has_no_reading(self):
        html = moving(script='t.addEventListener("focus", () => setTimeout(() => document.getElementById("start").focus(), 30));')
        told = self.walk(html, 700)
        self.assertIsNone(self.of_the_target(told))


class TheReadingBesideWhatChromiumSays(unittest.TestCase):
    def test_on_every_moving_page(self):
        if not NODE: self.skipTest('node is not installed')
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        read = ask_chromium({name: (html, 'target') for name, (html, _) in MOVING_PAGES.items()}, page_script.LISTENER)
        if read is None: self.skipTest('no Chromium')
        for name, (chromiums, readings) in read.items():
            with self.subTest(name):
                self.assertEqual(off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': readings[-1]}), chromiums['target'])
                self.assertEqual(chromiums['target'], MOVING_PAGES[name][1])


if __name__ == '__main__': unittest.main()
