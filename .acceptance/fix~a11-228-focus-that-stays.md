# A page read again while the focus stays says nothing of it but a state that changed

After a focus is announced, any number of further reads of the page add no line about it. A state that changes in between is said once and alone (`expanded`). This holds where the page tells of its focus and where the focus is only seen in the trees. The two tests of it skip where NVDA's source is not installed.

One stored recording had the repeated line saved (`misses/devtools-same-page`). Its test takes out that one line, by its text and time, and still compares every other one.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_focus_that_stays test_main
```
