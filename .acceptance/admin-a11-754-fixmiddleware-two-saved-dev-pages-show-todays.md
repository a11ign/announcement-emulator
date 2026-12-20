# A11-754: the saved pages' clock starts at the fleet's day and keeps running

Each snapshot may carry a `clock` in its `index.json`. The server puts a script ahead of the shim in its HTML so that `Date` starts at that instant and ticks at real speed; `set-clock` writes it into existing snapshots.

Acceptance:
```bash
python3 -W error::ResourceWarning -m unittest middleware/agreement/test_frozen_pages.py
# live check (agents host, needs the dev-loop Playwright project and the two snapshots): the pages read the same text on two days
#   copy page-025 and page-083 to a scratch folder, `set-clock` them, serve with `frozen_pages.py serve --bind 127.0.0.1 --base-port 0`,
#   open each with page.clock.install at 2026-12-16T12:00:00Z and at 2026-12-20T12:00:00Z, compare document.body.innerText: equal on both.
#   The same two pages without a clock differ (house.gov: today's date line; census.gov: the calendar's days).
```
