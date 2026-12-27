"""A11-1030: NVDA moves some Tabs itself, to the link after the one the browser focuses (the first Tab of a page with skip links), and that link has no `focusin` of its own. So the page says, at the browser's
`focusin`, that the next element the Tab key reaches stands wholly outside the window and that no style for the focus can move it (`nextOutside`, page_script.py `LISTENER`). The listener is run in a real browser,
and skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing.

Then the whole rule (A11-1048, `predictor/off_screen.py`), on generated pages beside what Chromium says of them."""
import json, os, pathlib, re, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree, cdp, page_raw, page_script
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


# ------------------------------------------------------------------------------------------------ the rule, from every side (A11-1048)
# Small generated pages, and what each control should say is what Chromium's own tree says of it, never a value typed here. DevTools does not give the state, so it is read where Chromium writes it out: the "linux"
# dump of chrome://accessibility, which asks `BrowserAccessibility::IsOffscreen` (browser_accessibility.cc), as NVDA's MSAA state does. Not the "blink" dump: its `offscreen` is of unclipped bounds.
# Each control of a page is told by its name, which must be its own.

WINDOW = {'width': 800, 'height': 600}

# The argument is the pages: {name: [html, id of the element to focus or null]}. For each it answers with what a conversion needs (page_raw.fetch) and the lines of Chromium's own dump.
ASK = r"""
const {chromium} = require('@playwright/test');
const PAGES = JSON.parse(require('fs').readFileSync(0, 'utf8')), STYLES = JSON.parse(process.argv[1]), WINDOW = JSON.parse(process.argv[2]), PAGE_JS = process.argv[3];
(async () => {
  let browser;
  try { browser = await chromium.launch({channel: 'chromium', args: ['--force-renderer-accessibility=complete']}); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const context = await browser.newContext({viewport: WINDOW}), internals = await context.newPage(), out = {}, pages = {};
  for (const [name, [html, focus]] of Object.entries(PAGES)) {
    const page = pages[name] = await context.newPage();
    await page.route('http://site.test/**', route => route.fulfill({contentType: 'text/html', body: route.request().url().endsWith('/frame') ? html.frame : (html.page ?? html)}));
    await page.goto('http://site.test/' + name);
    if (focus) await page.locator('#' + focus).focus();
    await page.waitForTimeout(100);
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
    out[name] = {frames, dump: await tree.first().textContent(), ax: ax.nodes, dom, viewport: metrics.cssVisualViewport, page: JSON.parse(state.result.value)};
  }
  await browser.close();
  console.log(JSON.stringify(out));
})();
"""


def ask_chromium(pages):
    """{name: (what Chromium says, what Foresay says)} of `{name: (html, id to focus or None)}`: each a {control's name: whether it is off screen}. None where there is no Chromium to ask."""
    out = subprocess.run([NODE, '-e', ASK, json.dumps(page_raw.STYLES), json.dumps(WINDOW), page_raw.PAGE_JS], input=json.dumps({name: [f'<title>{name}</title>{html}', focus] for name, (html, focus) in pages.items()}),
                         capture_output=True, text=True, timeout=300, cwd=MIDDLEWARE)
    if out.returncode: raise RuntimeError(out.stderr)
    got = json.loads(out.stdout)
    if 'skip' in got: return None
    return {name: (chromiums(page['dump']), foresays(page)) for name, page in got.items()}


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


# Where Foresay's walk of one tree is not yet Chromium's, by page: each control's name. None of these is a number typed for Chromium, which is asked every run; a change that closes one takes its name off.
# A11-1048 built the whole walk and read real pages with it: units that agreed were lost, because the cases that pick a tree (`off_screen.py`, "when") rest on these answers. docs/rules.md `off-screen`.
NOT_YET_THE_RULE = {
    'edges': ('touchtop', 'touchright', 'touchbottom', 'touchleft'),      # only touching the window counts as inside; Chromium's intersection is then empty (`ax_tree.cc:1058-1100`)
    'fixed': ('ftouch',),
    'clipped': ('shut', 'cright', 'ctouch', 'cbelow', 'cabove', 'scrolled', 'oneway'),      # a clipping box is left to `clippedBy`, or to the window, and not walked
    'carousel': ('slide0', 'flat2'),
    'nosize': ('none', 'aroundout'),      # a box of no size does not take its children's place as `ax_tree.cc:1006-1022` does
    'points': ('leftedge', 'topedge', 'pointbelow', 'inrow'),      # a point is called off screen without the strips of `ax_tree.cc:1066-1083`, which can give it a side
    'frames': ('framein-below', 'frameoutside', 'frameoutside-below', 'frameleft', 'frameleft-below'),      # a frame's boxes are not composed out of the frame (`browser_accessibility.cc:869-903`)
    'toplayer': ('notinlayer',),
    'nested': ('nestout', 'nestpast'),
}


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


if __name__ == '__main__': unittest.main()
