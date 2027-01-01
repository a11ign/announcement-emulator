# The runtime reads one page of a browser that is open already, and leaves it as it was (A11-1209, step 1 of 3)

With `--address` and `--target`, `middleware/runtime` attaches to that page alone, says what it watches, and takes its listener out again when it is told to end. No command of `foresay` uses it yet.

The cases with a real browser need a bundle's full layout in `EMU_DOWNLOADS` and a Chromium, and skip without them: CI's runtime-browser job runs them, where a skip fails. The rest runs with Python alone.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1209_scoped test_wsclient
```
