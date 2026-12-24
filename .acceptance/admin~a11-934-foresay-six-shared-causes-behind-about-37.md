# The corpus walk says what a box's Edge says, and two stand-in rules (A11-934, step 1 of 2)

The `corpus` project of the sample suite gives Edge's user agent and no `navigator.webdriver`. A refused frame's address and an image list marker's spaces are no longer read.

The command runs the four stand-in cases (no NVDA needed) and the child run that reads what a page of the `corpus` project is told (needs Playwright's Chromium). The before and after counts are in `middleware/results/dev-loop/a11-934/step1.md`; they need the saved pages on the agents host, so they are not run here.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p test_a11_934_standin.py \
  && cd middleware/sample-suite \
  && ../node_modules/.bin/playwright test --config identity.check.config.ts --reporter=line --output="$(mktemp -d)"
```
