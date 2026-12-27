# 18112's small late sweep: a page that empties itself after the first key is swept once

A test and a note; no runtime code changes. The test forces the order with made-up trees: the first Tab while the `load` is still open, then a much smaller tree. It passes on `main` (A11-968 fixed the fault) and fails, with a second `late` sweep, when A11-968's condition in `end_state` is replaced by `True`. Neither test module needs NVDA or a browser.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1026_emptied_after_the_first_key test_a11_968_quiet_after_a_key
```
