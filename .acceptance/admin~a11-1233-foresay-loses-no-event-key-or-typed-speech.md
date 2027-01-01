# A held page's second load ends, and the host tests the pinned NVDA (A11-1233, step 1 of 4)

With the page's clock held, a second load of a page no longer waits behind a file held until the next step, nor behind a file the page it left had asked for. The emulator's default downloads folder is named by the pinned NVDA's revision.

The reading of 18540 on the compute server and the NVDA suites on the agents host need saved pages and NVDA's source, and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s emu -t emu -p 'test_a11_1233_layout.py'
cd middleware/sample-suite && ../node_modules/.bin/playwright test -c playwright.plain.config.ts --project=field --no-deps tests/field/a11-1233 tests/field/a11-228-page-files tests/field/a11-1225
```
