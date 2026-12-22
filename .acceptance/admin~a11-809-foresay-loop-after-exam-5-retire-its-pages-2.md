# A11-809 step 4: the closing reading, a number field's selection, and what is left

A number field that Tab moves the focus to is told with its value selected. The last pass's two numbers, and every pattern's state with its cause and owner, are in `results/dev-loop/a11-809/closing.md`.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -p 'test_a11_809_predicted.py'
grep -q '14587 / 14846' middleware/results/dev-loop/a11-809/closing.md
grep -q '14619 / 14846' middleware/results/dev-loop/a11-809/closing.md
bash -c 'for p in 02 04 05 06 07 08 09 10 11 12 13 14; do grep -q "^| P$p |" middleware/results/dev-loop/a11-809/closing.md || exit 1; done'
bash -c '! grep -rn "192\.168\." middleware/results/dev-loop/a11-809'
```
