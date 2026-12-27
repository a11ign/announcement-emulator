"""A11-1039: two ways an element a box cuts off is `off screen` to NVDA (19090). A box of one side at the edge of a box that clips it is given the other by Chromium, is then not empty and meets no part of that box
(`predictor/off_screen.py` `box_off_screen`); the page and its snapshot (fixtures/a11-1039, taken in Chromium 160.0.8195.19, window 1280x720) hold such links beside the ones that stay on screen. And the page says where a box
above the focused element cuts it off whole at the frame after the focus (`cutOff`, page_script.py `LISTENER`), though it is inside the window: a carousel's clone slide. The listener is run in a real browser,
and skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import gzip, json, os, pathlib, shutil, subprocess, sys, threading, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axtree, cdp, page_script
from page_dom import Dom, shown_by_children
from predictor.off_screen import cut_off
from test_a11_1007_focus import Voiced, snap, to
from test_a11_909_silent_tab import tab
from test_node_loss import node

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-1039', 'cut-off.snap.json.gz')


class BoxesOfOneSide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(SNAPSHOT, 'rt') as f: cls.tree = axtree.Converter().convert(json.load(f))

    def node(self, name):
        found = next(n for n in self.tree['nodes'] if n.get('name') == name and n['state'].get('focusable'))
        box = found['location']
        self.assertEqual([box['width'] > 0, box['height'] > 0].count(True), 1, f'{name} has not one side')
        return found

    def is_off(self, name): return bool(self.node(name)['state'].get('offscreen'))

    def test_one_flush_with_past_or_beside_an_edge_of_its_clipping_box_is_off_the_screen_and_marked(self):
        for name in ('Flush with the top', 'Past the bottom', 'At the left edge'):
            with self.subTest(name): self.assertEqual((self.is_off(name), self.node(name).get('cutAtEdge')), (True, True))

    def test_one_at_the_left_edge_of_the_document_is_off_the_screen_as_chromium_says(self):
        """The document clips too (`ax_object.cc` `GetRelativeBounds`), and a box of no width at x=0 is given one there (`ax_tree.cc:1080-1083`): Chromium's own tree has it off the screen (A11-1048)."""
        self.assertEqual((self.is_off('At the edge of the document'), self.node('At the edge of the document').get('cutAtEdge')), (True, None))

    def test_one_in_the_middle_of_it_or_at_the_edge_of_a_box_that_does_not_clip_is_on_the_screen(self):
        for name in ('In the middle', 'Nothing clips it'):
            with self.subTest(name): self.assertEqual((self.is_off(name), self.node(name).get('cutAtEdge')), (False, None))

    def test_one_in_the_middle_of_a_box_lower_on_the_page_than_it_is_tall_is_off_the_screen_as_chromium_compares_it(self):
        self.assertEqual((self.is_off('In the middle, down the page'), self.node('In the middle, down the page').get('cutAtEdge')), (True, True))

    def test_a_box_with_both_sides_is_not_cut_at_an_edge(self):
        sized = next(n for n in self.tree['nodes'] if n.get('name') == 'Of a width and a height' and n['state'].get('focusable'))
        self.assertEqual((bool(sized['state'].get('offscreen')), sized.get('cutAtEdge')), (False, None))

    def test_one_the_focus_cannot_reach_is_left_as_its_box_stands(self):
        with gzip.open(SNAPSHOT, 'rt') as f: raw = json.load(f)
        dom, backend = Dom.of(raw), self.node('Flush with the top')['backendId']
        self.assertEqual([dom.is_offscreen(backend, raw['viewport'], focusable) for focusable in (True, False)], [True, False])

    def test_one_that_holds_an_image_of_a_size_is_on_the_screen(self):
        self.assertFalse(self.is_off('Holds an image'))


class TheChildrenOfABoxOfOneSide(unittest.TestCase):
    def shown(self, width, height, child):
        def box(w, h): return {'location': {'left': 10, 'top': 10, 'width': w, 'height': h}}
        return shown_by_children(box(width, height), {}, [box(*child)], {'pageX': 0, 'pageY': 0, 'clientWidth': 1280, 'clientHeight': 720})

    def test_they_place_it_where_either_side_is_missing(self):
        self.assertEqual([self.shown(300, 0, (80, 40)), self.shown(0, 30, (80, 40))], [True, True])

    def test_not_where_it_has_both(self):
        self.assertFalse(self.shown(300, 30, (80, 40)))


def link(**extra): return node(3, 'link', 'Slide', htmlTag='a', backendId=3, **extra)


MARKED = link(cutAtEdge=True)
TOP = {'pageX': 0, 'pageY': 0, 'clientWidth': 1920, 'clientHeight': 1080}


def tree(t, *nodes, off=(), top=0): return dict(snap(t, *nodes, off=off), viewport=dict(TOP, pageY=top), ms=1)


class ThePredictor(unittest.TestCase):
    def off(self, trees, found, **event):
        return cut_off(trees, next(n for n in trees[-1]['nodes'] if n['ix'] == found), {'t': 1000, **event})

    def test_a_marked_node_is_off_the_screen_with_no_tree_before_the_move(self):
        self.assertTrue(self.off([tree(1200, MARKED, off={3})], 3))

    def test_and_whatever_the_page_scrolled_between_the_trees(self):
        self.assertTrue(self.off([tree(1, MARKED, off={3}), tree(1200, MARKED, off={3}, top=600)], 3))

    def test_not_where_its_children_show_it_nor_where_it_is_not_marked(self):
        self.assertFalse(self.off([tree(1200, MARKED)], 3))
        self.assertFalse(self.off([tree(1200, link(), off={3})], 3))

    def test_the_pages_note_says_so_where_the_tree_after_the_move_has_it_off_or_clipped(self):
        self.assertTrue(self.off([tree(1, link()), tree(1200, link(), off={3})], 3, cutOff=True))
        self.assertTrue(self.off([tree(1, link()), tree(1200, link(clippedBy=9))], 3, cutOff=True))
        self.assertFalse(self.off([tree(1, link()), tree(1200, link(clippedBy=9))], 3))

    def test_the_note_alone_with_a_tree_after_that_shows_it_says_nothing(self):
        self.assertFalse(self.off([tree(1, link()), tree(1200, link())], 3, cutOff=True))

    def test_nor_where_no_tree_after_the_move_has_it(self):
        self.assertFalse(self.off([tree(1, link(clippedBy=9))], 3, cutOff=True))
        self.assertFalse(cut_off([tree(1, link()), tree(1200)], link(), {'t': 1000, 'cutOff': True}))


class TheFocusMove(Voiced):
    def test_a_marked_link_that_arrives_with_the_focus_is_told_off_screen(self):
        self.run_page(tree(1), tab(1000), to(1001, 3, 'Slide', 'a'), tree(1200, MARKED, off={3}))
        self.assertEqual([repeated for *_, repeated in self.said()], ['Slide, focused, off screen'])


class TheNote(unittest.TestCase):
    def test_it_is_put_on_the_focus_that_waits_for_the_browser(self):
        told = []; c = cdp.Cdp.__new__(cdp.Cdp); c.outbox = []; c.out = threading.Lock(); c.on_event = told.append
        waiting = c._deliver({'e': 'focusin', 'seq': 2}, pending=True); waiting['session'] = 's'
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'cut', 'seq': 2})}})
        c._release(waiting)
        self.assertEqual([(event['e'], event.get('cutOff')) for event in told], [('focusin', True)])


NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The second argument is the case. A carousel's viewport of 400px starts 400px into the window, and the second Tab reaches `#two`, a slide of 300px placed in it.
DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], CASE = process.argv[2];
const LEFT = {outside: -300, unclipped: -300, smooth: -300, gliding: -310, sliding: -310, partly: -200, inside: 0};
const STYLE = {smooth: 'html{scroll-behavior:smooth}', gliding: '#track{transition:margin-left 5s}#track:focus-within{margin-left:10px}', sliding: '#two{transition:margin-left 5s}#two:focus{margin-left:10px}'};
const PAGE = `<body style="margin:0"><style>${STYLE[CASE] || ''}</style><a href="#a">one</a>
  <div style="position:relative;margin-left:400px;width:400px;height:100px;overflow:${CASE === 'unclipped' ? 'visible' : 'hidden'}"><div id="track"><a href="#b" id="two" style="position:absolute;left:${LEFT[CASE]}px;top:0;width:300px;height:50px">two</a></div></div>`;
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.goto('data:text/html,' + encodeURIComponent(PAGE));
  await page.keyboard.press('Tab'); await page.keyboard.press('Tab');
  await page.waitForTimeout(200);
  const moves = told.filter(n => n.e === 'focusin');
  const cut = told.some(n => n.e === 'cut' && n.seq === moves[moves.length - 1].seq);
  await browser.close();
  console.log(JSON.stringify({cut, heard: moves.length}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class WhatABoxAboveCutsOff(unittest.TestCase):
    def cut(self, case):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER, case], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        self.assertEqual(got['heard'], 2, 'both links heard as they take the focus')
        return got['cut']

    def test_a_slide_wholly_outside_its_viewport_is_told_though_it_is_in_the_window(self):
        self.assertTrue(self.cut('outside'))

    def test_one_partly_or_wholly_inside_it_is_not(self):
        for case in ('partly', 'inside'):
            with self.subTest(case): self.assertFalse(self.cut(case))

    def test_nor_one_in_a_box_that_does_not_clip(self):
        self.assertFalse(self.cut('unclipped'))

    def test_nor_one_the_browser_may_still_be_scrolling_to(self):
        self.assertFalse(self.cut('smooth'))

    def test_nor_one_that_is_still_gliding_itself_or_with_a_box_above(self):
        for case in ('gliding', 'sliding'):
            with self.subTest(case): self.assertFalse(self.cut(case))


if __name__ == '__main__': unittest.main()
