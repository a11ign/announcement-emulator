# A11-619: a page whose event time is not a number no longer silences the pages after it, and the runtime no longer exits 1

Round 3's runs had 7 to 15 of 32 pages with no predicted speech and `the runtime exited 1` in every Linux `run.json`. Cause (measured on round 3's held-out pages, 2026-12-15): cornell.edu replaces `Date.now` with `function () { return new Date(); }`, so the runtime's listener (which runs in the page, with the page's own `Date.now` and `JSON.stringify`) tells each event's `t` as `"2026-12-15T14:50:17.867Z"`. One such event among the numbers of the others made every sort of the predictor's events raise: every later tree of every page of that worker failed, `idle()` raised in `settle_events` and ended the process (exit 1), and the drain (`predictor.finish()`) was unguarded as well, so no sweep still pending was recorded and no `sweep-skipped` was told. It dates from A11-208 (not A11-613 or A11-610).

The time is now a number where the event enters (`cdp.stamp_time`), the predictor refuses a time that is not one (`on_page_event`), and a failure in an idle moment, a restart or the drain is a record and ends nothing: a drain that fails still answers, and tells what it did not sweep as `sweep-skipped` (`main.finished`, `Predictor.abandon`).

`test_event_time.py` fails on the base (the `TypeError` in the sort, no `drained` and exit 1 from the recorded page `fixtures/event-time/patched-date-now.html`, the missing `stamp_time`, `finished` and `guarded`) and passes on the branch. The kept behaviours (a number is unchanged, a finish that works answers as before) pass on both or are asserted on the branch.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run lint
pnpm test
```
