# One command names the earliest place where Foresay and NVDA part (A11-1297, step 1 of 3)

`python3 -m first_difference <capture or job folder> <pass dir>`, from `middleware/agreement`, walks each miss through seven places, says of each `equal`, `different` or `not recorded`, and answers `confirmed`, `probable`, `unresolved` or `too little evidence`. The tests that boot NVDA's code need its source (`setup.sh`, or the bundle) and skip without it.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1297_first_difference.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1297_first_difference.py'
```
