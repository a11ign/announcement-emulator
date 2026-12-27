# A11-1054: one Tab press is one stop

The fleet presses Tab, then NVDA+Tab, and records where the focus rests. A page whose script passes the focus on before the fleet can have asked was counted as two stops in the agreement measure. The predictor now marks the passed focus, and the report gives it the cause `passed-focus`. Outside agreement mode nothing changes.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1054_one_stop_a_tab.py' -v
cd middleware && node --test src/format.test.ts
```
