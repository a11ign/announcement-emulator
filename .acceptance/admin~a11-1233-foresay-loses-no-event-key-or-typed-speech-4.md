# The report says what is missing (A11-1233, step 4 of 4)

A test that pressed a key or opened a page before Foresay was listening says so, and so does one that typed and had no character heard. A focus the walk passed over is named by its move's number.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1233_which_move.py'
pnpm --dir foresay-playwright exec rstest run src/format.test.ts src/reached.test.ts src/silence.test.ts src/reporter.test.ts
pnpm --dir middleware exec rstest run src/public-surface.test.ts
```
