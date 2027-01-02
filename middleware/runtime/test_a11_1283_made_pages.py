"""A11-1283: the pages of sample-suite/pages/a11-1283, read by the runtime in a real Chromium. A click listener that DOM ready or `load` starts is in NVDA's buffer, and one added long after the load is not.
Skips where node, playwright, a Chromium or NVDA's source is missing."""
import json, pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_script
from test_replay import HAVE, PYTHON
from test_a11_1110_typed import NODE, driven

RUNTIME = pathlib.Path(__file__).resolve().parent
PAGES = RUNTIME.parent / 'sample-suite' / 'pages' / 'a11-1283'

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, pages] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const clickable = {};
  for (const name of ['load', 'dom-ready', 'after-load']) {
    const runtime = spawn(python, ['-I', main, '--cdp', String(port)], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    const ended = new Promise((resolve) => runtime.on('exit', resolve));
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext();
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${pages}/${name}.html`, 'utf8')}));
    await page.goto(`https://pages.test/${name}`);
    await page.waitForTimeout(5000);      // the late listener is there by now
    const listed = records.length;
    await page.keyboard.press('Tab');
    await page.waitForTimeout(3000);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await ended;
    await context.close();
    const sweeps = records.filter((r) => r.kind === 'sweep');
    const stop = records.slice(listed).find((r) => r.kind === 'speech');
    clickable[name] = {listed: sweeps.length ? JSON.stringify(sweeps.at(-1).lists).includes('clickable') : null,      // null: never listed, or no Tab stop
      stop: stop ? JSON.stringify(stop).includes('clickable') : null};
  }
  await browser.close();
  console.log(JSON.stringify(clickable));
})();
"""


# What the listener script sends of a page whose `load` starts a change of the page a task later, as a widget that `load` draws does.
NOTES = r"""
const {chromium} = require('@playwright/test');
const [listener] = process.argv.slice(1);
const PAGE = '<p id="note">a</p><script>addEventListener("load", () => setTimeout(() => { document.getElementById("note").textContent = "b"; }, 0));</script>';
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', (event) => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: listener});
  await page.route('https://pages.test/', (route) => route.fulfill({contentType: 'text/html', body: PAGE}));
  await page.goto('https://pages.test/');
  await page.waitForTimeout(500);
  await browser.close();
  console.log(JSON.stringify({why: told.filter((note) => note.e === 'tick').map((note) => note.why)}));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class TheNoteOfTheLoad(unittest.TestCase):
    def test_is_not_written_over_by_what_the_page_changes_next(self):
        why = driven(NOTES, page_script.LISTENER)['why']
        self.assertTrue({'load', 'pageshow'} & set(why), why)


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class TheMadePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clickable = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES))

    def test_a_listener_that_load_starts_is_said(self):
        self.assertIs(self.clickable['load']['listed'], True)

    def test_a_listener_added_at_dom_ready_is_said(self):
        self.assertIs(self.clickable['dom-ready']['listed'], True)

    def test_a_listener_added_long_after_the_load_is_not(self):
        self.assertIs(self.clickable['after-load']['stop'], False)      # the Tab stop: the lists are taken at the load, before the listener is there


if __name__ == '__main__':
    unittest.main()
