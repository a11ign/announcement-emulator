# A11-655: a test's report names its lost events when the test moves the page's clock

An event whose page time is more than a second from its receipt is now dated by the receipt (`clock: 'runtime'`), so its `lost` and `speech` records are on the clock the test windows use.

The first command fails on `main`: the `lost` record keeps the page's 2020 time (or the hour-ahead time).

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_page_clock.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_event_time.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
pnpm --dir middleware install --frozen-lockfile
pnpm --dir middleware exec rstest run src/format.test.ts
```
