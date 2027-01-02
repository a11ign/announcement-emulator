# Two recordings can be compared, and one read as a page (A11-1210, step 3 of 3)

`foresay diff` compares two recordings and `foresay report` writes one as a static HTML page. The tests under `src/` need no browser. `test_a11_1210_report.py` opens a hostile recording's report in a Chromium; its other half records the test site with the runtime, and skips without a bundle's full layout.

Acceptance:

```bash
pnpm --dir middleware exec rstest run src/comparison src/html-report src/recording src/public-surface.test.ts src/user-docs.test.ts
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1210_report.py'
```
