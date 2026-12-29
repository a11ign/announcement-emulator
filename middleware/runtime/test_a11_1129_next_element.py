"""A11-1129: the element NVDA's own Tab goes on to is judged by the outermost box that scrolls it. Small generated pages, asked of Chromium itself beside the page's reading, in a real browser:
skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing.
"""
import json, os, subprocess, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_script
from predictor import off_screen
from test_a11_1030_off_screen import NODE, PLAYWRIGHT_FROM, WALK, beside_chromium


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
