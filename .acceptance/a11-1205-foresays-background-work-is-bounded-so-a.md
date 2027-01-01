# Foresay's background work: three contention cases, and what was tried to bound it

The benchmark gets three cases in which four workers' sweeps meet focus moves, typing and live updates. No candidate bound was shown to pay for itself, so none is built; the figures are in `middleware/results/performance/a11-1205/README.md`.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/benchmark -t middleware/benchmark -p 'test_[bj]*.py'
python3 -B -m unittest discover -s middleware/runtime -p 'test_sweep_limit.py'
python3 -B -m unittest discover -s middleware/runtime -p 'test_sweeper.py'
python3 -B -m unittest discover -s middleware/runtime -p 'test_page_reader.py'
```
