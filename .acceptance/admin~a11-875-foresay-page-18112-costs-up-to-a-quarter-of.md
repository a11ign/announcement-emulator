# A11-875: a menu that opens on focus is walked, and a page that is drawn again is read whole

The corpus walk waits 300 ms after each Tab (a menu of page 18112 opens 200 ms after its link takes the focus), and waits for a page that emptied what it was sent with. The runtime does not take a load as quiet while a tree of it is being read. A unit that the builds predict differently, from one run of each, is named `one reading`.

Where a page's sent elements cannot be counted, nothing waits and the run says so.

The commands run the new tests: that report, the quiet guard and the cause's name (no NVDA needed), then the menu and the redraw in Chromium (about a minute).

Acceptance:

```bash
(cd middleware && node_modules/.bin/rstest run src/corpus-open.test.ts)
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_875_quiet_while_reading.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_builds.py'
(cd middleware/sample-suite && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=fixtures fixtures/settle.spec.ts fixtures/menu-on-focus.spec.ts)
```
