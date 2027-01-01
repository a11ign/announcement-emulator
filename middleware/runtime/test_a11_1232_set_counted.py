"""A11-1232: the page counts the elements of the focused element's kind with its reading too (page_script.py `LISTENER`, `ofKind`), which is NVDA+Tab's moment, so a set that grew before it is known to have grown
where no tree had been read by then (predictor/as_at_focus.py `set_grown_by_the_question`). The listener in a real Chromium; skipped where node, playwright or a Chromium is missing; `AE_CHROME` names another."""
import pathlib, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from page_script import LISTENER
from test_a11_1110_typed import driven

NODE = shutil.which('node')
FEED = r"""
const {chromium} = require('@playwright/test');
const listener = require('node:fs').readFileSync(0, 'utf8');
// a feed that takes in one more card 20 ms after a card has the focus
const FEED = '<ul><li tabindex="0">Card 1</li></ul><button>After</button><script>document.querySelector("li").addEventListener("focus", () => setTimeout(() => document.querySelector("ul").insertAdjacentHTML("beforeend", "<li>Card 2</li>"), 20));</scr' + 'ipt>';

(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await (await browser.newContext()).newPage(), told = [];
  await page.exposeBinding('__ae', (_, message) => told.push(JSON.parse(message)));
  await page.addInitScript(listener);
  await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: FEED}));
  await page.goto('https://pages.test/');
  await page.keyboard.press('Tab');
  await page.waitForTimeout(1500);
  const first = Object.fromEntries(['focusin', 'reading'].map((name) => [name, told.find((message) => message.e === name).ofKind]));
  await page.keyboard.press('Tab');
  await page.waitForTimeout(1500);
  console.log(JSON.stringify({...first, button: told.filter((message) => message.e === 'reading').at(-1).ofKind ?? null}));
  await browser.close();
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class TheCountWithTheReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.got = driven(FEED, stdin=LISTENER)

    def test_the_reading_counts_what_came_since_the_focus(self):
        self.assertEqual((self.got['focusin'], self.got['reading']), (1, 2))

    def test_an_element_with_no_place_in_a_set_has_no_count(self):
        self.assertIsNone(self.got['button'])


if __name__ == '__main__': unittest.main()
