# The corpus walk moves a strip on, as NVDA's read-through leaves it (A11-935, step 1)

A carousel that stops when something scrolls it was still turning in Foresay's walk and stopped on the boxes (18170). The walk now moves on, by one view, each box that scrolls sideways and whose edge cuts something a reader reads. The package is unchanged: this is the walk the measurement runs. The counts need the frozen pages on the agents host, so they are in `middleware/results/dev-loop/a11-935/step-1.md` and are not run here.

The commands run the rule's own tests (they fail on the base, which has no rule), run the corpus walk on one local page (its first Tab stop fails where the walk does not read the strips first), and check that the large and structure walks are still the corpus one's. It needs the sample suite's Playwright and its Chromium.

Acceptance:

```bash
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-935-read-through
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=field a11-935-corpus-strips
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p "test_*_walk.py"
```
