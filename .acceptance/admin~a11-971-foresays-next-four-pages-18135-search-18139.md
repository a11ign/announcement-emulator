# A11-971, step 1 of 3: the corpus walk is laid out as the box's page was

`owner-9` cut 18135's labels earlier than NVDA did. The Linux corpus browser now shows its scrollbars and draws Helvetica, Arial and the generics with Liberation's widths. Loading a page again where the box did was built, read,
and taken back: it lost more units than it gained. Readings and causes are in `middleware/results/dev-loop/a11-971/step-1.md`.

The block runs on a plain runner with the packages installed. The browser half (the 15 px and the font widths, `tests/fixtures/a11-971-box-browser.spec.ts`) needs a Chromium: CI's `sample-suite` job runs it.

Acceptance:
```bash
pnpm --dir middleware exec rstest run src/box-fonts.test.ts
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*_walk.py'
```
