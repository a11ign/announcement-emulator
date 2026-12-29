"""A11-1137: the history the live run wrote is the one a replay of its recording writes.

The runtime reads a real Chromium on each page of fixtures/a11-1137/pages, with `AE_RECORD` and `AE_HISTORY`, and its recording is replayed with the history on. `AE_A11_1137_KEEP=1` keeps what was made as the
fixtures that test_a11_1137_history.py reads without a browser. Skips where node, playwright, a Chromium or NVDA's source is missing."""
import gzip, json, os, pathlib, shutil, tempfile, unittest

from test_replay import HAVE, PYTHON, replay_file
from test_a11_1110_typed import NODE, driven
from predictor.history import read

RUNTIME = pathlib.Path(__file__).resolve().parent
FIXTURES = RUNTIME / 'fixtures' / 'a11-1137'

# what each page's test does, once the load is told
CASES = {
    'heading-link': [['press', 'Tab']],
    'live': [['press', 'Tab'], ['wait', 1000], ['press', 'Enter']],
    'cancelled': [['press', 'Tab'], ['wait', 600], ['press', 'Tab']],
    'state': [['run', "document.querySelector('#menu').setAttribute('aria-expanded', 'true')"], ['wait', 400], ['press', 'Tab']],
}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync, mkdirSync} = require('node:fs');
const net = require('node:net');
const [python, main, pages, out, cases] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  for (const [name, steps] of Object.entries(JSON.parse(cases))) {
    const env = {...process.env, AE_RECORD: `${out}/${name}.jsonl.gz`, AE_HISTORY: `${out}/${name}.history`};
    const runtime = spawn(python, ['-I', main, '--cdp', String(port)], {stdio: ['pipe', 'pipe', 'inherit'], env});
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { heard(JSON.parse(line)); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    const ended = new Promise((resolve) => runtime.on('exit', resolve));
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext();
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${pages}/${name}.html`, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    await page.goto(`https://pages.test/${name}`);
    await loaded;
    await page.waitForTimeout(1000);
    for (const [what, value] of steps) {
      if (what === 'press') await page.keyboard.press(value);
      else if (what === 'run') await page.evaluate(value);
      else await page.waitForTimeout(value);
    }
    await page.waitForTimeout(1000);
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await ended;
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify({}));
})();
"""


def replayed_history(recording, folder):
    before = os.environ.get('AE_HISTORY'); os.environ['AE_HISTORY'] = str(folder)
    try: replay_file(recording)
    finally:
        if before is None: del os.environ['AE_HISTORY']
        else: os.environ['AE_HISTORY'] = before
    return read(folder)


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class LiveAndReplayed(unittest.TestCase):
    def test_a_replay_writes_the_history_the_run_wrote(self):
        with tempfile.TemporaryDirectory() as out:
            driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(FIXTURES / 'pages'), out, json.dumps(CASES))
            for name in CASES:
                live = read(pathlib.Path(out) / f'{name}.history')
                self.assertEqual(sorted(live), ['runtime', 'sweeper'], name)
                self.assertEqual(replayed_history(pathlib.Path(out) / f'{name}.jsonl.gz', pathlib.Path(out) / f'{name}.replayed'), live, name)
                if os.environ.get('AE_A11_1137_KEEP'):
                    shutil.copy(pathlib.Path(out) / f'{name}.jsonl.gz', FIXTURES / f'{name}.jsonl.gz')
                    with gzip.GzipFile(FIXTURES / f'{name}.history.json.gz', 'wb', mtime=0) as f: f.write(json.dumps(live, sort_keys=True).encode())


if __name__ == '__main__': unittest.main()
