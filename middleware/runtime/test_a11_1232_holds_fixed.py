"""A11-1232: which boxes hold the fixed boxes inside them, Chromium's `LayoutObject::ComputeIsFixedContainer` (layout_object.cc:2025), is said three times: page_dom.py `holds_fixed` (a DOMSnapshot, and a reading
of the page), page_script.py `holdsFixed` (in the page) and src/scroll-as-nvda.ts (a jump's scroll). Here one set of cases goes through all of them beside a real Chromium, so that they cannot part again
(rules.md `off-screen`, `sweep-scroll`).

Each case is A11-1200's `held.html` with a style on the box round a fixed button: where the box holds it, the scroll NVDA asks for (`DOM.scrollIntoViewIfNeeded`) brings it in. The browser tests skip where node,
playwright (`pnpm --dir middleware install`) or a Chromium is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, re, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
import converted_again, page_dom, page_raw, page_script
from test_a11_1110_typed import driven
from test_a11_1200_fixed_in_a_contained_box import FIXED_TO_THE_WINDOW, HELD

NODE = shutil.which('node')
MORE = {
    'transform': {'css': 'transform: scale(1)'}, 'translate': {'css': 'translate: 0px'}, 'rotate': {'css': 'rotate: 0deg'}, 'scale': {'css': 'scale: 1'}, 'perspective': {'css': 'perspective: 10px'},
    'offset-position': {'css': 'offset-position: 10px 10px'}, 'offset-position-auto': {'css': 'offset-position: auto'}, 'transform-style-flat': {'css': 'transform-style: flat'},
    'filter': {'css': 'filter: blur(0)'}, 'backdrop-filter': {'css': 'backdrop-filter: blur(1px)'}, 'will-change-offset-path': {'css': 'will-change: offset-path'},
    'will-change-offset-position': {'css': 'will-change: offset-position'}, 'will-change-perspective': {'css': 'will-change: perspective'},
    'contain-paint': {'css': 'contain: paint'}, 'contain-size': {'css': 'contain: size'},
    'will-change-transform-on-an-inline-box': {'css': 'will-change: transform', 'as': 'span'}, 'preserve-3d-on-an-inline-box': {'css': 'transform-style: preserve-3d', 'as': 'span'},
    'containment-on-a-row-group': {'css': 'contain: paint', 'as': 'group'},
    'will-change-prefixed-filter': {'css': 'will-change: -webkit-filter'}, 'will-change-prefixed-perspective': {'css': 'will-change: -webkit-perspective'},
    # prefixes the browser does not know
    'will-change-prefixed-backdrop-filter': {'css': 'will-change: -webkit-backdrop-filter'}, 'will-change-prefixed-translate': {'css': 'will-change: -webkit-translate'},
}
# of this ticket's own page: elements that A11-1200's has no case for
OWN = {
    'a-marquee': {'as': 'marquee'}, 'an-inline-marquee': {'as': 'marquee', 'css': 'display: inline'},
    'transform-on-an-inline-object': {'as': 'object', 'css': 'transform: scale(1)'}, 'transform-on-a-block-object': {'as': 'object', 'css': 'display: block; transform: scale(1)'},
}
CASES = {**HELD, **FIXED_TO_THE_WINDOW, **MORE, **{name: {**of, 'page': 'a11-1232'} for name, of in OWN.items()}}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const [middleware, cases, styles, readStyles, inPage] = process.argv.slice(1);

(async () => {
  const {scrollToAsNvda} = await import(pathToFileURL(middleware + '/../foresay-playwright/src/scroll-as-nvda.ts').href);
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await (await browser.newContext({viewport: {width: 1008, height: 729}})).newPage();
  await page.route('https://pages.test/**', (route) => {
    const folder = new URL(route.request().url()).searchParams.get('page') ?? 'a11-1200';
    return route.fulfill({contentType: 'text/html', body: readFileSync(middleware + '/sample-suite/pages/' + folder + '/held.html', 'utf8')});
  });
  const cdp = await page.context().newCDPSession(page);
  const got = {};
  for (const [name, of] of Object.entries(JSON.parse(cases))) {
    const load = () => page.goto('https://pages.test/?' + new URLSearchParams(of));
    await load();
    const snapshot = await cdp.send('DOMSnapshot.captureSnapshot', {computedStyles: JSON.parse(styles)});
    const asked = await page.evaluate(([source, names]) => {
      const holdsFixed = eval('(() => {' + source + ' return holdsFixed; })()');
      const above = [];
      for (let n = document.getElementById('target').parentElement; n; n = n.parentElement) above.push(n);
      return {inPage: above.some(holdsFixed), reading: above.map((n) => ({tag: n.localName.toLowerCase(), style: Object.fromEntries(names.map((name) => [name, getComputedStyle(n).getPropertyValue(name)]))}))};
    }, [inPage, JSON.parse(readStyles)]);
    await load();
    await scrollToAsNvda(await page.$('#target'));
    const ours = await page.evaluate(() => scrollY > 0);
    await load();
    const {result} = await cdp.send('Runtime.evaluate', {expression: 'document.querySelector("#target")'});
    await cdp.send('DOM.scrollIntoViewIfNeeded', {objectId: result.objectId});
    got[name] = {chromium: await page.evaluate(() => scrollY > 0), scroll: ours, snapshot, ...asked};
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


def in_page_source():
    return re.search(r'\n  const holdsFixed = .*?\n  };\n', page_script.LISTENER, re.S).group(0)


def read_styles():
    return re.findall(r"'([^']+)'", re.search(r'const READ_STYLES = \[(.*?)\];', page_script.LISTENER).group(1))


def held_in_snapshot(snapshot):
    dom = page_dom.Dom(snapshot)
    element = next(e for e in dom.by_backend.values() if e['attrs'].get('id') == 'target')
    while element['up'] is not None:
        element = dom.get(element['up'])
        if page_dom.holds_fixed(element): return True
    return False


@unittest.skipUnless(NODE, 'needs node')
class EachSaysWhatChromiumDoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(RUNTIME.parent), json.dumps(CASES), json.dumps(page_raw.STYLES), json.dumps(read_styles()), in_page_source())

    def test_every_case(self):
        for name, got in self.got.items():
            with self.subTest(name):
                said = {'snapshot': held_in_snapshot(got['snapshot']), 'reading': any(map(page_dom.holds_fixed, got['reading'])), 'inPage': got['inPage'], 'scroll': got['scroll']}
                self.assertEqual(said, dict.fromkeys(said, got['chromium']))

    def test_the_cases_are_of_both_kinds(self):
        self.assertEqual({got['chromium'] for got in self.got.values()}, {True, False})


def element(tag, display='block', **style): return {'tag': tag, 'style': {'display': display, **{name.replace('_', '-'): value for name, value in style.items()}}}


class WhatNoPageCanShow(unittest.TestCase):
    """No element of a page is inside these, so no scroll shows what they hold."""
    def test_a_text_control_and_a_foreign_object_always_hold(self):
        for tag in ('input', 'textarea', 'foreignobject'): self.assertTrue(page_dom.holds_fixed(element(tag, 'inline')), tag)

    def test_a_style_an_older_recording_does_not_have_is_not_set(self):
        real = {'display': 'block', 'contain': 'none', 'will-change': 'auto', 'content-visibility': 'visible'}
        old = {name: real.get(name, 'none') for name in page_raw.STYLES[:page_raw.STYLES.index('transform-style')]}
        self.assertFalse(page_dom.holds_fixed({'tag': 'div', 'style': old}))


class APatchOfAList(unittest.TestCase):
    """converted_again.py: a style asked only whether it is `none` may move without the page being converted again."""
    def check(self, name, old, new):
        converted_again.refuse_change_of_element({'style': {name: old}}, {'style': {name: new}})

    def test_one_offset_path_for_another_is_patched(self): self.check('offset-path', 'path("M 0 0 L 1 1")', 'path("M 0 0 L 2 2")')

    def test_a_box_that_begins_to_hold_is_not(self):
        for name, old, new in (('offset-path', 'none', 'path("M 0 0 L 1 1")'), ('transform-style', 'flat', 'preserve-3d'), ('offset-position', 'normal', '0px 0px')):
            with self.subTest(name), self.assertRaises(converted_again.Unpatchable): self.check(name, old, new)


if __name__ == '__main__': unittest.main()
