# A11-809 step 3: what Foresay says of the page it read

A focused list item whose name the browser was asked for after the focus had moved on is named from what it holds, by Chromium's own rules.

Acceptance:

```bash
(cd middleware/runtime && python3 -m unittest test_a11_809_predicted test_round3_tab_stops)
grep -q '14586 / 14846' middleware/results/dev-loop/a11-809/pass-3.md
! grep -rn '192\.168\.' middleware/results/dev-loop/a11-809
```
