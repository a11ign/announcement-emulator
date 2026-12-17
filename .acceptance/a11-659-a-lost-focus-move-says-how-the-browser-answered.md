# A11-659 step 1: a lost focus move says how the browser answered and which element it was

Acceptance:
```bash
cd middleware/runtime && python3 -B -m unittest test_cdp test_lost_events test_walk_ends_early
cd .. && npm test
```
