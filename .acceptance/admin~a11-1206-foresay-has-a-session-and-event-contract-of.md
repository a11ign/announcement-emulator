# The engine can serve a long session (A11-1206, step 2 of 4)

The runtime names its protocol in `ready`, answers a line it does not know with an `error` record, can read one named profile folder (`--profile`), and can be drained more than once: nothing is told twice, and closed pages are let go. A run with one drain gives the records it gave before.

The tests that boot NVDA skip where the pinned NVDA's source is not in `EMU_DOWNLOADS`; the `runtime-nvda` job of CI runs them.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p test_a11_1206_engine.py
```
