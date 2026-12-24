# A11-940, step 1: each page's peak memory is in the report, and a tab that grows fails alone

The corpus walk attaches what its browser and its whole copy held to each test, and closes a tab over 1500 MB, which fails that page alone. `page_memory.py` tables the peaks. The last two commands start a Chromium (Linux).

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_memory.py' -v
pnpm --dir middleware exec tsc --noEmit
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-940-memory.spec
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=field a11-940-memory-walk
```
