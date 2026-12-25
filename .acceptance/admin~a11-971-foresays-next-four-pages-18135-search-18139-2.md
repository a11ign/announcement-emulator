# A11-971, step 2 of 3: the corpus walk starts where the box's did, and a focused tab is selected

The box's Tab walk started where its sweeps had left the page scrolled; the corpus walk started from the top (18627). A tab with no `aria-selected` is selected while it has the focus, and the tree of the move is read later (18139).
Readings and causes are in `middleware/results/dev-loop/a11-971/step-2.md`.

The block runs on a plain runner with the packages installed. The words NVDA says (`TheWords`, needs NVDA's source: CI's `runtime-nvda` job) and the scroll in a browser (`a11-971-walk-start.spec.ts`: CI's `sample-suite` job) are not in it.

Acceptance:
```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_971_focused_tab.py' -k ATabTheFocus
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capture_viewport.py'
```
