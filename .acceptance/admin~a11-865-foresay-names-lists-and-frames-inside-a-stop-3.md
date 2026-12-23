# A11-865, step 3 of 4: a saved page's cookies live as long as the page meant

The page server moves the page's `Date` to the capture's time, but the browser expires cookies by the real clock. The clock script now moves the `expires` of a cookie the page writes by the same amount, back to the browser's clock. A deletion still deletes; a cookie with no date is written as the page wrote it.

The command needs `node`; no browser, NVDA source or fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_cookies.py'
```
