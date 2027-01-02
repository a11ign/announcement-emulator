"""A11-1153: a reading that lost part of its page says so by Foresay's own signals, and one of a page where Tab truly moves nothing does not (agreement/own_page.py `lost_part`).

The generated pages of sample-suite/pages/a11-1153, read through the corpus walk (sample-suite/tests/corpus: `openPage`, `tabThrough`, the field's walk) with the runtime and real NVDA on, the report made by
foresay-playwright/src/format.ts. A page that "goes away" is answered 404 with an empty body at the address it goes to, as the saved page's server answered 18173. `AE_WRITE_FIXTURES=1` writes what was read into
agreement/fixtures/a11-1153, which agreement/test_own_page.py checks the rule against with no browser. No live page lost exactly one Tab (a Tab pressed at an address that lasts only as long as the key is answered from
the tree in hand), so that loss is made through the predictor with a page's events. The live tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing."""
import json, os, pathlib, shutil, subprocess, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME)); sys.path.append(str(RUNTIME.parent / 'agreement'))
import own_page
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven
from test_lost_events import Predicting, key, page_tree

NODE = shutil.which('node')
# CI's plain Python job runs the runner's own Node, which may not read TypeScript (src/format.ts)
READS_TYPESCRIPT = bool(NODE) and subprocess.run([NODE, '-p', 'Boolean(process.features.typescript)'], capture_output=True, text=True).stdout.strip() == 'true'
FIXTURES = RUNTIME.parent / 'agreement' / 'fixtures' / 'a11-1153'
ADD_ON = RUNTIME.parent.parent / 'foresay-playwright' / 'src'
FROM_SOURCE = (RUNTIME.parent / 'test-setup' / 'core-from-source.mjs').as_uri()
# name: (the page, whether its script runs on the first load alone)
CASES = {
    'goes-away': ('goes-away', False), 'goes-away-once-first': ('goes-away-once', True), 'goes-away-once-second': ('goes-away-once', True), 'goes-away-in-the-walk': ('goes-away-in-the-walk', False),
    'nothing-to-tab': ('nothing-to-tab', False), 'address-as-typed': ('address-as-typed', False), 'address-in-the-walk': ('address-in-the-walk', False),
}
KEPT = ('predictedSpeech', 'sweeps', 'sweepsNotMade', 'lostEvents', 'left')      # of a report: what `own_page` looks at, and what the page said

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, middleware, cases] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });
const load = (file) => import(pathToFileURL(`${middleware}/${file}`).href);

(async () => {
  const {openPage} = await load('sample-suite/tests/corpus/open.ts');
  const {tabThrough} = await load('sample-suite/tests/corpus/walk.ts');
  const {walkField, reachField, typeInto} = await load('sample-suite/tests/corpus/field.ts');
  const {takeNotes} = await load('sample-suite/tests/corpus/left.ts');
  await load('test-setup/core-from-source.mjs');      // format.ts names Foresay by its package's name
  const {describe} = await load('../foresay-playwright/src/format.ts');
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {}, loads = {};
  for (const [name, [file, once]] of Object.entries(JSON.parse(cases))) {
    // a runtime and a page of its own for each case, so that none depends on the one before
    const runtime = spawn(python, ['-I', main, '--cdp', String(port)], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext({viewport: {width: 1008, height: 729}, reducedMotion: 'reduce'});
    const first = await context.newPage();
    await attached;
    await context.route('https://pages.test/**', (route) => {
      if (new URL(route.request().url()).search === '?gone') return route.fulfill({status: 404, body: ''});
      const html = readFileSync(`${middleware}/sample-suite/pages/a11-1153/${file}.html`, 'utf8');
      loads[file] = (loads[file] ?? 0) + 1;
      return route.fulfill({contentType: 'text/html', body: once && loads[file] > 1 ? html.replace(/<script>[\s\S]*<\/script>/, '') : html});
    });
    takeNotes();
    const {page} = await openPage(first, `https://pages.test/${file}.html`);
    await page.waitForTimeout(2500);      // as the corpus walk waits before its first Tab
    const walk = await tabThrough(page, {waitForReading: false, tabs: 9});
    await page.keyboard.press('Escape');
    const field = await walkField(page);
    const reach = await reachField(field, {waitForReading: false});
    if (reach.reached !== 'none') await typeInto(field, '123456');
    await page.waitForTimeout(1500);
    const left = takeNotes();
    const drained = until((m) => m.type === 'drained');
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    got[name] = {...describe({title: name, start: 0, end: Number.MAX_SAFE_INTEGER}, records, null).json, left, stops: walk.stops.filter(Boolean).length};
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


DESCRIBE = r"""
import {readFileSync} from 'node:fs';
const {describe} = await import(process.argv[1]);
console.log(JSON.stringify(describe({title: 'loses-one-tab', start: 0, end: Number.MAX_SAFE_INTEGER}, JSON.parse(readFileSync(0, 'utf8')), null).json));
"""


def keep(name, report):
    if not os.environ.get('AE_WRITE_FIXTURES'): return
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / f'{name}.json').write_text(json.dumps({kept: report[kept] for kept in KEPT}, indent=1) + '\n', encoding='utf-8')


@unittest.skipUnless(READS_TYPESCRIPT, 'needs a node that reads TypeScript')
class OneLostTab(Predicting):
    """Three Tabs on one page, the second pressed on a document that no tree was ever read of."""
    def test_one_tab_with_no_tree_is_a_loss(self):
        self.predictor.on_snapshot(page_tree(1))
        self.hear(key(2000, name='Tab', page=1), key(3000, url='http://x/brief', name='Tab', page=2), key(4000, name='Tab', page=1))
        self.predictor.finish()
        ran = subprocess.run([NODE, '--import', FROM_SOURCE, '--input-type=module', '-e', DESCRIBE, (ADD_ON / 'format.ts').as_uri()], input=json.dumps(self.records), capture_output=True, text=True, timeout=60, check=True)
        report = {**json.loads(ran.stdout), 'left': []}
        keep('loses-one-tab', report)
        self.assertEqual(own_page.lost_part(report), ['1 Tab press was not heard'])


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class LostReadings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), json.dumps(CASES))
        for name, report in cls.got.items(): keep(name, report)

    def lost(self, name): return own_page.lost_part(self.got[name])

    def tabs_lost(self, name): return own_page.lost_keys(self.got[name])[0]

    def test_a_page_that_goes_away_before_the_first_tab_is_lost(self):
        for name in ('goes-away', 'goes-away-once-first'):
            self.assertGreater(self.tabs_lost(name), 0, name)
            self.assertEqual([note['kind'] for note in self.got[name]['left']], ['another-document'], name)
            self.assertEqual(self.got[name]['stops'], 0, name)

    def test_its_second_reading_is_whole(self):
        self.assertEqual(self.lost('goes-away-once-second'), [])
        self.assertEqual(own_page.contradicts(self.got['goes-away-once-second']), [])
        self.assertGreater(self.got['goes-away-once-second']['stops'], 0)

    def test_a_page_that_goes_away_in_the_walk_is_lost_by_the_note_and_by_its_tabs(self):
        self.assertGreater(self.tabs_lost('goes-away-in-the-walk'), 0)
        self.assertEqual([note['kind'] for note in self.got['goes-away-in-the-walk']['left']], ['another-document'])

    def test_a_page_where_tab_moves_nothing_is_a_reading(self):
        self.assertEqual(self.got['nothing-to-tab']['stops'], 0)
        self.assertEqual(own_page.not_a_reading(self.got['nothing-to-tab']), [])

    def test_an_address_that_changes_as_text_is_typed_loses_no_tab(self):
        self.assertEqual(own_page.not_a_reading(self.got['address-as-typed']), [])

    def test_an_address_that_changes_within_the_document_in_the_walk_is_no_loss(self):
        self.assertEqual(self.got['address-in-the-walk']['left'], [])
        self.assertEqual(own_page.not_a_reading(self.got['address-in-the-walk']), [])


if __name__ == '__main__': unittest.main()
