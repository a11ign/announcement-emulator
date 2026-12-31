# Readings run side by side where the cluster's queue is named (A11-1197, step 1 of 2)

A reading of `dev_loop.sh` whose copies wait in the cluster's queue holds its loop home and slot 1 shared, so the queue alone says how much is read at once. Every other reading takes its turn as before.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1197_side_by_side.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1173_earlier_probes.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_copy_pod.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py'
```
