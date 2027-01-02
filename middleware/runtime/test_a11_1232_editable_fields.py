"""A11-1232: an `<input>` or a `<textarea>` that has `contenteditable` is still a field that holds its own text (`AXNodeObject::IsEditableRoot`, ax_node_object.cc:5217), so the page's note of it is its `value`
(page_script.py `controlNote`). It took them for editing hosts and noted the text inside them, which an input has none of (rules.md `field-value`).

The note as a real Chromium makes it over the generated page sample-suite/pages/a11-1232/editable-fields.html, and the words of the runtime with real NVDA. The tests skip where node, playwright
(`pnpm --dir middleware install`), a Chromium or, for the words, NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, shutil, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from page_script import LISTENER
from test_a11_1110_typed import HAVE, NODE, PYTHON, driven
from test_a11_1186_editing_hosts import DRIVE as WORDS

PAGE = RUNTIME.parent / 'sample-suite' / 'pages' / 'a11-1232' / 'editable-fields.html'
TEXT = 'Name the of the boat'
FIELDS = ('textarea', 'typed', 'input')

NOTE = r"""
const {chromium} = require('@playwright/test');
const {readFileSync} = require('node:fs');
const [file, cases] = process.argv.slice(1), listener = readFileSync(0, 'utf8');

(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const name of JSON.parse(cases)) {
    const context = await browser.newContext(), page = await context.newPage(), told = [];
    await page.exposeBinding('__ae', (_, message) => told.push(JSON.parse(message)));
    await page.addInitScript(listener);
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
    await page.goto('https://pages.test/?case=' + name);
    await page.keyboard.press('Tab');
    await page.waitForTimeout(300);
    got[name] = told.find((message) => message.e === 'focusin').control;
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class TheNoteOfAField(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.got = driven(NOTE, str(PAGE), json.dumps([*FIELDS, 'checkbox', 'editor']), stdin=LISTENER)

    def test_a_field_with_contenteditable_is_noted_by_its_value(self):
        for name in FIELDS:
            with self.subTest(name): self.assertEqual(self.got[name]['value'], TEXT)

    def test_a_checkbox_with_contenteditable_holds_no_text(self):
        self.assertNotIn('value', self.got['checkbox'])

    def test_an_editing_host_is_still_noted_by_its_text(self):
        self.assertEqual(self.got['editor']['value'], TEXT)


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.got = driven(WORDS, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), json.dumps(FIELDS))

    def test_each_is_said_with_its_text(self):
        for name, words in (('textarea', 'Notes, edit, focused, multi line, ' + TEXT), ('typed', 'Notes, edit, focused, multi line, ' + TEXT), ('input', 'Notes, edit, focused, selected ' + TEXT)):
            with self.subTest(name):
                self.assertEqual(self.got[name]['errors'], [])
                self.assertEqual(self.got[name]['focus'], [words])


if __name__ == '__main__': unittest.main()
