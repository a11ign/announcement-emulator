# A page whose tab the kernel ends is over at once

In a copy the kernel holds to a memory limit, a page whose tab it ends now fails at once as not read, over the limit, and the copy reads its next page. Before, a tab ended while the walk waited for the page to settle was waited on until the test's own 270 s ran out.

The first two commands need the middleware's Chromium. The last also needs a user service manager (`copy_limit.sh`), and takes about four minutes.

Acceptance:

```bash
(cd middleware/sample-suite && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=fixtures a11-1057 a11-940-memory)
(cd middleware && pnpm exec rstest run corpus-open)
PASS_SCOPE_REQUIRED=1 python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1181_tab_ended.py'
```
