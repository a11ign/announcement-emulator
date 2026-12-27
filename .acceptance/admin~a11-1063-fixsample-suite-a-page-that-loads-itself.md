# A11-1063: a page that loads itself again is not read as if it had come to rest

`waitForTurning` starts the clock for "nothing has changed" again when a look meets another document (`performance.timeOrigin`), or none.

The second command is the ticket's existing test, 50 times in a row.

Acceptance:

```bash
env WORKERS=1 pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-935-turning
env WORKERS=1 pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-935-turning -g "loads itself again is" --repeat-each=50 --max-failures=1
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p "test_*_walk.py"
```
