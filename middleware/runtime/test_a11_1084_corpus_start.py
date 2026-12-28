"""A11-1084: where the corpus walk starts, the page is scrolled as NVDA's `Control+Home` leaves it (sample-suite/tests/corpus/start.ts): what the document starts with is in view, and the page never hears the key.

In a real Chromium. Skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, unittest

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent
START = MIDDLEWARE / 'sample-suite' / 'tests' / 'corpus' / 'start.ts'

DRIVE = r"""
const {chromium} = require('@playwright/test');
const PAGES = {
  'starts at the top of the document': '<a href="#x">Skip to content</a><div style="height:4000px"></div><a href="#y">Low</a>',
  'starts with what stays in view': '<div style="position:fixed;top:0"><a href="#x">Menu</a></div><div style="height:4000px"></div>',
};
(async () => {
  const {startAtDocumentStart} = await import(require('node:url').pathToFileURL(process.argv[1]).href);
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { return console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); }
  const got = {};
  for (const [name, html] of Object.entries(PAGES)) {
    const page = await browser.newPage();
    await page.setContent(html);
    await page.evaluate(() => { scrollTo(0, 2000); window.heard = []; document.addEventListener('keydown', (e) => window.heard.push(e.key)); });
    await startAtDocumentStart(page);
    got[name] = await page.evaluate(() => ({scrollY, heard: window.heard.filter((key) => key === 'Home')}));
    await page.keyboard.press('Tab');
    got[name].firstStop = await page.evaluate(() => document.activeElement.textContent);
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(), 'needs node and playwright: pnpm --dir middleware install')
class TheCorpusWalkStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ran = subprocess.run([NODE, '-e', DRIVE, str(START)], capture_output=True, text=True, timeout=300, cwd=MIDDLEWARE, env=os.environ)
        if ran.returncode: raise RuntimeError(ran.stderr[-4000:])
        cls.got = json.loads(ran.stdout.splitlines()[-1])
        if 'skip' in cls.got: raise unittest.SkipTest(cls.got['skip'])

    def test_what_the_document_starts_with_is_scrolled_into_view_and_the_page_hears_no_home(self):
        got = self.got['starts at the top of the document']
        self.assertLess(got['scrollY'], 50)      # as far as the first link, under the body's margin
        self.assertEqual(got['heard'], [])
        self.assertEqual(got['firstStop'], 'Skip to content')      # the scroll did not move where the browser's Tab starts

    def test_a_page_whose_start_is_in_view_is_left_where_it_was(self):
        self.assertEqual(self.got['starts with what stays in view'], {'scrollY': 2000, 'heard': [], 'firstStop': 'Menu'})


if __name__ == '__main__': unittest.main()
