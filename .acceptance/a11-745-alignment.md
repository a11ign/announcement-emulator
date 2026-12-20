# A11-745: score with a true longest order-preserving matching

`measure.matching` is an exact LCS with a fixed tie-break, so one changed stop costs at most one unit in the count; `build_units.standing` uses the same alignment.

no-release: the agreement harness only; nothing of the published package changes.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_build_units.py'
```
