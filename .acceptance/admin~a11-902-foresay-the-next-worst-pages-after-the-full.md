# A11-902, step 1 of 4: the walk types where the fleet types, and waits for a page that moves on

The corpus walk's field is the first visible text field outside `[inert]` and `[aria-hidden="true"]`. A read-only field must keep its value, and a formatted value (`123,456`) is accepted. A walk in which no Tab moved the focus goes on to Escape and typing. `openPage` waits, for at most 10 s, until the main frame has come to rest. The pages' counts before and after are in `middleware/results/dev-loop/a11-902/step-1.md`.

The first command needs Playwright's Chromium; none needs the NVDA source or the fleet.

Acceptance:

```bash
pnpm -C middleware run test:sample-suite
pnpm -C middleware exec rstest run corpus-open
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*_walk.py'
```
