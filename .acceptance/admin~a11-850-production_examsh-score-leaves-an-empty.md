# A11-850: a production exam scored without a live reading gets its table of units

`production_exam.py sides` now makes the frozen round and only the other sides the score is going to read (`production_exam.sh score` passes them). `units/build_units.py` leaves out an exam side with no `held-out` folder, and says `left out: <side> (not scored)`, so the homes scored before this build too.

The commands read no host data. `OldWalk` needs the repository's git history, so run them in a real checkout.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_build_units.py'
```
