"""A11-1030: NVDA moves some Tabs itself, to the link after the one the browser focuses (the first Tab of a page with skip links), and that link has no `focusin` of its own. So the page says, at the browser's
`focusin`, that the next element the Tab key reaches stands wholly outside the window and that no style for the focus can move it (`nextOutside`, page_script.py `LISTENER`). The listener is run in a real browser,
and skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp, page_script
from predictor import off_screen, tabs
from test_round3_tab_stops import button, tree_of

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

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
  await page.waitForTimeout(200);
  const move = told.filter(n => n.e === 'focusin').pop(), note = told.find(n => n.e === 'nextOutside' && n.seq === move.seq);
  await browser.close();
  console.log(JSON.stringify({names: note ? note.names : null}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class WhereTheNextElementStands(unittest.TestCase):
    def names(self, case):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER, case], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        return got['names']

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

    def test_one_a_scroll_could_bring_in_is_not(self):
        self.not_told('below_the_fold', 'past_the_right', 'right_to_left', 'scrolling_box', 'held', 'listed', 'sideways')

    def test_nothing_is_told_for_a_focus_inside_a_shadow_tree(self):
        self.not_told('shadow')

    def test_nothing_is_told_after_a_click_another_key_or_a_backward_tab(self):
        self.not_told('clicked', 'backward', 'other_key')


class TheNote(unittest.TestCase):
    def test_it_puts_the_names_on_the_focus_that_waits_for_the_browser(self):
        told = []; c = cdp.Cdp.__new__(cdp.Cdp); c.outbox = []; c.out = threading.Lock(); c.on_event = told.append
        waiting = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); waiting['session'] = 's'
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'nextOutside', 'seq': 2, 'names': ['Home']})}})
        c._release(waiting)
        self.assertEqual([event.get('nextOutside') for event in told], [['Home']])


def link(uid, name, off=False, focusable=True):
    return button(uid, name, state={**({'focusable': True} if focusable else {}), **({'offscreen': True} if off else {})}, location={'left': 10, 'top': -48 if off else 10, 'width': 100, 'height': 40})


def page(off=True, t=1, name='Home'):
    """The browser's link (1), a text (2) and the link NVDA's Tab focused (3), off the screen where `off`, then one more (4)."""
    return tree_of(link(1, 'Skip'), link(2, 'text', focusable=False), link(3, name, off=off), link(4, 'About'), t=t)


def target(snap): return next(n for n in snap['nodes'] if n['uid'] == 3)


class TheNoteIsOfTheTargetOnly(unittest.TestCase):
    def note(self, names, wanted=3, snap=None):
        snap = snap or page()
        by = {n['uid']: n for n in snap['nodes']}
        return tabs.seen_as_next(snap, by[1], by[wanted], {'nextOutside': names} if names else {})

    def test_the_next_focusable_node_under_a_name_the_page_gave_has_the_note(self):
        self.assertEqual(self.note(['title', ' Home ']), {'targetOutside': True})

    def test_another_node_another_name_or_no_note_has_none(self):
        self.assertEqual(self.note(['About'], wanted=4), {})
        self.assertEqual(self.note(['Elsewhere']), {})
        self.assertEqual(self.note(None), {})

    def test_the_override_of_a_tab_tells_the_move_with_the_note(self):
        snap, judged = page(), []
        part = tabs.Tabs()
        part.tab_target_of = lambda *_: target(snap)
        part.node_info = lambda node: {}
        part.move_focus = lambda *_, judged_at, **__: judged.append(judged_at)
        part.tab_override(type('Page', (), {})(), snap, snap['nodes'][1], {'t': 10, 'nextOutside': ['Home']})
        self.assertEqual(judged, [{'t': 10, 'targetOutside': True}])


def told(*trees, note=True):
    return off_screen.stays_off_screen(list(trees), target(trees[0]), {'t': 10, **({'targetOutside': True} if note else {})})


class TheRule(unittest.TestCase):
    def test_one_on_the_screen_in_a_tree_before_the_move_is_off_it_all_the_same(self):
        trees = page(off=False), page(t=200)
        self.assertTrue(told(*trees))
        self.assertFalse(told(*trees, note=False), 'without the note, as before')

    def test_one_with_no_tree_before_the_move_is_off_the_screen(self):
        self.assertTrue(told(page(t=200)))
        self.assertFalse(told(page(t=200), note=False))

    def test_one_with_no_tree_after_the_move_is_off_the_screen(self):
        self.assertTrue(told(page(off=False)))
        self.assertFalse(told(page(off=False), note=False))

    def test_the_tree_after_the_move_that_shows_it_wins(self):
        self.assertFalse(told(page(), page(off=False, t=200)))

    def test_a_tree_of_the_move_that_shows_it_wins(self):
        self.assertFalse(told(page(), page(off=False, t=20), page(t=200)))
        self.assertFalse(told(page(), page(off=False, t=20)))

    def test_the_pages_note_on_the_browsers_own_move_says_nothing_of_that_element(self):
        snap = page(off=False)
        self.assertFalse(off_screen.stays_off_screen([snap], target(snap), {'t': 10, 'nextOutside': ['Next']}))

    def test_one_the_tree_after_no_longer_has_is_not_off_the_screen(self):
        self.assertFalse(told(page(), dict(page(t=200), nodes=page()['nodes'][:1])))


if __name__ == '__main__': unittest.main()
