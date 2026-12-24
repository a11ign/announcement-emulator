# A page that turns is read where it rests, and a dialog that holds the focus is the page (A11-935, step 2)

A slider that stops after a round was reported on another slide than the one it rests on (18153), and an age window with no `aria-modal` that holds the focus was left out of the sweeps (18515). The corpus walk now waits for a page with a repeating timer to rest, and the predictor sweeps the tree before the test's first key and sweeps a focused dialog from the dialog. The counts need the frozen pages on the agents host, so they are in `middleware/results/dev-loop/a11-935/closing.md` and are not run here.

The commands run the two predictor rules' tests and the wait's fixture spec (each fails on the base), and check that the large and structure walks are still the corpus one's. The spec needs the sample suite's Playwright and its Chromium.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p "test_a11_935_*.py"
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-935-turning
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p "test_*_walk.py"
```
