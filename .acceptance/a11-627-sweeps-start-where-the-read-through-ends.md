# A11-627: a page's lists are collected from where its read-through ends

The fleet's worker reads a page from the top, a line at a time, and then lists its headings, links and form fields from the place that reading ended: each sweep goes back from there first and then on, so the order of a list follows from the place. The runtime started
every sweep at the bottom. On a page NVDA reads round (`wrap`: four lines it has heard, running) the reading ends part of the way down, and the fleet's lists are in another order. The runtime now reads the page the same way before it sweeps. A reading not over
in half of the sweeps' budget is given up for the bottom, and the sweeps have their whole budget after it. No fleet and no NVDA is needed; the one test that runs NVDA skips itself without it.

Acceptance:
```bash
bash -c 'cd middleware/runtime && python3 -m unittest test_sweep_start test_sweeper test_node_loss test_modal_at_load test_sweep_limit'
test -f .changeset/sweeps-start-where-the-read-through-ends.md
```
