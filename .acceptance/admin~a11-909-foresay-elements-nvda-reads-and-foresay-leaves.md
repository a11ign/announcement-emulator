# A11-909, step 1 of 4: a Tab that moves nothing is a stop

The fleet records a stop for each Tab press, and Foresay recorded one only for a `focusin`. In the agreement measure's mode a Tab with no `focusin` is now told from the tree read after it: the document, or the element that had the focus. The replayed before and after are in `middleware/results/dev-loop/a11-909/step-1.md`.

The command needs Python alone: no NVDA, no browser and no fleet. On the base nine of its thirteen tests fail. The four that pass there hold what is kept: a late `focusin`, a `focusin` that waits for its tree, a reload, and a test's own report.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_silent_tab.py' -v
```
