"""A11-1283: the pages of sample-suite/pages/a11-1283, read by the runtime in a real Chromium. A click listener that DOM ready or `load` starts is in NVDA's buffer, and one added long after the load is not.
Skips where node, playwright, a Chromium or NVDA's source is missing."""
import json, pathlib, unittest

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
    await page.waitForTimeout(8000);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await ended;
    await context.close();
    const sweeps = records.filter((r) => r.kind === 'sweep');
    clickable[name] = sweeps.length ? JSON.stringify(sweeps.at(-1).lists).includes('clickable') : null;      // null: the page was never listed
  }
  await browser.close();
  console.log(JSON.stringify(clickable));
})();
"""


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class TheMadePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clickable = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES))

    def test_a_listener_that_load_starts_is_said(self):
        self.assertIs(self.clickable['load'], True)

    def test_a_listener_added_at_dom_ready_is_said(self):
        self.assertIs(self.clickable['dom-ready'], True)

    def test_a_listener_added_long_after_the_load_is_not(self):
        self.assertIs(self.clickable['after-load'], False)


if __name__ == '__main__':
    unittest.main()
