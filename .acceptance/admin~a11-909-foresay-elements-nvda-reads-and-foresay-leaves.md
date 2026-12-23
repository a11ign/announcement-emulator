# A11-909, step 2 of 4: the lists are read from the page as it is at its end

The fleet's NVDA scrolls the page as it reads and lists the page as the reading left it; Foresay swept the page at its top. The sweep of a page's load now also has the back-to-top control, fixed bar or box after the footer that the tree read further down shows. The replayed before and after are in `middleware/results/dev-loop/a11-909/step-2.md`.

The command needs no browser and no fleet. The one test that sweeps with NVDA (the box after the footer) is skipped where NVDA's source is not, and runs in CI's `runtime-nvda` job.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_scrolled_tree.py' -v
```
