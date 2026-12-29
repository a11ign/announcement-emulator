"""A11-1129: rules of `off screen` that a reading of the focused element lacked. Small generated pages, asked of Chromium itself beside the page's reading (`ask_chromium`, test_a11_1030_off_screen.py), in a real browser:
skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing.
"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_script
from predictor import off_screen
from test_a11_1030_off_screen import BARE, MIDDLEWARE, NODE, ask_chromium


def beside_chromium(test, pages):
    """{name: (whether Chromium calls the control `target` of each of `pages` off screen, whether Foresay does over the page's reading)}, each page with `target` focused."""
    if not NODE: test.skipTest('node is not installed')
    if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): test.skipTest('playwright is not installed: pnpm --dir middleware install')
    read = ask_chromium({name: (html, 'target') for name, html in pages.items()}, page_script.LISTENER)
    if read is None: test.skipTest('no Chromium')
    return {name: (chromiums['target'], off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': readings[-1]})) for name, (chromiums, readings) in read.items()}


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


class AnEmptyBoxIsWhereItsPseudoElementsAre(unittest.TestCase):
    def test_beside_chromium(self):
        got = beside_chromium(self, {name: html for name, (html, _) in PSEUDO_PAGES.items()})
        for name, (chromiums, foresays) in got.items():
            with self.subTest(name): self.assertEqual((chromiums, foresays), (PSEUDO_PAGES[name][1],) * 2)


if __name__ == '__main__': unittest.main()
