# A11-656: a runtime error is shown in the report of the test it happened in

The runtime dates each `error` record (and gives it the page where the body has one); the middleware places an error by its page, else by its time, and a test's text and JSON say what failed.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_error_records.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_event_time.py' -v
pnpm -C middleware install --frozen-lockfile
pnpm -C middleware exec rstest run src/format.test.ts
```
