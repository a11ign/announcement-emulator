# Foresay follows Chromium's rules: a field with `contenteditable`, and which boxes hold fixed ones (A11-1232, step 2 of 3)

The made pages are in `middleware/sample-suite/pages/a11-1232/`, and A11-1200's `held.html` is read as it is. The browser tests need node, `pnpm --dir middleware install` and a Chromium, and skip without them; those that boot NVDA also need the emulator's virtualenv and NVDA's source.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1232_*.py'
```
