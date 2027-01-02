# A link that a click opens in a new tab is visited where it stays open (A11-1232, step 3 of 3)

The made pages are in `middleware/sample-suite/pages/a11-1232/`, and the two the new-tab test drives in `middleware/runtime/fixtures/a11-1232/`. The tests over a browser need node, `pnpm --dir middleware install`, a Chromium, the emulator's virtualenv and NVDA's source, and skip without them; those of the account and of the reading need none.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1232_*.py'
```
