"""A document opened anew (`document.open`, which is what Playwright's `page.setContent` does) erases the listeners of its window: the page script puts them back, and tells the document is another (A11-715).

The unit tests run page_script.LISTENER under node on the stand-ins of test_cdp.py, with an "erase" that stands for `document.open`. The Chromium tests run it in a real browser, and skip where node,
playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, pathlib, shutil, subprocess, unittest

import page_script
from test_cdp import A_PAGE

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The stand-ins of A_PAGE, with a MutationObserver that keeps its callback, `dispatchEvent`, and `erase()`: what `document.open` does to the window's listeners (and calls the document's observers).
STAND_INS = 'globalThis.top = globalThis;\n' + A_PAGE.replace("globalThis.MutationObserver = class { observe() {} takeRecords() { return []; } };", r"""
const watchers = [];
globalThis.MutationObserver = class { constructor(callback) { this.callback = callback; } observe(root, options) { if (root === document && options.childList && !options.subtree) watchers.push(this.callback); } takeRecords() { return []; } };
globalThis.Event = class { constructor(type) { this.type = type; } };
globalThis.dispatchEvent = event => { for (const handler of handlers[event.type] || []) handler(event); };
const erase = () => { for (const type of Object.keys(handlers)) delete handlers[type]; };      // `document.open`
const rootChanged = () => { for (const callback of watchers) callback([]); };
const hear = (type, event) => { for (const handler of handlers[type] || []) handler(event); };
const key = name => hear('keydown', {isTrusted: true, key: name});
const heardOf = () => told.filter(note => note.e !== 'tick');
const docs = () => told.map(note => note.doc).filter(Boolean);
""")


def run(script):
    out = subprocess.run([NODE, '-e', STAND_INS + script, page_script.LISTENER], capture_output=True, text=True, timeout=60)
    if out.returncode: raise AssertionError(out.stderr)
    return json.loads(out.stdout)


@unittest.skipUnless(NODE, 'node is not installed')
class ListenerRearms(unittest.TestCase):
    def test_a_key_after_the_document_was_opened_anew_is_told_once_with_a_new_doc(self):
        got = run("""
key('a'); const before = told[told.length - 1].doc;
erase(); key('lost'); const lost = heardOf().length;
rootChanged(); key('b');
setTimeout(() => console.log(JSON.stringify({lost, keys: heardOf().filter(n => n.e === 'keydown').map(n => n.key), after: told[told.length - 1].doc, before, tick: told.filter(n => n.why === 'opened').length})), 60);""")
        self.assertEqual(got['keys'], ['a', 'b'])      # `lost` is not here: nothing heard it before the observer ran, `b` once
        self.assertNotEqual(got['after'], got['before'])
        self.assertEqual(got['tick'], 1)

    def test_a_focus_after_the_document_was_opened_anew_is_told_once(self):
        got = run("""
const link = element('a', {id: 'x'}, [text('X')]);
erase(); rootChanged();
hear('focusin', {isTrusted: true, target: link, composedPath: () => [link]});
console.log(JSON.stringify({focus: told.filter(n => n.e === 'focusin').length}));""")
        self.assertEqual(got['focus'], 1)

    def test_a_root_swap_that_erased_nothing_keeps_the_listeners_once_and_the_doc(self):
        got = run("""
key('a'); const before = told[told.length - 1].doc;
rootChanged(); rootChanged(); key('b');
console.log(JSON.stringify({keys: heardOf().filter(n => n.e === 'keydown').length, doc: new Set(docs()).size, opened: told.filter(n => n.why === 'opened').length, listeners: handlers.keydown.length}));""")
        self.assertEqual(got, {'keys': 2, 'doc': 1, 'opened': 0, 'listeners': 1})

    def test_a_second_erasure_arms_again_with_another_doc(self):
        got = run("""
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
erase(); rootChanged(); key('a'); const first = told[told.length - 1].doc; await wait(60);
erase(); rootChanged(); key('b'); const second = told[told.length - 1].doc; await wait(60);
console.log(JSON.stringify({keys: heardOf().filter(n => n.e === 'keydown').map(n => n.key), distinct: first !== second, opened: told.filter(n => n.why === 'opened').length}));
})();""")
        self.assertEqual(got, {'keys': ['a', 'b'], 'distinct': True, 'opened': 2})

    def test_the_probe_names_the_new_document(self):
        got = run("""
document.querySelectorAll = () => []; globalThis.scrollX = 0; globalThis.scrollY = 0;
erase(); rootChanged(); key('a');
console.log(JSON.stringify({sent: told[told.length - 1].doc, probe: JSON.parse(window.__aeProbe(true, null)).doc}));""")
        self.assertEqual(got['sent'], got['probe'])


DRIVE = r"""
const {chromium} = require('@playwright/test');
const LISTENER = process.argv[1], HTML = '<form><input id="a"><input id="b"><input id="c"></form>';
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const context = await browser.newContext(), page = await context.newPage(), session = await context.newCDPSession(page), told = [];
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'});
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.goto('data:text/html,<title>t</title>'); await session.send('Runtime.evaluate', {expression: LISTENER});
  const mark = () => { const at = told.length; return () => told.slice(at).filter(n => n.e === 'keydown' || n.e === 'focusin'); };
  const pressed = async () => { const heard = mark(); await page.focus('#a'); await page.keyboard.press('Tab'); await page.keyboard.type('y'); await page.keyboard.press('Tab'); await page.waitForTimeout(100); return heard().map(n => n.e === 'keydown' ? 'key:' + n.key : 'focus:' + n.id); };
  const lastDoc = () => told.filter(n => n.doc).pop().doc;
  const out = {};
  const start = lastDoc();
  await page.setContent(HTML); out.first = await pressed(); const afterFirst = lastDoc();
  await page.setContent(HTML); await page.setContent(HTML); out.twice = await pressed(); const afterTwice = lastDoc();
  out.opened = told.filter(n => n.why === 'opened').length;
  out.newDocs = new Set([start, afterFirst, afterTwice]).size;
  await page.evaluate(() => { const root = document.documentElement; root.remove(); document.appendChild(root); });
  out.swap = await pressed(); out.swapSameDoc = lastDoc() === afterTwice;
  await browser.close(); console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class ListenerInChromium(unittest.TestCase):
    def test_what_follows_page_set_content_is_heard_once_each(self):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        out = subprocess.run([NODE, '-e', DRIVE, page_script.LISTENER], capture_output=True, text=True, timeout=120, cwd=MIDDLEWARE)
        if out.returncode: self.fail(out.stderr)
        got = json.loads(out.stdout)
        if 'skip' in got: self.skipTest(got['skip'])
        said = ['focus:a', 'key:Tab', 'focus:b', 'key:y', 'key:Tab', 'focus:c']      # each once
        self.assertEqual(got['first'], said)
        self.assertEqual(got['twice'], said)
        self.assertGreaterEqual(got['opened'], 1)      # ticks that come together are one (`tick`): the three distinct `doc`s below count the documents
        self.assertEqual(got['newDocs'], 3)
        self.assertEqual(got['swap'], said)
        self.assertTrue(got['swapSameDoc'])


if __name__ == '__main__': unittest.main()
