# A11-809 step 1: exam 5's pages join the development set, and a pass tells the share of units in its figure

Exam 5 is a primary round of the development loop, read from its own snapshot home. Lists whose fleet sweep stopped on `budget` are walked under the fleet's step plan, in a reading and in its replay. Every figure is told with the share of the fleet's units that are in it, and the keep rule drops a fix that lowers that share. The table of units reads a planned list from the planned walk. No published package changes.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement/units -t middleware/agreement/units -p 'test_build_units.py'
grep -q '^results/production-exam-5 snapshots=production-exam-5$' middleware/results/dev-loop/rounds.txt
! grep -rn '192\.168\.' middleware/results/dev-loop/a11-809
```
