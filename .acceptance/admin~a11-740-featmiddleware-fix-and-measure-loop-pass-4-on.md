# A11-740 step 1 of 3: the reading is deterministic where Foresay decided it

A state's tree is the last tree before the test's first key (`predict.read_for_a_key`, `state['acted']`); `middleware/agreement/reading_diff.py` names the cause of each page that moves between two readings (counts and classes only). Note: `middleware/results/dev-loop/a11-740/pass-1.md`. The full runtime suite also fails five tests of `test_main.RecordedDevtoolsSequences` that fail on `main` (missing recordings), so the block names the modules this change touches.

Acceptance:
```bash
(cd middleware/runtime && python3 -W ignore -m unittest test_acted_state test_node_loss test_replay_clock test_sweep_limit test_focus_state test_round3_tab_stops)
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_diff.py'
test -f middleware/results/dev-loop/a11-740/pass-1.md
grep -c '^| A11-740 1 |' middleware/results/dev-loop/README.md
```
