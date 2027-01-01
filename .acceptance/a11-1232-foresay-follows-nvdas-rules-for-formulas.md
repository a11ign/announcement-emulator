# Foresay follows NVDA's and Chromium's rules: linked, a grown set, a failed video by relation (A11-1232, step 1 of 3)

The made pages are in `middleware/sample-suite/pages/a11-1232/`, and one DevTools read of each in `middleware/runtime/fixtures/a11-1232/`. The two tests that boot NVDA need the emulator's virtualenv and NVDA's source, and skip without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1232_*.py'
```
