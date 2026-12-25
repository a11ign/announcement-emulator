# A11-947, step 1: a reading waits for its turn before it asks for a lease

`dev_loop.sh --wait <seconds>` waits for the host's reading lock, says whose reading it waits for, and only then asks the board for a lease of its own. Inside a lease it ends at once while another reads. `dev_loop.sh` and `replay_pass.sh` say as they start how long the pass should take.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_time.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
grep -n "timeout" CLAUDE.md middleware/results/dev-loop/README.md middleware/results/dev-loop/replay.md
```
