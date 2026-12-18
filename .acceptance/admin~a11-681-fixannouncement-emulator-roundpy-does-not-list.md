# A11-681: round.py lists the second-lap and outside-page stops, and does not read a rule's points as movement

`round.txt` and `rates.json` (`leftOutStops`) now list the stops `measure.py` leaves out of the figure as `second-lap` and `outside-page`, as `page state` is listed. `--previous` gives no movement against a figure made on the other side of A11-610's rule, and says so.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round.py' -v 2>&1 | grep -E 'LeftOutStops|^(Ran|OK|FAILED)'
```
