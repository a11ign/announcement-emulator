# A11-627: pass 23 and the final table of the development loop

Documentation only: `middleware/results/dev-loop/README.md` gets pass 23's row (a final reading of merged `main`, both Chromium builds: 93.4% and 93.2% on the frozen pages, development figures on seen pages), the kinds `unexplained, stops` is made of, why the loop's stop rule holds, and a table of what is left and why. No runtime, measure or test file changes.

no-release: only `middleware/results/dev-loop/README.md` and this file change; nothing of the published package.

Acceptance:
```bash
grep -q '^| 23 |' middleware/results/dev-loop/README.md
grep -q '^## Pass 23: the last reading, and where the loop ends' middleware/results/dev-loop/README.md
grep -q '^### What is left, and why' middleware/results/dev-loop/README.md
head -1 middleware/results/dev-loop/README.md | grep -q 'DEVELOPMENT figure on SEEN pages'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
```
