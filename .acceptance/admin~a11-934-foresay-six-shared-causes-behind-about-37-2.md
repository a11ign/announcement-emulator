# A placeholder of spaces, a refused frame's title and a box's resize (A11-934, step 2 of 2)

Foresay keeps the empty string NVDA speaks for a placeholder of white space, and titles a refused frame's document with the host it was refused from. The corpus walk tells a page one `resize`, as a box's window is resized after the load.

The command runs the nine predictor cases (no NVDA and no browser) and the fixture spec of what the walk does to a page (needs Playwright's Chromium). The before and after counts, and what each group's cause is, are in `middleware/results/dev-loop/a11-934/closing.md`; they need the saved pages on the agents host, so they are not run here.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p test_a11_934_words.py \
  && cd middleware/sample-suite \
  && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=fixtures as-captured --reporter=line --output="$(mktemp -d)"
```
