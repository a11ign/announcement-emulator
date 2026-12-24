# A11-945, step 1: a runtime reads its own worker's browser and no other

Each worker's browser chooses its own DevTools port and carries a mark. The runtime finds it in the profile folder Playwright made and reads it only once it has said the mark back. A test whose browser was never reached says so.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_own_browser.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_945_two_runs.py' -v
pnpm --dir middleware exec rslib build
pnpm --dir middleware exec rstest run src/reached.test.ts src/reporter.test.ts src/launch.test.ts src/config.test.ts src/runtime.test.ts
```
