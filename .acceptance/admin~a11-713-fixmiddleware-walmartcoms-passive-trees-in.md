# A11-713: a page drawn in more bursts than one late sweep covers is swept again for each burst that lists something new

walmart.com's load sweep was taken before its last widget (an assistant button, 13 s after the first tree) was drawn: the runtime swept the load once, swept it again once for a turn of a carousel (`LATE_SWEEPS = 1`, A11-609), and never again. A tree after a late sweep that lists something no sweep of the load listed now opens the state again, up to `LATE_GROWTH_SWEEPS = 2` more times; a tree that lists only what was listed (a carousel turned back) does not, and a page drawn in one burst is swept once. The study is `middleware/results/round-3-causes/a11-713-walmart-partial-trees.md`.

Acceptance:
```bash
(cd middleware/runtime && python3 -m unittest test_partial_load_sweep test_form_fields_links test_empty_load_sweep test_modal_at_load test_sweep_limit -v 2>&1 | tail -4)
test -f middleware/results/round-3-causes/a11-713-walmart-partial-trees.md
test -f middleware/runtime/fixtures/partial-load/partial-load.jsonl.gz
```
