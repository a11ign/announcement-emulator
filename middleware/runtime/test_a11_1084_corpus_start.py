"""A11-1084, A11-1093: where the corpus walk starts (sample-suite/tests/corpus/start.ts), the page is scrolled as NVDA's `Control+Home` leaves it: what the document starts with is in view, and the page never hears the key.
Before it goes the box's `Escape`, which the page hears where NVDA sends it on.

In a real Chromium. Skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, os, pathlib, shutil, subprocess, unittest

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent
START = MIDDLEWARE / 'sample-suite' / 'tests' / 'corpus' / 'start.ts'
PAGES_OF_ESCAPE = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1093' / 'escape'
FIELD = START.with_name('field.ts')

DRIVE = r"""
const {chromium} = require('@playwright/test');
const PAGES = {
  'starts at the top of the document': '<a href="#x">Skip to content</a><div style="height:4000px"></div><a href="#y">Low</a>',
  'starts with what stays in view': '<div style="position:fixed;top:0"><a href="#x">Menu</a></div><div style="height:4000px"></div>',
};
const TOLD = '<script>window.heard=[];for(const t of ["keydown","keyup"])document.addEventListener(t,(e)=>window.heard.push(t+" "+e.key));</script>';
const ESCAPES = {
  'a field focused on load': '<input id="f"><script>f.focus()</script>',
  'an editor in a shadow root': '<div id="host"></div><script>const r=host.attachShadow({mode:"open"});r.innerHTML="<textarea></textarea>";r.firstChild.focus();</script>',
  'nothing focused': '<a href="#x">Menu</a>',
  'a button focused': '<button id="b">Go</button><script>b.focus()</script>',
  'a modal dialog open': '<dialog id="d"><button autofocus>Close</button></dialog><script>d.showModal()</script>',
  'a modal dialog open on a field': '<dialog id="d"><input autofocus></dialog><script>d.showModal()</script>',
};
(async () => {
  const {holdKeysFromThePage, startAtDocumentStart} = await import(require('node:url').pathToFileURL(process.argv[1]).href);
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { return console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); }
  const got = {};
  const opened = async () => { const page = await browser.newPage(); await holdKeysFromThePage(page); return page; };
  const load = (page, html) => page.goto('data:text/html,' + encodeURIComponent(html));      // `setContent` would take the held keys off the window
  for (const [name, html] of Object.entries(PAGES)) {
    const page = await opened();
    await load(page, html);
    await page.evaluate(() => { scrollTo(0, 2000); window.heard = []; document.addEventListener('keydown', (e) => window.heard.push(e.key)); });
    await startAtDocumentStart(page);
    got[name] = await page.evaluate(() => ({scrollY, heard: window.heard.filter((key) => key === 'Home')}));
    await page.keyboard.press('Tab');
    got[name].firstStop = await page.evaluate(() => document.activeElement.textContent);
  }
  for (const [name, html] of Object.entries(ESCAPES)) {
    const page = await browser.newPage();
    await page.addInitScript(() => { window.pressed = []; addEventListener('keydown', (e) => window.pressed.push(e.key), true); });      // where the runtime listens: ahead of what the walk adds
    await holdKeysFromThePage(page);
    await load(page, TOLD + html);
    await startAtDocumentStart(page);
    got[name] = await page.evaluate(() => window.heard.filter((key) => key.endsWith('Escape')));
    got[name + ': pressed'] = await page.evaluate(() => window.pressed.includes('Escape'));
  }
  for (const name of ['loaded', 'closes', 'ignores']) {
    const page = await opened();
    await page.goto(require('node:url').pathToFileURL(process.argv[2] + '/' + name + '.html').href);
    await startAtDocumentStart(page);
    got[name] = await page.evaluate(() => ({noticeClosed: !!document.getElementById('notice')?.hidden, focus: document.activeElement.tagName}));
  }
  const {reachField} = await import(require('node:url').pathToFileURL(process.argv[3]).href);
  const page = await browser.newPage();
  await page.setContent('<input id="f"><script>f.focus(); window.arrivals = 0; f.addEventListener("focus", () => window.arrivals++);</script>');
  await reachField(page.locator('#f'));
  got['arrivals at a field that held the focus'] = await page.evaluate(() => window.arrivals);
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(), 'needs node and playwright: pnpm --dir middleware install')
class TheCorpusWalkStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ran = subprocess.run([NODE, '-e', DRIVE, str(START), str(PAGES_OF_ESCAPE), str(FIELD)], capture_output=True, text=True, timeout=300, cwd=MIDDLEWARE, env=os.environ)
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

    def test_the_page_hears_escape_where_nvda_would_send_it_on(self):
        for name in ('nothing focused', 'a button focused'): self.assertEqual(self.got[name], ['keydown Escape', 'keyup Escape'], name)

    def test_the_page_hears_no_escape_that_nvda_keeps_in_focus_mode(self):
        for name in ('a field focused on load', 'an editor in a shadow root', 'a modal dialog open on a field'): self.assertEqual(self.got[name], [], name)

    def test_no_escape_is_pressed_at_a_modal_dialog_the_box_would_hold_it_for(self):
        self.assertFalse(self.got['a modal dialog open: pressed'])

    def test_an_escape_nvda_keeps_is_still_pressed_so_that_the_runtime_hears_it(self):
        for name in ('a field focused on load', 'an editor in a shadow root', 'a modal dialog open on a field'): self.assertTrue(self.got[name + ': pressed'], name)

    def test_a_notice_that_closes_on_escape_is_closed_before_the_walk_and_one_that_ignores_it_stays(self):
        """The pages of `sample-suite/pages/a11-1093/escape/`; the fleet NVDA 2026.3.2's words for them are in `fixtures/a11-1093/escape/nvda.json` (jobs fj-20261228T203805Z-0a778b and fj-20261228T204319Z-14d70e)."""
        self.assertTrue(self.got['closes']['noticeClosed'])
        self.assertFalse(self.got['ignores']['noticeClosed'])
        self.assertEqual(self.got['loaded']['focus'], 'BODY')

    def test_a_field_that_holds_the_focus_is_arrived_at_anew_before_it_is_typed_into(self):
        self.assertEqual(self.got['arrivals at a field that held the focus'], 1)


if __name__ == '__main__': unittest.main()
