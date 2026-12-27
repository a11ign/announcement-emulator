"""A11-1053: a browser launched as a run launches it, a team's `--disable-blink-features` first and the middleware's arguments after it (src/config.ts), has both switches. Chromium 160 and later then keep an image whose `alt`
is white space only; an older Chromium keeps it anyway, so there the browser's own command line is what says the switch arrived.

In a real browser, through Playwright's own launch; `AE_CHROME` names another Chromium to run. Skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, pathlib, shutil, subprocess, unittest

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

DRIVE = r"""
const {chromium} = require('@playwright/test');
(async () => {
  const {browserArgs} = await import(process.cwd() + '/src/launch.ts');
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: ['--disable-blink-features=AutomationControlled', ...browserArgs('a-mark'), '--enable-automation']}); }  // the last: without it the browser does not say its command line
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage();
  await page.setContent('<a href="#a"><img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==" alt=" "></a>');
  const {nodes} = await (await page.context().newCDPSession(page)).send('Accessibility.getFullAXTree');
  const {arguments: line} = await (await browser.newBrowserCDPSession()).send('Browser.getBrowserCommandLine');
  console.log(JSON.stringify({switches: line.filter(a => a.startsWith('--disable-blink-features=')), webdriver: await page.evaluate(() => navigator.webdriver), images: nodes.filter(n => n.role?.value === 'image').length}));
  await browser.close();
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class ATeamsOwnSwitch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): raise unittest.SkipTest('playwright is not installed: pnpm --dir middleware install')
        ran = subprocess.run([NODE, '-e', DRIVE], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if ran.returncode: raise RuntimeError(ran.stderr[-2000:])
        cls.got = json.loads(ran.stdout)
        if 'skip' in cls.got: raise unittest.SkipTest(cls.got['skip'])

    def test_the_browser_has_the_middlewares_switch_and_the_teams(self):
        self.assertIn('--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty', self.got['switches'])
        self.assertIn('--disable-blink-features=AutomationControlled', self.got['switches'])

    def test_the_teams_switch_still_acts(self):
        self.assertFalse(self.got['webdriver'])

    def test_the_image_with_a_white_space_alt_is_in_the_tree(self):
        self.assertEqual(self.got['images'], 1)


if __name__ == '__main__': unittest.main()
