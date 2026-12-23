"""A11-902: a frame's first document is empty (about:blank), and a page that reads `contentDocument` at once has the page script run there. The `srcdoc` document takes the window over and the browser runs no script in it, so the
script's observers stayed on the document that had gone, and where the window's listeners were lost too, nothing of the frame was heard (18116's games, on 160 in pass `owner-2`).

In a real browser; skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, pathlib, shutil, subprocess, unittest

import cdp

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# `lost`: the window's listeners are taken off again before the new document comes, which is how the test has the loss that the browser makes only now and then. KEEP notes each one, and runs before the page script.
DRIVE = r"""
const KEEP = `window.__added = []; const add = window.addEventListener; window.addEventListener = (...listener) => { window.__added.push(listener); add.apply(window, listener); };`;
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], LOST = process.argv[2] === 'lost';
const FRAME = '<a href="#a" id="one">one</a><a href="#b" id="two">two</a><p role="status"></p>';
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: KEEP});
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.goto('data:text/html,<title>t</title><body></body>');
  await page.evaluate(async ([html, lost]) => {
    const frame = document.createElement('iframe'); frame.srcdoc = html;      // before it is in the page, as a parsed frame has it
    const loaded = new Promise(done => { frame.onload = done; });
    document.body.appendChild(frame);
    const first = frame.contentDocument;      // makes the script run in the first document
    if (lost) for (const listener of frame.contentWindow.__added.splice(0)) frame.contentWindow.removeEventListener(...listener);
    await loaded;
    if (frame.contentDocument === first) throw new Error('the frame kept its first document');
  }, [FRAME, LOST]);
  await page.waitForTimeout(100);
  const at = told.length, frame = page.frames()[1];
  await frame.focus('#one'); await page.keyboard.press('Tab');
  await frame.evaluate(() => { document.querySelector('p').textContent = 'saved'; });
  await page.waitForTimeout(200);
  await browser.close();
  console.log(JSON.stringify(told.slice(at).filter(n => ['keydown', 'focusin', 'live'].includes(n.e)).map(n => n.e === 'keydown' ? 'key:' + n.key : n.e === 'live' ? 'live:' + n.text : 'focus:' + n.id)));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class AFrameWhoseDocumentWasReplaced(unittest.TestCase):
    def heard(self, first_document):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, cdp.LISTENER, first_document], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        return got

    def test_the_new_document_is_watched_and_each_of_its_events_is_told_once(self):
        self.assertEqual(self.heard('kept'), ['focus:one', 'key:Tab', 'focus:two', 'live:saved'])

    def test_a_focus_is_told_where_the_listeners_were_lost_with_the_first_document(self):
        self.assertEqual(self.heard('lost'), ['focus:one', 'key:Tab', 'focus:two', 'live:saved'])


if __name__ == '__main__': unittest.main()
