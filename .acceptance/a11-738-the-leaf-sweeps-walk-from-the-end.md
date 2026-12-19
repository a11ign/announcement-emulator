# A11-738: the leaf sweeps walk from the document's end, as the fleet's protocol 32 does

The middleware's heading, form field, graphic and link sweeps press `Control+End`, walk backwards once and follow with the `tail`, `fromTop` or `fromHere` walk of the fleet's `sweep-walk-plan.ts`; the q3 tools keep the old walk. The sweeper's record carries `walks` (the capture's sweep-mark fields). `dev_loop.sh` takes `SHARDS=<n>` (pages dealt into n one-worker runs, side by side) and up to 8 workers. One recorded pass of the dev set: 85.9% -> 97.2% (160), 97.5% (159); the note is `middleware/results/dev-loop/a11-738/pass-1.md`. `middleware/agreement/sweep_marks.py` compares Foresay's `walks` marks with the fleet's on the six link pages (the note). The full runtime suite also fails five tests of `test_main.RecordedDevtoolsSequences` that fail on `main` (missing recordings), so the block names the modules this change touches.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_from_the_end.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_sweep_marks.py'
(cd middleware/runtime && python3 -m unittest test_sweep_from_the_end test_sweeper test_sweep_start test_sweep_wait test_aria_hidden test_replay test_scrolled_top_link test_partial_load_sweep test_form_fields_links test_modal_at_load test_image_prompt test_node_loss test_empty_load_sweep)
```
