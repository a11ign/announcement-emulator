"""A11-1164: a link that the page or the test has followed is said as `visited`, in real Chromium.

One generated page of fixtures/a11-1164 for each row of the ticket's table. A test drives a normal Playwright context, and for each document it measures, the words of the links list, of a Tab stop and of NVDA+Tab are read
from the runtime. Each recording is replayed and compared with what was said live. Skips where node, playwright, a Chromium or NVDA's source is missing."""
import json, pathlib, tempfile, unittest

from test_replay import HAVE, PYTHON, replay_file
from test_a11_1110_typed import NODE, driven

RUNTIME = pathlib.Path(__file__).resolve().parent
PAGES = RUNTIME / 'fixtures' / 'a11-1164'

# `measure` reads the document that is open. A step with a page loads it.
MEASURE = ['measure']
CASES = {
    'opened': [['goto', 'opened'], MEASURE, ['goto', 'opened'], MEASURE, ['reload'], MEASURE],
    'replace-own': [['goto', 'replace-own'], MEASURE, ['reload'], MEASURE],
    'push-own': [['goto', 'push-own'], MEASURE, ['reload'], MEASURE],
    'replace-none': [['goto', 'replace-none'], MEASURE, ['reload'], MEASURE],
    'fragment': [['goto', 'fragment'], MEASURE, ['goto', 'fragment'], MEASURE, ['reload'], MEASURE],
    'clicked': [['goto', 'clicked'], MEASURE, ['click', 'a'], ['goto', 'clicked'], MEASURE],
    'gotos': [['goto', 'replace-own'], ['goto', 'replace-own'], MEASURE],
    'key': [['goto', 'key'], ['press', 'r'], MEASURE, ['goto', 'key'], MEASURE],
    'new-tab': [['goto', 'new-tab'], ['click', 'a'], ['goto', 'new-tab'], MEASURE],
    'blank-window': [['goto', 'blank-window'], ['open', ''], ['goto', 'blank-window'], MEASURE],
    'scripted-window': [['goto', 'blank-window'], ['open', 'arrived'], ['goto', 'blank-window'], MEASURE],
    'frame-to-top': [['goto', 'framed'], ['embed'], ['goto', 'framed'], MEASURE],
    'second-context': [['goto', 'clicked'], ['click', 'a'], ['context'], ['goto', 'clicked'], MEASURE],
}
# Playwright's headless shell keeps a frame of another site in the page's process; this runs it in a process of its own, where the browser names it as the asker (A11-1184)
ISOLATED = {'frame-to-top-isolated': CASES['frame-to-top']}
# for each measured document, whether it says `visited`
EXPECTED = {
    'opened': [False, False, False],
    'replace-own': [False, True], 'push-own': [False, True], 'replace-none': [False, True],      # the page's own history call
    'fragment': [False, False, False],      # the address set has a fragment and the link's has not
    'clicked': [False, True],
    'gotos': [False],      # a history call with no gesture, and no entry loaded again: an address the test opened
    'key': [True, True],      # A11-1223: the open document says it too. Seen on the saved 18710 with a kept profile (a Tab, then a scroll); Chromium restyles its link when the entry is made (`page.cc:803/820`)
    'new-tab': [True],
    'frame-to-top': [True],      # a link of another site's frame that loads the top page is entered for the frame
    'blank-window': [False],      # the page opens a window with no address, and the test takes it to the link's
    'scripted-window': [True],      # the page's script takes it there
    'second-context': [False],
}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, pages, out, cases, ...flags] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`, ...flags]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const [name, steps] of Object.entries(JSON.parse(cases))) {
    const contexts = [];
    let page;
    const open = async () => {
      const context = await browser.newContext();
      await context.route(/^https:\/\/(pages|other|third)\.test\//, (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${pages}/${new URL(route.request().url()).pathname.slice(1)}.html`, 'utf8')}));
      contexts.push(context);
      page = await context.newPage();
    };
    // a first step `already` opens and loads its page before the runtime is started (A11-1269)
    const already = steps[0][0] === 'already';
    if (already) { await open(); await page.goto(`https://pages.test/${steps[0][1]}`); await page.waitForTimeout(1500); }
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--report-focus', '--tell-pages'], {stdio: ['pipe', 'pipe', 'inherit'], env: {...process.env, AE_RECORD: `${out}/${name}.jsonl.gz`}});
    const records = [];
    let heard = () => {}, listenedOn;
    // settles once the listener is in a page: a key pressed before that is not heard
    const listening = new Promise((resolve) => { listenedOn = resolve; });
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); if (message.type === 'page') listenedOn(); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    const drain = async () => { const drained = until((m) => m.type === 'drained'); runtime.stdin.write('{"cmd": "drain", "id": 1}\n'); await drained; };
    const ended = new Promise((resolve) => runtime.on('exit', resolve));
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    if (!already) await open();
    await attached;
    got[name] = {documents: [], focus: []};
    const todo = already ? steps.slice(1) : steps;
    for (const [at, [what, value]] of todo.entries()) {
      if (what === 'press' || what === 'measure') await listening;
      if (what === 'context') await open();
      else if (what === 'press') await page.keyboard.press(value);
      else if (what === 'embed') {      // the link of the frame of another site, which loads in the top page
        await page.frameLocator('iframe').locator('a').click();
        await page.waitForURL('https://third.test/**');
        await page.waitForTimeout(1500);
      }
      else if (what === 'open') {      // the page's script opens a blank window: it navigates it to `value`, or the test does where there is none
        const opened = page.context().waitForEvent('page');
        await page.evaluate((to) => { const blank = window.open(''); if (to) setTimeout(() => { blank.location.href = to; }, 500); }, value);
        const popup = await opened;
        if (value) await popup.waitForURL('**/' + value);
        else await popup.goto('https://pages.test/arrived');
        await page.waitForTimeout(1000);
      }
      else if (what === 'measure') {
        const before = records.length;
        await page.keyboard.press('Tab');
        await page.waitForTimeout(1000);
        await drain();
        const focus = records.slice(before).filter((r) => r.kind === 'speech' && r.cause === 'focus');
        got[name].documents.push({sweeps: records.filter((r) => r.kind === 'sweep' && r.url === page.url()).slice(-1), focus: focus.map((r) => r.text), repeat: focus.map((r) => r.repeatFocus),
                        errors: records.filter((r) => r.kind === 'error').map((r) => r.message)});
      } else {
        const popup = what === 'click' && await page.getAttribute(value, 'target') ? page.context().waitForEvent('page') : null;
        if (what === 'goto') await page.goto(`https://pages.test/${value}`);
        else if (what === 'reload') await page.reload();
        else { const followed = popup ? null : page.waitForEvent('load'); await page.click(value); await followed; }
        if (popup) await (await popup).waitForLoadState();
        // The load has gone quiet, unless a key comes next: the links list of a document is taken when its load goes quiet, by the same 1.5 s (`STATE_QUIET`), so a key that is to be in it is pressed before that (A11-1269)
        if (todo[at + 1]?.[0] !== 'press') await page.waitForTimeout(1500);
      }
    }
    await drain();
    got[name].focus = records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => r.text);
    runtime.stdin.end('{"cmd": "quit"}\n');
    await ended;
    for (const context of contexts) await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


def listed(sweeps):
    """What the links list of the address's last sweep says: a document that lists as the one before it did is not swept again."""
    return [item for sweep in sweeps for item in sweep['lists'].get('links', [])]


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class FollowedLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.folder.cleanup)
        launched = lambda cases, *flags: driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES), cls.folder.name, json.dumps(cases), *flags)
        cls.got = {**launched(CASES), **launched(ISOLATED, '--site-per-process')}

    def test_the_words_at_the_tab_stop_at_nvda_tab_and_in_the_links_list(self):
        for name, expected in {**EXPECTED, 'frame-to-top-isolated': EXPECTED['frame-to-top']}.items():
            with self.subTest(name):
                measured = self.got[name]['documents']
                self.assertEqual(len(measured), len(expected))
                for number, (document, visited) in enumerate(zip(measured, expected)):
                    where = f'{name}, document {number}: {document["focus"]} {document["repeat"]} {listed(document["sweeps"])}'
                    self.assertEqual(document['errors'], [], where)
                    # a frame of another site is read only while it holds the focus, so its links are in no list, visited or not
                    lists = [] if name.startswith('frame-to-top') else [listed(document['sweeps'])]
                    for said in (document['focus'], document['repeat'], *lists):
                        self.assertTrue(said, where)
                        self.assertEqual('visited' in json.dumps(said), visited, where)

    def test_a_replay_of_each_recording_says_what_was_said_live(self):
        for name in {**CASES, **ISOLATED}:
            with self.subTest(name):
                records = replay_file(pathlib.Path(self.folder.name) / f'{name}.jsonl.gz')['records']
                replayed = [r['text'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']
                self.assertEqual(replayed, self.got[name]['focus'])


if __name__ == '__main__': unittest.main()
