"""A11-1129: rules of `off screen` that a reading of the focused element lacked. Small generated pages, asked of Chromium itself beside the page's reading (`ask_chromium`, test_a11_1030_off_screen.py), in a real browser:
skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing.
"""
import json, os, subprocess, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_script
from predictor import off_screen
from test_a11_1030_off_screen import BARE, MIDDLEWARE, NODE, PLAYWRIGHT_FROM, WALK, ask_chromium


def beside_chromium(test, pages):
    """{name: (whether Chromium calls the control `target` of each of `pages` off screen, whether Foresay does over the page's reading)}, each page with `target` focused."""
    if not NODE: test.skipTest('node is not installed')
    if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): test.skipTest('playwright is not installed: pnpm --dir middleware install')
    read = ask_chromium({name: (html, 'target') for name, html in pages.items()}, page_script.LISTENER)
    if read is None: test.skipTest('no Chromium')
    return {name: (chromiums.get('target'), off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': readings[-1]})) for name, (chromiums, readings) in read.items()}


def empty_link(css, inner='x', around='{}'):
    """A link of 48 x 0 whose text has no size, in the window, with `css` for its pseudo-elements."""
    link = f'<a href="#t" id="target" aria-label="target" style="display:block;position:absolute;left:100px;top:100px;width:48px;height:0;font-size:0">{inner}</a>'
    return f'{BARE}<style>{css}</style>{around.format(link)}'


PADDED = 'padding:16px 0 16px 48px'
# name: (the page, whether Chromium calls the link off screen)
PSEUDO_PAGES = {
    'textalone': (empty_link(''), True),
    'inlinebefore': (empty_link(f'#target::before{{content:"";{PADDED}}}'), False),
    'inlineafter': (empty_link(f'#target::after{{content:"";{PADDED}}}'), False),
    'oneaxis': (empty_link('#target::before{content:"";padding:16px 0}'), True),
    'inlineblock': (empty_link('#target::before{content:"";display:inline-block;width:30px;height:30px}'), False),
    'bordered': (empty_link('#target::before{content:"";display:inline-block;border:5px solid}'), False),
    'blockempty': (empty_link('#target::before{content:"";display:block;width:30px;height:30px}'), True),
    'absoluteempty': (empty_link('#target::before{content:"";position:absolute;width:30px;height:30px}'), True),
    'blockwords': (empty_link('#target::before{content:"go";display:block;font-size:20px}'), False),
    'blockspace': (empty_link('#target::before{content:" ";display:block;width:30px;height:30px}'), True),
    'inlinewords': (empty_link('#target::before{content:"go";font-size:20px}'), False),
    'wordsofnosize': (empty_link('#target::before{content:"go"}'), True),
    'noalternative': (empty_link(f'#target::before{{content:"" / "";{PADDED}}}'), True),
    'alternative': (empty_link(f'#target::before{{content:"" / "go";{PADDED}}}'), False),
    # an inline box is one line high with nothing in it
    'acrossonly': (empty_link('#target::before{content:"";font-size:20px;padding:0 16px}'), False),
    'downonly': (empty_link('#target::before{content:"";font-size:20px;padding:16px 0}'), True),
    'borderbox': (empty_link('#target::before{content:"";display:inline-block;box-sizing:border-box;padding:8px}'), False),
    'clearfix': (empty_link('#target::before{content:" ";display:table;width:30px;height:30px}'), True),
    'ininline': (empty_link('#target{display:inline!important;position:static!important}#target::before{content:"";display:block;width:30px;height:30px}'), False),
    'picture': (empty_link('#target::before{content:url("data:image/gif;base64,R0lGODlhAQABAAAAACw=");padding:8px}'), False),
    'undisplayed': (empty_link(f'#target::before{{content:"";display:none;{PADDED}}}'), True),
    'invisible': (empty_link(f'#target::before{{content:"";visibility:hidden;{PADDED}}}'), False),      # ignored, and still in the tree
}

# A replaced element draws no `::before`, though its style says one: {name: (the element, what closes it, whether Chromium calls it off screen with the pseudo-element)}
REPLACED = {'img': ('img alt="a"', '', True), 'video': ('video', '</video>', True), 'iframe': ('iframe', '</iframe>', True), 'canvas': ('canvas', '</canvas>', True), 'select': ('select', '</select>', True),
    'audio': ('audio controls', '</audio>', True), 'inputbutton': ('input type="button"', '', True), 'checkbox': ('input type="checkbox"', '', True), 'range': ('input type="range"', '', True),
    'progress': ('progress', '</progress>', True), 'svg': ('svg', '</svg>', True), 'object': ('object', '</object>', True), 'objectwithfallback': ('object', 'x</object>', False), 'meter': ('meter', '</meter>', False),
    'pressed': ('button', '</button>', False)}
for name, (opened, closed, off) in REPLACED.items():
    PSEUDO_PAGES[name] = (f'{BARE}<style>#target::before{{content:"x";display:inline-block;width:30px;height:30px}}</style><{opened} id="target" tabindex="0" role="button" aria-label="target" '
                          f'style="display:block;position:absolute;left:100px;top:100px;width:0;height:0;padding:0;border:0;margin:0;min-width:0;min-height:0;font-size:0">{closed}', off)


UNLISTED_BY_159 = ('video', 'audio')      # Chromium 159's own dump holds no control of no size made of either, where 160 and 161 do


class AnEmptyBoxIsWhereItsPseudoElementsAre(unittest.TestCase):
    def test_beside_chromium(self):
        got = beside_chromium(self, {name: html for name, (html, _) in PSEUDO_PAGES.items()})
        for name, (chromiums, foresays) in got.items():
            off = PSEUDO_PAGES[name][1]
            if chromiums is None and name in UNLISTED_BY_159: chromiums = off      # Foresay is still held to it
            with self.subTest(name): self.assertEqual((chromiums, foresays), (off, off))


def holding(box, link='display:block', css='', inside=''):
    """`start`, then a box of `box` around the link `target`, on a page that scrolls."""
    return (f'<body style="margin:0;height:3000px"><style>{css}</style><a href="#s" id="start" style="position:absolute;left:10px;top:10px">start</a>'
            f'<div id="box" style="{box}"><a href="#t" id="target" aria-label="target" style="{link}">target</a>{inside}</div>')


CLIPPED_AWAY = 'position:absolute;left:-1px;top:-1px;width:1px;height:1px;overflow:hidden'
FIXED_ABOVE = 'position:fixed;left:10px;top:-90px'
WRAPPER = 'margin-top:100px;width:400px;height:100px;overflow:hidden'
FILLER = '<div style="width:2000px;height:500px"></div>'      # what makes the wrapper scroll
# name: (the page, whether the page reads the link as the one NVDA goes on to: out of every scroll's reach)
HELD_PAGES = {
    'clippedaway': (holding(CLIPPED_AWAY), True),
    'clippedinwindow': (holding('position:absolute;left:300px;top:300px;width:1px;height:1px;overflow:hidden'), False),
    'listinwindow': (holding('position:absolute;left:10px;top:50px;width:200px;height:50px;overflow:auto', 'display:block;margin-top:500px'), False),
    'fixedoutside': (holding('position:fixed;left:10px;top:-90px;width:200px;height:50px;overflow:hidden', 'display:block;margin-top:200px'), True),
    'broughtin': (holding(CLIPPED_AWAY, css='#box:focus-within{left:10px!important;top:100px!important;width:100px!important;height:40px!important}'), False),
    'unclipped': (holding(CLIPPED_AWAY, 'display:block;margin:100px 0 0 100px;width:60px', css='#box:focus-within{overflow:visible!important}'), False),
    'belowthefold': (holding('position:absolute;left:10px;top:2000px;width:200px;height:50px;overflow:auto', 'display:block;margin-top:200px'), False),
    # an absolute link gets past a static box that scrolls, which then does not hold it
    'escapes': (holding('width:1px;height:1px;margin-top:-50px;overflow:hidden', 'position:absolute;left:10px;top:2000px'), False),
    # a fixed link gets past a positioned box that scrolls, which then does not hold it
    'fixedinrelative': (holding(f'position:relative;{WRAPPER}', FIXED_ABOVE, inside=FILLER), True),
    'fixedinsticky': (holding(f'position:sticky;{WRAPPER}', FIXED_ABOVE, inside=FILLER), True),
    'fixedindrawer': (holding(f'position:relative;{WRAPPER}', 'display:block', inside=FILLER).replace('<a href="#t"', '<div style="position:fixed;left:-300px;top:10px;width:200px"><a href="#t"').replace('>target</a>', '>target</a></div>'), True),
    # a transformed box holds a fixed link
    'fixedintransformed': (holding('position:absolute;left:10px;top:-90px;width:200px;height:50px;overflow:hidden;transform:translateX(0)', 'position:fixed;left:0;top:200px'), True),
    # a focus style of `overflow` that unclips nothing
    'wraps': (holding('', FIXED_ABOVE, css='a:focus{overflow-wrap:anywhere;overflow-anchor:none}'), True),
    'clipsmore': (holding('', FIXED_ABOVE, css='#target:focus{overflow:hidden;text-overflow:ellipsis}'), True),
}


class TheNextElementIsJudgedByTheBoxThatScrollsIt(unittest.TestCase):
    def walked(self, html):
        """The reading of `start`, which a Tab reaches, or None where there is no Chromium."""
        out = subprocess.run([NODE, '-e', WALK, page_script.LISTENER, html, '500'], capture_output=True, text=True, timeout=120, cwd=PLAYWRIGHT_FROM)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if isinstance(got, dict): self.skipTest(got['skip'])
        return next(n for n in got if n['e'] == 'reading')

    def test_beside_chromium(self):
        chromiums = beside_chromium(self, {name: html for name, (html, _) in HELD_PAGES.items()})
        for name, (html, read) in HELD_PAGES.items():
            with self.subTest(name):
                reading = self.walked(html)
                found = reading['next']
                self.assertEqual(bool(found), read)
                if not found: continue
                self.assertTrue(chromiums[name][0], 'Chromium calls it off screen with the focus on it')
                self.assertTrue(off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': {**reading, 'elements': found['elements'], 'frame': None}}))


if __name__ == '__main__': unittest.main()
