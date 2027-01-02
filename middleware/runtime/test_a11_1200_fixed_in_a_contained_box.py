"""A11-1200: a jump's scroll to a control that is fixed inside a box, as Chromium makes it (rules.md `sweep-scroll`; src/scroll-as-nvda.ts `holdsFixed`).

A `position: fixed` element is fixed to the window only where no box around it holds it (Chromium's `ComputeIsFixedContainer`, layout_object.cc:2025). Where one does, a jump scrolls the page to the element. The pages of
sample-suite/pages/a11-1200 are made up. Each case of `held.html` is scrolled twice in a real Chromium, loaded afresh: by the package's `scrollToAsNvda`, and by the browser's own `DOM.scrollIntoViewIfNeeded`,
the scroll NVDA asks for. `footer.html` is read by the runtime with real NVDA, through `readListsAsNvda`.
The tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or, for the lists, NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_a11_1110_typed import driven
from test_a11_1127_lists_as_scrolled import DRIVE as LISTS_DRIVE
from test_aria_hidden import HAVE, PYTHON

NODE = shutil.which('node')
# the box holds the button: the page is scrolled to it
HELD = {
    'content-visibility-auto': {'css': 'content-visibility: auto'},
    'content-visibility-hidden': {'css': 'content-visibility: hidden'},
    'contain-layout': {'css': 'contain: layout'},
    'preserve-3d': {'css': 'transform-style: preserve-3d'},
    'offset-path': {'css': "offset-path: path('M 200 3100 L 300 3100')"},
    'will-change-contain': {'css': 'will-change: contain'},
    'will-change-transform': {'css': 'will-change: transform'},
    'will-change-filter': {'css': 'will-change: filter'},
    'will-change-backdrop-filter': {'css': 'will-change: backdrop-filter'},
    'filter-on-an-inline-box': {'css': 'filter: blur(0)', 'as': 'span'},
    'transform-on-a-row': {'css': 'transform: scale(1)', 'as': 'row'},
    'foreign-object': {'as': 'svg'},
    'will-change-transform-style': {'css': 'will-change: transform-style'},
    'will-change-prefixed-transform-style': {'css': 'will-change: -webkit-transform-style'},
    'transform-on-an-inline-fieldset': {'css': 'display: inline; transform: scale(1)', 'as': 'fieldset'},
    'containment-on-an-inline-button': {'css': 'display: inline; contain: layout', 'as': 'control'},
}
# nothing holds it: it is fixed to the window, which no scroll of the page moves
FIXED_TO_THE_WINDOW = {
    'no-style': {},
    'transform-on-an-inline-box': {'css': 'transform: scale(2)', 'as': 'span'},
    'containment-on-an-inline-box': {'css': 'contain: layout', 'as': 'span'},
    'containment-on-a-row': {'css': 'contain: layout', 'as': 'row'},
    'content-visibility-on-a-row-group': {'css': 'content-visibility: auto', 'as': 'group'},
    'a-box-of-no-box': {'css': 'display: contents; filter: blur(0); contain: layout'},
    'filter-on-the-root': {'css': 'filter: blur(0)', 'as': 'root'},
    'will-change-another-property': {'css': 'will-change: background-position'},
    'content-visibility-on-an-inline-list-item': {'css': 'display: inline list-item; content-visibility: auto', 'as': 'span'},
    'containment-on-ruby-text': {'css': 'contain: layout', 'as': 'rt'},
}
# an absolute button: the box that says it will be positioned holds it, so the scroller around that box is scrolled (:2093)
ABSOLUTE = {'absolute-in-will-change-position': {'css': 'will-change: position', 'as': 'scroller', 'position': 'absolute'}}
CASES = {**HELD, **FIXED_TO_THE_WINDOW, **ABSOLUTE}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const [middleware, cases] = process.argv.slice(1);

(async () => {
  const {scrollToAsNvda} = await import(pathToFileURL(middleware + '/../foresay-playwright/src/scroll-as-nvda.ts').href);
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await (await browser.newContext({viewport: {width: 1008, height: 729}})).newPage();
  await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(middleware + '/sample-suite/pages/a11-1200/held.html', 'utf8')}));
  const cdp = await page.context().newCDPSession(page);
  const scrolled = async (of, scroll) => {
    await page.goto('https://pages.test/?' + new URLSearchParams(of));
    await scroll(await page.$('#target'));
    return page.evaluate(() => [scrollY, document.getElementById('scroller')?.scrollTop ?? 0]);
  };
  const got = {};
  for (const [name, of] of Object.entries(JSON.parse(cases))) {
    got[name] = {
      ours: await scrolled(of, (button) => scrollToAsNvda(button)),
      chromium: await scrolled(of, async () => {
        const {result} = await cdp.send('Runtime.evaluate', {expression: 'document.querySelector("#target")'});
        await cdp.send('DOM.scrollIntoViewIfNeeded', {objectId: result.objectId});
      }),
    };
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class TheScrollToAControlInABox(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.got = driven(DRIVE, str(RUNTIME.parent), json.dumps(CASES))

    def assert_as_chromium(self, name):
        got = self.got[name]
        for ours, theirs in zip(got['ours'], got['chromium']):
            self.assertAlmostEqual(ours, theirs, delta=1, msg=f'{name}: {got}')

    def test_a_box_that_holds_its_fixed_button_is_scrolled_to(self):
        for name in HELD:
            with self.subTest(name):
                self.assertGreater(self.got[name]['chromium'][0], 0)
                self.assert_as_chromium(name)

    def test_a_button_fixed_to_the_window_does_not_scroll_the_page(self):
        for name in FIXED_TO_THE_WINDOW:
            with self.subTest(name):
                self.assertEqual(self.got[name]['chromium'], [0, 0])
                self.assert_as_chromium(name)

    def test_an_absolute_button_is_held_by_a_box_that_will_be_positioned(self):
        for name in ABSOLUTE:
            self.assertGreater(self.got[name]['chromium'][1], 0)
            self.assert_as_chromium(name)


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheListsOfAFooterDrawnNearTheWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        drive = LISTS_DRIVE.replace('/a11-1127/', '/a11-1200/')
        case = [{'name': 'footer', 'page': 'footer', 'on': True}]
        cls.got = driven(drive, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), json.dumps(case), '')['footer']
        print(json.dumps(cls.got, indent=1), file=sys.stderr)      # the words, for the pull request

    def test_what_the_scroll_to_the_last_button_drew_is_listed(self):
        self.assertEqual(self.got['errors'], [])
        loaded, asked = (self.got[which]['lists']['formFields'] for which in ('load', 'asked'))
        language = 'main landmark, Language, combo box, collapsed'
        self.assertIn(language, loaded)
        self.assertNotIn('Newsletter, button', loaded)
        self.assertIn(language + ', English', asked)
        self.assertIn('Newsletter, button', asked)


if __name__ == '__main__': unittest.main()
