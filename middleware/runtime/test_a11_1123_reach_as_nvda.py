"""A11-1123: the test reaches its field as NVDA does, and what NVDA's code then says.

The field is the one NVDA's buffer holds, scrolled to as NVDA's `scrollIntoView` scrolls, then focused, and in an agreement run returned once its reading has ended (sample-suite/tests/corpus/field.ts
`reachField`). Where a box is left is tested in sample-suite/tests/field/a11-1123-reach-as-nvda.spec.ts. Here: the words of the runtime with real NVDA over the generated pages of sample-suite/pages/a11-1123, with a
key typed as soon as the field is returned. The words are NVDA+Tab's, which the boxes hear before they type. The tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven

NODE = shutil.which('node')
SUITE = RUNTIME.parent / 'sample-suite'
PAGES = ('slides-back', 'below', 'box', 'smooth', 'no-width')

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, suite, pages, folder, width, height] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const {reachField, walkField} = await import(pathToFileURL(suite + '/tests/corpus/field.ts').href);
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const name of JSON.parse(pages)) {
    // a runtime and a page of its own for each case, so that none depends on the one before
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext({viewport: {width: Number(width), height: Number(height)}, reducedMotion: 'reduce'});
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${suite}/pages/${folder}/${name}.html`, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    await page.goto(`https://pages.test/?case=${name}`);
    await loaded;
    await page.waitForTimeout(1000);      // the load has gone quiet
    await reachField(await walkField(page), {waitForReading: true});
    await page.keyboard.type('zq');      // no wait of the test's own
    await page.waitForTimeout(1500);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    got[name] = {
      focus: records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => r.repeatFocus),
      errors: records.filter((r) => r.kind === 'error').map((r) => r.message),
    };
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class AsNvdaReachesIt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(SUITE), json.dumps(PAGES), 'a11-1123', '1008', '729')
        print(json.dumps({name: got['focus'] for name, got in cls.got.items()}, indent=1), file=sys.stderr)      # the words, for the pull request

    def told(self, name):
        self.assertEqual(self.got[name]['errors'], [], name)
        return ' / '.join(self.got[name]['focus'])

    def test_a_header_that_slides_back_is_at_rest_when_the_key_is_typed(self):
        self.assertIn('Name', self.told('slides-back'))
        self.assertNotIn('off screen', self.told('slides-back'))

    def test_a_field_below_the_window_is_said_on_the_screen(self):
        self.assertIn('Name', self.told('below'))
        self.assertNotIn('off screen', self.told('below'))

    def test_a_field_in_a_scrolling_box_is_said_on_the_screen(self):
        self.assertIn('Name', self.told('box'))
        self.assertNotIn('off screen', self.told('box'))

    def test_a_field_on_a_smooth_page_is_said_on_the_screen(self):
        self.assertIn('Name', self.told('smooth'))
        self.assertNotIn('off screen', self.told('smooth'))

    def test_the_field_of_no_width_is_the_one_said(self):
        self.assertIn('Search for', self.told('no-width'))
        self.assertNotIn('Name', self.told('no-width'))


if __name__ == '__main__':
    unittest.main()
